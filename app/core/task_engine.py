"""Motor de tareas para el sistema de scraping basado en tareas secuenciales."""

import asyncio
import uuid
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any, Union
from playwright.async_api import async_playwright, Browser, BrowserContext, Page
import logging
import json
import re
from urllib.parse import urljoin, urlparse

from app.core.mongodb import task_manager, result_manager
from app.config import settings
from app.utils.user_agents import get_random_user_agent

logger = logging.getLogger(__name__)


class TaskEngine:
    """Motor principal para ejecutar secuencias de tareas de scraping."""
    
    def __init__(self):
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self.current_task_id: Optional[str] = None
        self.extracted_data: List[Dict[str, Any]] = []
        
    async def execute_task_sequence(self, task_data: Dict[str, Any]) -> Dict[str, Any]:
        """Ejecutar una secuencia completa de tareas."""
        task_id = task_data['task_id']
        self.current_task_id = task_id
        
        try:
            logger.info(f"🚀 Iniciando ejecución de tarea: {task_id}")
            
            # Actualizar estado a 'running'
            await task_manager.update_task_status(
                task_id, 
                'running',
                progress={
                    'current_step': 0,
                    'total_steps': len(task_data['tasks']),
                    'percentage': 0,
                    'current_task': 'Inicializando navegador'
                }
            )
            
            # Inicializar navegador
            await self._init_browser()
            
            # Ejecutar tareas secuencialmente
            for i, task in enumerate(task_data['tasks']):
                current_step = i + 1
                percentage = int((current_step / len(task_data['tasks'])) * 100)
                
                logger.info(f"📋 Ejecutando tarea {current_step}/{len(task_data['tasks'])}: {task.get('type', 'unknown')}")
                
                # Actualizar progreso
                await task_manager.update_task_status(
                    task_id,
                    'running',
                    progress={
                        'current_step': current_step,
                        'total_steps': len(task_data['tasks']),
                        'percentage': percentage,
                        'current_task': f"{task.get('type', 'unknown')}: {task.get('description', '')}"
                    }
                )
                
                # Ejecutar tarea individual
                await self._execute_single_task(task)
            
            # Guardar resultados
            result_data = {
                'task_id': task_id,
                'extracted_data': self.extracted_data,
                'total_items': len(self.extracted_data),
                'execution_time': datetime.now(timezone.utc).isoformat(),
                'status': 'completed'
            }
            
            await result_manager.save_task_result(task_id, result_data)
            
            # Guardar datos extraídos individualmente
            for data_item in self.extracted_data:
                await result_manager.save_extracted_data(
                    task_id,
                    data_item,
                    data_item.get('source_url', '')
                )
            
            # Marcar tarea como completada
            await task_manager.update_task_status(
                task_id,
                'completed',
                progress={
                    'current_step': len(task_data['tasks']),
                    'total_steps': len(task_data['tasks']),
                    'percentage': 100,
                    'current_task': 'Completado'
                }
            )
            
            logger.info(f"✅ Tarea completada exitosamente: {task_id}")
            return result_data
            
        except Exception as e:
            logger.error(f"❌ Error ejecutando tarea {task_id}: {str(e)}")
            
            # Marcar tarea como fallida
            await task_manager.update_task_status(
                task_id,
                'failed',
                errors=[{
                    'timestamp': datetime.now(timezone.utc).isoformat(),
                    'error': str(e),
                    'type': type(e).__name__
                }]
            )
            
            raise
        
        finally:
            await self._cleanup()
    
    async def _init_browser(self) -> None:
        """Inicializar navegador y contexto."""
        playwright = await async_playwright().start()
        
        # Configurar navegador
        browser_type = getattr(settings, 'browser_type', 'chromium')
        headless = getattr(settings, 'headless', True)
        
        if browser_type == 'chromium':
            self.browser = await playwright.chromium.launch(headless=headless)
        elif browser_type == 'firefox':
            self.browser = await playwright.firefox.launch(headless=headless)
        elif browser_type == 'webkit':
            self.browser = await playwright.webkit.launch(headless=headless)
        else:
            self.browser = await playwright.chromium.launch(headless=headless)
        
        # Crear contexto con user agent aleatorio
        user_agent = get_random_user_agent()
        self.context = await self.browser.new_context(
            user_agent=user_agent,
            viewport={'width': 1920, 'height': 1080}
        )
        
        # Crear página
        self.page = await self.context.new_page()
        
        logger.info(f"🌐 Navegador inicializado: {browser_type} (headless={headless})")
    
    async def _execute_single_task(self, task: Dict[str, Any]) -> None:
        """Ejecutar una tarea individual."""
        task_type = task.get('type')
        
        if task_type == 'navigate':
            await self._task_navigate(task)
        elif task_type == 'click':
            await self._task_click(task)
        elif task_type == 'type':
            await self._task_type(task)
        elif task_type == 'wait':
            await self._task_wait(task)
        elif task_type == 'extract':
            await self._task_extract(task)
        elif task_type == 'conditional':
            await self._task_conditional(task)
        elif task_type == 'scroll':
            await self._task_scroll(task)
        else:
            logger.warning(f"⚠️ Tipo de tarea desconocido: {task_type}")
    
    async def _task_navigate(self, task: Dict[str, Any]) -> None:
        """Navegar a una URL."""
        url = task.get('url')
        if not url:
            raise ValueError("URL requerida para tarea de navegación")
        
        timeout = task.get('timeout', 30000)
        
        logger.info(f"🔗 Navegando a: {url}")
        await self.page.goto(url, timeout=timeout)
        
        # Esperar a que la página cargue
        wait_for = task.get('wait_for')
        if wait_for:
            if wait_for == 'load':
                await self.page.wait_for_load_state('load')
            elif wait_for == 'networkidle':
                await self.page.wait_for_load_state('networkidle')
            else:
                await self.page.wait_for_selector(wait_for, timeout=timeout)
    
    async def _task_click(self, task: Dict[str, Any]) -> None:
        """Hacer clic en un elemento."""
        selector = task.get('selector')
        if not selector:
            raise ValueError("Selector requerido para tarea de clic")
        
        timeout = task.get('timeout', 5000)
        
        logger.info(f"👆 Haciendo clic en: {selector}")
        
        # Esperar a que el elemento sea visible
        await self.page.wait_for_selector(selector, timeout=timeout)
        
        # Hacer clic
        await self.page.click(selector)
        
        # Esperar después del clic si se especifica
        wait_after = task.get('wait_after', 1000)
        if wait_after > 0:
            await asyncio.sleep(wait_after / 1000)
    
    async def _task_type(self, task: Dict[str, Any]) -> None:
        """Escribir texto en un elemento."""
        selector = task.get('selector')
        text = task.get('text')
        
        if not selector or text is None:
            raise ValueError("Selector y texto requeridos para tarea de escritura")
        
        timeout = task.get('timeout', 5000)
        clear_first = task.get('clear_first', True)
        
        logger.info(f"⌨️ Escribiendo en {selector}: {text[:50]}...")
        
        # Esperar a que el elemento sea visible
        await self.page.wait_for_selector(selector, timeout=timeout)
        
        # Limpiar campo si se especifica
        if clear_first:
            await self.page.fill(selector, '')
        
        # Escribir texto
        await self.page.type(selector, str(text))
        
        # Esperar después de escribir
        wait_after = task.get('wait_after', 500)
        if wait_after > 0:
            await asyncio.sleep(wait_after / 1000)
    
    async def _task_wait(self, task: Dict[str, Any]) -> None:
        """Esperar por tiempo o condición."""
        wait_type = task.get('wait_type', 'time')
        
        if wait_type == 'time':
            duration = task.get('duration', 1000)
            logger.info(f"⏱️ Esperando {duration}ms")
            await asyncio.sleep(duration / 1000)
        
        elif wait_type == 'selector':
            selector = task.get('selector')
            timeout = task.get('timeout', 10000)
            logger.info(f"⏳ Esperando selector: {selector}")
            await self.page.wait_for_selector(selector, timeout=timeout)
        
        elif wait_type == 'load_state':
            state = task.get('state', 'load')
            logger.info(f"⏳ Esperando estado: {state}")
            await self.page.wait_for_load_state(state)
    
    async def _task_extract(self, task: Dict[str, Any]) -> None:
        """Extraer datos de la página."""
        extraction_rules = task.get('extract', [])
        
        if not extraction_rules:
            logger.warning("⚠️ No se especificaron reglas de extracción")
            return
        
        extracted_item = {
            'type': task.get('data_type', 'extracted_data'),
            'description': task.get('description', ''),
            'source_url': self.page.url,
            'extracted_at': datetime.now(timezone.utc).isoformat(),
            'data': {}
        }
        
        for rule in extraction_rules:
            field_name = rule.get('field')
            selector = rule.get('selector')
            attribute = rule.get('attribute', 'text')
            multiple = rule.get('multiple', False)
            
            if not field_name or not selector:
                continue
            
            try:
                if multiple:
                    # Extraer múltiples elementos
                    elements = await self.page.query_selector_all(selector)
                    values = []
                    
                    for element in elements:
                        if attribute == 'text':
                            value = await element.text_content()
                        elif attribute == 'html':
                            value = await element.inner_html()
                        else:
                            value = await element.get_attribute(attribute)
                        
                        if value:
                            values.append(value.strip())
                    
                    extracted_item['data'][field_name] = values
                
                else:
                    # Extraer un solo elemento
                    element = await self.page.query_selector(selector)
                    
                    if element:
                        if attribute == 'text':
                            value = await element.text_content()
                        elif attribute == 'html':
                            value = await element.inner_html()
                        else:
                            value = await element.get_attribute(attribute)
                        
                        if value:
                            extracted_item['data'][field_name] = value.strip()
                
                logger.info(f"📊 Extraído {field_name}: {len(str(extracted_item['data'].get(field_name, '')))} caracteres")
                
            except Exception as e:
                logger.error(f"❌ Error extrayendo {field_name}: {str(e)}")
                extracted_item['data'][field_name] = None
        
        # Agregar a la lista de datos extraídos
        if extracted_item['data']:
            self.extracted_data.append(extracted_item)
            logger.info(f"✅ Datos extraídos agregados: {len(extracted_item['data'])} campos")
    
    async def _task_conditional(self, task: Dict[str, Any]) -> None:
        """Ejecutar tareas condicionalmente."""
        condition = task.get('condition', {})
        condition_type = condition.get('type')
        
        condition_met = False
        
        if condition_type == 'element_exists':
            selector = condition.get('selector')
            try:
                element = await self.page.query_selector(selector)
                condition_met = element is not None
                logger.info(f"🔍 Condición 'element_exists' para {selector}: {condition_met}")
            except:
                condition_met = False
        
        elif condition_type == 'element_visible':
            selector = condition.get('selector')
            try:
                element = await self.page.query_selector(selector)
                condition_met = element is not None and await element.is_visible()
                logger.info(f"👁️ Condición 'element_visible' para {selector}: {condition_met}")
            except:
                condition_met = False
        
        elif condition_type == 'text_contains':
            selector = condition.get('selector')
            text_to_find = condition.get('text')
            try:
                element = await self.page.query_selector(selector)
                if element:
                    element_text = await element.text_content()
                    condition_met = text_to_find.lower() in element_text.lower()
                logger.info(f"📝 Condición 'text_contains' para {selector}: {condition_met}")
            except:
                condition_met = False
        
        # Ejecutar tareas según la condición
        if condition_met:
            if_tasks = task.get('if_true', [])
            logger.info(f"✅ Condición cumplida, ejecutando {len(if_tasks)} tareas")
            for subtask in if_tasks:
                await self._execute_single_task(subtask)
        else:
            else_tasks = task.get('if_false', [])
            logger.info(f"❌ Condición no cumplida, ejecutando {len(else_tasks)} tareas")
            for subtask in else_tasks:
                await self._execute_single_task(subtask)
    
    async def _task_scroll(self, task: Dict[str, Any]) -> None:
        """Hacer scroll en la página."""
        scroll_type = task.get('scroll_type', 'pixels')
        
        if scroll_type == 'pixels':
            x = task.get('x', 0)
            y = task.get('y', 500)
            logger.info(f"📜 Scroll por píxeles: x={x}, y={y}")
            await self.page.evaluate(f"window.scrollBy({x}, {y})")
        
        elif scroll_type == 'element':
            selector = task.get('selector')
            logger.info(f"📜 Scroll hacia elemento: {selector}")
            element = await self.page.query_selector(selector)
            if element:
                await element.scroll_into_view_if_needed()
        
        elif scroll_type == 'bottom':
            logger.info("📜 Scroll hasta abajo")
            await self.page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        
        # Esperar después del scroll
        wait_after = task.get('wait_after', 1000)
        if wait_after > 0:
            await asyncio.sleep(wait_after / 1000)
    
    async def _cleanup(self) -> None:
        """Limpiar recursos del navegador."""
        try:
            if self.page:
                await self.page.close()
            if self.context:
                await self.context.close()
            if self.browser:
                await self.browser.close()
            
            logger.info("🧹 Recursos del navegador liberados")
        except Exception as e:
            logger.error(f"❌ Error limpiando recursos: {str(e)}")


class TaskExecutor:
    """Ejecutor de tareas que maneja la cola y concurrencia."""
    
    def __init__(self):
        self.running_tasks: Dict[str, asyncio.Task] = {}
        self.max_concurrent = getattr(settings, 'max_concurrent_tasks', 5)
    
    async def submit_task(self, task_data: Dict[str, Any]) -> str:
        """Enviar una tarea para ejecución asíncrona."""
        task_id = str(uuid.uuid4())
        task_data['task_id'] = task_id
        
        # Crear tarea en MongoDB
        await task_manager.create_task(task_data)
        
        # Ejecutar tarea asíncronamente
        engine = TaskEngine()
        task_coroutine = engine.execute_task_sequence(task_data)
        asyncio_task = asyncio.create_task(task_coroutine)
        
        self.running_tasks[task_id] = asyncio_task
        
        # Limpiar tarea cuando termine
        def cleanup_task(task):
            if task_id in self.running_tasks:
                del self.running_tasks[task_id]
        
        asyncio_task.add_done_callback(cleanup_task)
        
        logger.info(f"📤 Tarea enviada para ejecución: {task_id}")
        return task_id
    
    def get_running_tasks_count(self) -> int:
        """Obtener número de tareas en ejecución."""
        return len(self.running_tasks)
    
    def is_task_running(self, task_id: str) -> bool:
        """Verificar si una tarea está en ejecución."""
        return task_id in self.running_tasks


# Instancia global del ejecutor
task_executor = TaskExecutor()