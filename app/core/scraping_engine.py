"""
🎭 Motor Principal de Scraping
Sistema completo para scraping de páginas React con soporte multi-página
"""

import asyncio
import json
import time
from datetime import datetime
from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass, asdict
from urllib.parse import urljoin, urlparse
import structlog
from playwright.async_api import async_playwright, Browser, BrowserContext, Page, TimeoutError

from ..config import settings
from .selector_engine import SelectorEngine, SelectorConfig, ExtractionResult
from .user_agent_rotator import UserAgentRotator
from ..schemas.scraping_schemas import ScrapingOptions

logger = structlog.get_logger(__name__)


@dataclass
class ScrapingSession:
    """Información de una sesión de scraping"""
    session_id: str
    start_time: datetime
    end_time: Optional[datetime] = None
    pages_scraped: int = 0
    total_data_points: int = 0
    errors: List[str] = None
    user_agent: Optional[str] = None
    
    def __post_init__(self):
        if self.errors is None:
            self.errors = []


@dataclass
class PageResult:
    """Resultado del scraping de una página"""
    url: str
    success: bool
    data: Dict[str, Any]
    errors: List[str]
    load_time: float
    extraction_time: float
    timestamp: datetime
    user_agent: str


class ScrapingEngine:
    """
    Motor principal de scraping con capacidades avanzadas:
    - Soporte para páginas React con espera de hidratación
    - Scraping multi-página con navegación inteligente
    - Manejo de cookies y sesiones
    - Rotación automática de user agents
    - Rate limiting y retry logic
    """
    
    def __init__(self):
        self.selector_engine = SelectorEngine()
        self.user_agent_rotator = UserAgentRotator()
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.current_session: Optional[ScrapingSession] = None
        
    async def __aenter__(self):
        """Context manager entry"""
        await self.start_browser()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        await self.close_browser()
    
    async def start_browser(self, headless: bool = True, user_agent: Optional[str] = None):
        """
        Inicializar navegador con configuración optimizada
        
        Args:
            headless: Ejecutar en modo headless
            user_agent: User agent personalizado
        """
        try:
            playwright = await async_playwright().start()
            
            # Configuración del navegador
            browser_args = [
                '--no-sandbox',
                '--disable-setuid-sandbox',
                '--disable-dev-shm-usage',
                '--disable-accelerated-2d-canvas',
                '--no-first-run',
                '--no-zygote',
                '--disable-gpu',
                '--disable-background-timer-throttling',
                '--disable-backgrounding-occluded-windows',
                '--disable-renderer-backgrounding'
            ]
            
            self.browser = await playwright.chromium.launch(
                headless=headless,
                args=browser_args
            )
            
            # Configurar contexto con user agent
            if not user_agent:
                user_agent = self.user_agent_rotator.get_fresh_agent()
            
            self.context = await self.browser.new_context(
                user_agent=user_agent,
                viewport={'width': 1920, 'height': 1080},
                ignore_https_errors=True,
                java_script_enabled=True
            )
            
            # Configurar interceptores para optimización
            await self._setup_request_interception()
            
            logger.info(
                "Navegador iniciado exitosamente",
                headless=headless,
                user_agent=user_agent[:50] + "..." if len(user_agent) > 50 else user_agent
            )
            
        except Exception as e:
            logger.error(f"Error iniciando navegador: {e}")
            raise
    
    async def _setup_request_interception(self):
        """Configurar interceptación de requests para optimización"""
        async def handle_request(request):
            # Bloquear recursos innecesarios para acelerar carga
            resource_type = request.resource_type
            
            if resource_type in ['image', 'media', 'font', 'stylesheet']:
                if not settings.scraping.load_images:
                    await request.abort()
                    return
            
            await request.continue_()
        
        await self.context.route("**/*", handle_request)
    
    async def close_browser(self):
        """Cerrar navegador y limpiar recursos"""
        try:
            if self.context:
                await self.context.close()
                self.context = None
            
            if self.browser:
                await self.browser.close()
                self.browser = None
            
            logger.info("Navegador cerrado exitosamente")
            
        except Exception as e:
            logger.error(f"Error cerrando navegador: {e}")
    
    async def scrape_single_page(
        self,
        url: str,
        selectors: Dict[str, SelectorConfig],
        options: Optional[ScrapingOptions] = None
    ) -> PageResult:
        """
        Scraping de una sola página
        
        Args:
            url: URL a scrapear
            selectors: Diccionario de selectores por campo
            options: Opciones de scraping
            
        Returns:
            Resultado del scraping
        """
        if not self.context:
            raise RuntimeError("Navegador no iniciado. Usar como context manager o llamar start_browser()")
        
        start_time = time.time()
        page = await self.context.new_page()
        
        try:
            # Configurar timeouts
            page.set_default_timeout(options.page_timeout if options else 30000)
            
            # Navegar a la página
            logger.info(f"Navegando a: {url}")
            load_start = time.time()
            
            response = await page.goto(url, wait_until='networkidle')
            load_time = time.time() - load_start
            
            if not response or response.status >= 400:
                raise Exception(f"Error HTTP {response.status if response else 'Unknown'}")
            
            # Esperar por React si es necesario
            await self._wait_for_react_hydration(page, options)
            
            # Esperar por elementos específicos si se configuró
            if options and options.wait_for_selector:
                await page.wait_for_selector(
                    options.wait_for_selector,
                    timeout=options.wait_timeout
                )
            
            # Extraer datos
            extraction_start = time.time()
            extracted_data = {}
            errors = []
            
            for field_name, selector_config in selectors.items():
                try:
                    result = await self.selector_engine.extract_data(
                        page, selector_config, field_name
                    )
                    
                    if result.success:
                        extracted_data[field_name] = result.data
                        logger.debug(
                            f"✅ Campo '{field_name}' extraído exitosamente",
                            selector_type=result.selector_type,
                            data_preview=str(result.data)[:100] + "..." if len(str(result.data)) > 100 else str(result.data)
                        )
                    else:
                        if selector_config.required:
                            errors.append(f"Campo requerido '{field_name}' no pudo ser extraído: {result.error}")
                        else:
                            extracted_data[field_name] = None
                            logger.warning(f"Campo opcional '{field_name}' no extraído: {result.error}")
                
                except Exception as e:
                    error_msg = f"Error extrayendo campo '{field_name}': {str(e)}"
                    errors.append(error_msg)
                    logger.error(error_msg)
            
            extraction_time = time.time() - extraction_start
            
            # Agregar metadatos
            extracted_data['_metadata'] = {
                'url': url,
                'timestamp': datetime.utcnow().isoformat(),
                'load_time': load_time,
                'extraction_time': extraction_time,
                'user_agent': await page.evaluate('navigator.userAgent'),
                'page_title': await page.title(),
                'final_url': page.url  # En caso de redirects
            }
            
            return PageResult(
                url=url,
                success=len(errors) == 0,
                data=extracted_data,
                errors=errors,
                load_time=load_time,
                extraction_time=extraction_time,
                timestamp=datetime.utcnow(),
                user_agent=await page.evaluate('navigator.userAgent')
            )
        
        except Exception as e:
            error_msg = f"Error scrapeando página {url}: {str(e)}"
            logger.error(error_msg)
            
            return PageResult(
                url=url,
                success=False,
                data={},
                errors=[error_msg],
                load_time=time.time() - start_time,
                extraction_time=0,
                timestamp=datetime.utcnow(),
                user_agent=await page.evaluate('navigator.userAgent') if page else "unknown"
            )
        
        finally:
            await page.close()
    
    async def scrape_multiple_pages(
        self,
        urls: List[str],
        selectors: Dict[str, SelectorConfig],
        options: Optional[ScrapingOptions] = None
    ) -> List[PageResult]:
        """
        Scraping de múltiples páginas con rate limiting
        
        Args:
            urls: Lista de URLs a scrapear
            selectors: Diccionario de selectores por campo
            options: Opciones de scraping
            
        Returns:
            Lista de resultados de scraping
        """
        results = []
        total_urls = len(urls)
        
        logger.info(f"Iniciando scraping de {total_urls} páginas")
        
        for i, url in enumerate(urls, 1):
            try:
                # Rate limiting
                if i > 1 and options and options.delay_between_requests > 0:
                    await asyncio.sleep(options.delay_between_requests)
                
                # Rotar user agent si está configurado
                if options and options.rotate_user_agent and i > 1:
                    new_user_agent = self.user_agent_rotator.get_fresh_agent()
                    await self.context.set_extra_http_headers({
                        'User-Agent': new_user_agent
                    })
                
                logger.info(f"Scrapeando página {i}/{total_urls}: {url}")
                
                result = await self.scrape_single_page(url, selectors, options)
                results.append(result)
                
                if result.success:
                    logger.info(f"✅ Página {i} completada exitosamente")
                else:
                    logger.warning(f"❌ Página {i} completada con errores: {result.errors}")
            
            except Exception as e:
                error_msg = f"Error crítico en página {i} ({url}): {str(e)}"
                logger.error(error_msg)
                
                results.append(PageResult(
                    url=url,
                    success=False,
                    data={},
                    errors=[error_msg],
                    load_time=0,
                    extraction_time=0,
                    timestamp=datetime.utcnow(),
                    user_agent="unknown"
                ))
        
        logger.info(f"Scraping completado: {len([r for r in results if r.success])}/{total_urls} páginas exitosas")
        
        return results
    
    async def _wait_for_react_hydration(self, page: Page, options: Optional[ScrapingOptions]):
        """
        Esperar por la hidratación de React
        Detecta automáticamente si la página usa React y espera por la carga completa
        """
        try:
            # Detectar si la página usa React
            has_react = await page.evaluate("""
                () => {
                    return !!(window.React || 
                             window.__REACT_DEVTOOLS_GLOBAL_HOOK__ ||
                             document.querySelector('[data-reactroot]') ||
                             document.querySelector('[data-react-helmet]') ||
                             window.ReactDOM);
                }
            """)
            
            if not has_react:
                logger.debug("No se detectó React, continuando...")
                return
            
            logger.debug("React detectado, esperando hidratación...")
            
            # Esperar por indicadores de React cargado
            await page.wait_for_function("""
                () => {
                    // Verificar que React esté completamente cargado
                    if (window.React && window.ReactDOM) {
                        return true;
                    }
                    
                    // Verificar que no haya spinners o loaders comunes
                    const loaders = document.querySelectorAll(
                        '.loading, .spinner, .loader, [class*="loading"], [class*="spinner"]'
                    );
                    
                    const visibleLoaders = Array.from(loaders).filter(el => {
                        const style = window.getComputedStyle(el);
                        return style.display !== 'none' && style.visibility !== 'hidden';
                    });
                    
                    return visibleLoaders.length === 0;
                }
            """, timeout=options.react_wait_timeout if options else 10000)
            
            # Espera adicional para asegurar estabilidad
            await asyncio.sleep(1)
            
            logger.debug("Hidratación de React completada")
            
        except TimeoutError:
            logger.warning("Timeout esperando hidratación de React, continuando...")
        except Exception as e:
            logger.warning(f"Error detectando React: {e}, continuando...")
    
    async def handle_cookies_and_session(self, page: Page, options: Optional[ScrapingOptions]):
        """
        Manejar cookies y sesión
        
        Args:
            page: Página de Playwright
            options: Opciones de scraping
        """
        if not options:
            return
        
        # Cargar cookies si están disponibles
        if options.cookies:
            try:
                await self.context.add_cookies(options.cookies)
                logger.debug(f"Cookies cargadas: {len(options.cookies)}")
            except Exception as e:
                logger.warning(f"Error cargando cookies: {e}")
        
        # Configurar headers de sesión
        if options.session_headers:
            try:
                await page.set_extra_http_headers(options.session_headers)
                logger.debug("Headers de sesión configurados")
            except Exception as e:
                logger.warning(f"Error configurando headers: {e}")
    
    async def extract_links_for_pagination(
        self, 
        page: Page, 
        link_selector: str,
        base_url: Optional[str] = None
    ) -> List[str]:
        """
        Extraer enlaces para paginación automática
        
        Args:
            page: Página de Playwright
            link_selector: Selector para encontrar enlaces
            base_url: URL base para enlaces relativos
            
        Returns:
            Lista de URLs absolutas
        """
        try:
            # Extraer enlaces
            links = await page.query_selector_all(link_selector)
            urls = []
            
            for link in links:
                href = await link.get_attribute('href')
                if href:
                    # Convertir a URL absoluta si es necesario
                    if base_url and not href.startswith(('http://', 'https://')):
                        href = urljoin(base_url, href)
                    urls.append(href)
            
            logger.debug(f"Extraídos {len(urls)} enlaces para paginación")
            return urls
            
        except Exception as e:
            logger.error(f"Error extrayendo enlaces: {e}")
            return []
    
    def get_session_stats(self) -> Dict[str, Any]:
        """Obtener estadísticas de la sesión actual"""
        if not self.current_session:
            return {"error": "No hay sesión activa"}
        
        session_dict = asdict(self.current_session)
        session_dict.update(self.selector_engine.get_stats())
        session_dict.update(self.user_agent_rotator.get_stats())
        
        return session_dict
    
    async def take_screenshot(self, page: Page, filename: Optional[str] = None) -> str:
        """
        Tomar captura de pantalla (si está habilitado)
        
        Args:
            page: Página de Playwright
            filename: Nombre del archivo (opcional)
            
        Returns:
            Ruta del archivo de captura
        """
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"screenshot_{timestamp}.png"
        
        screenshot_path = f"{settings.storage.screenshots_dir}/{filename}"
        await page.screenshot(path=screenshot_path, full_page=True)
        
        logger.debug(f"Captura guardada: {screenshot_path}")
        return screenshot_path