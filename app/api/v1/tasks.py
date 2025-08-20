"""Router para endpoints de tareas de scraping."""

import asyncio
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any
from fastapi import APIRouter, HTTPException, BackgroundTasks, Query
from pydantic import BaseModel, Field
import logging

from app.core.task_engine import task_executor
from app.core.mongodb import task_manager, result_manager

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/tasks", tags=["tasks"])


# Modelos Pydantic
class TaskAction(BaseModel):
    """Modelo para una acción individual en una tarea."""
    type: str = Field(..., description="Tipo de acción: navigate, click, type, wait, extract, conditional, scroll")
    description: Optional[str] = Field(None, description="Descripción de la acción")
    
    # Parámetros para navigate
    url: Optional[str] = Field(None, description="URL para navegación")
    wait_for: Optional[str] = Field(None, description="Condición de espera después de navegar")
    
    # Parámetros para click y type
    selector: Optional[str] = Field(None, description="Selector CSS o XPath")
    text: Optional[str] = Field(None, description="Texto a escribir")
    clear_first: Optional[bool] = Field(True, description="Limpiar campo antes de escribir")
    
    # Parámetros para wait
    wait_type: Optional[str] = Field("time", description="Tipo de espera: time, selector, load_state")
    duration: Optional[int] = Field(1000, description="Duración en milisegundos")
    state: Optional[str] = Field("load", description="Estado de carga a esperar")
    
    # Parámetros para extract
    data_type: Optional[str] = Field("extracted_data", description="Tipo de datos extraídos")
    extract: Optional[List[Dict[str, Any]]] = Field(None, description="Reglas de extracción")
    
    # Parámetros para conditional
    condition: Optional[Dict[str, Any]] = Field(None, description="Condición a evaluar")
    if_true: Optional[List[Dict[str, Any]]] = Field(None, description="Acciones si la condición es verdadera")
    if_false: Optional[List[Dict[str, Any]]] = Field(None, description="Acciones si la condición es falsa")
    
    # Parámetros para scroll
    scroll_type: Optional[str] = Field("pixels", description="Tipo de scroll: pixels, element, bottom")
    x: Optional[int] = Field(0, description="Desplazamiento horizontal")
    y: Optional[int] = Field(500, description="Desplazamiento vertical")
    
    # Parámetros generales
    timeout: Optional[int] = Field(5000, description="Timeout en milisegundos")
    wait_after: Optional[int] = Field(1000, description="Espera después de la acción")


class TaskSequenceRequest(BaseModel):
    """Modelo para solicitud de secuencia de tareas."""
    name: str = Field(..., description="Nombre descriptivo de la tarea")
    description: Optional[str] = Field(None, description="Descripción detallada")
    tasks: List[TaskAction] = Field(..., description="Lista de acciones a ejecutar")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Metadatos adicionales")


class TaskResponse(BaseModel):
    """Modelo para respuesta de tarea creada."""
    task_id: str = Field(..., description="ID único de la tarea")
    status: str = Field(..., description="Estado actual de la tarea")
    message: str = Field(..., description="Mensaje descriptivo")
    created_at: str = Field(..., description="Timestamp de creación")


class TaskStatusResponse(BaseModel):
    """Modelo para respuesta de estado de tarea."""
    task_id: str = Field(..., description="ID de la tarea")
    status: str = Field(..., description="Estado: pending, running, completed, failed")
    progress: Optional[Dict[str, Any]] = Field(None, description="Información de progreso")
    created_at: str = Field(..., description="Timestamp de creación")
    started_at: Optional[str] = Field(None, description="Timestamp de inicio")
    completed_at: Optional[str] = Field(None, description="Timestamp de finalización")
    errors: Optional[List[Dict[str, Any]]] = Field(None, description="Lista de errores")


class TaskResultResponse(BaseModel):
    """Modelo para respuesta de resultados de tarea."""
    task_id: str = Field(..., description="ID de la tarea")
    status: str = Field(..., description="Estado de la tarea")
    extracted_data: List[Dict[str, Any]] = Field(..., description="Datos extraídos")
    total_items: int = Field(..., description="Número total de elementos extraídos")
    execution_time: Optional[str] = Field(None, description="Tiempo de ejecución")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Metadatos adicionales")


@router.post("/create", response_model=TaskResponse)
async def create_task(task_request: TaskSequenceRequest, background_tasks: BackgroundTasks):
    """
    Crear y ejecutar una nueva secuencia de tareas de scraping.
    
    La tarea se ejecutará de forma asíncrona y se puede consultar su estado
    usando el endpoint /tasks/{task_id}/status.
    """
    try:
        logger.info(f"📝 Creando nueva tarea: {task_request.name}")
        
        # Convertir request a formato interno
        task_data = {
            'name': task_request.name,
            'description': task_request.description,
            'tasks': [task.dict() for task in task_request.tasks],
            'metadata': task_request.metadata or {},
            'created_at': datetime.now(timezone.utc).isoformat()
        }
        
        # Enviar tarea para ejecución asíncrona
        task_id = await task_executor.submit_task(task_data)
        
        logger.info(f"✅ Tarea creada exitosamente: {task_id}")
        
        return TaskResponse(
            task_id=task_id,
            status="pending",
            message=f"Tarea '{task_request.name}' creada y enviada para ejecución",
            created_at=task_data['created_at']
        )
        
    except Exception as e:
        logger.error(f"❌ Error creando tarea: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error interno del servidor: {str(e)}"
        )


@router.get("/{task_id}/status", response_model=TaskStatusResponse)
async def get_task_status(task_id: str):
    """
    Obtener el estado actual de una tarea específica.
    
    Incluye información de progreso, errores y timestamps.
    """
    try:
        logger.info(f"📊 Consultando estado de tarea: {task_id}")
        
        # Obtener tarea de MongoDB
        task = await task_manager.get_task(task_id)
        
        if not task:
            raise HTTPException(
                status_code=404,
                detail=f"Tarea {task_id} no encontrada"
            )
        
        return TaskStatusResponse(
            task_id=task_id,
            status=task['status'],
            progress=task.get('progress'),
            created_at=task['created_at'],
            started_at=task.get('started_at'),
            completed_at=task.get('completed_at'),
            errors=task.get('errors')
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error consultando estado de tarea {task_id}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error interno del servidor: {str(e)}"
        )


@router.get("/{task_id}/results", response_model=TaskResultResponse)
async def get_task_results(task_id: str):
    """
    Obtener los resultados de una tarea completada.
    
    Solo disponible para tareas con estado 'completed'.
    """
    try:
        logger.info(f"📋 Obteniendo resultados de tarea: {task_id}")
        
        # Verificar que la tarea existe
        task = await task_manager.get_task(task_id)
        
        if not task:
            raise HTTPException(
                status_code=404,
                detail=f"Tarea {task_id} no encontrada"
            )
        
        if task['status'] != 'completed':
            raise HTTPException(
                status_code=400,
                detail=f"La tarea {task_id} no está completada. Estado actual: {task['status']}"
            )
        
        # Obtener resultados
        results = await result_manager.get_task_results(task_id)
        
        if not results:
            raise HTTPException(
                status_code=404,
                detail=f"No se encontraron resultados para la tarea {task_id}"
            )
        
        return TaskResultResponse(
            task_id=task_id,
            status=task['status'],
            extracted_data=results.get('extracted_data', []),
            total_items=results.get('total_items', 0),
            execution_time=results.get('execution_time'),
            metadata=task.get('metadata')
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error obteniendo resultados de tarea {task_id}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error interno del servidor: {str(e)}"
        )


@router.get("/", response_model=List[TaskStatusResponse])
async def list_tasks(
    status: Optional[str] = Query(None, description="Filtrar por estado"),
    limit: int = Query(50, ge=1, le=100, description="Número máximo de tareas a retornar"),
    offset: int = Query(0, ge=0, description="Número de tareas a omitir")
):
    """
    Listar tareas con filtros opcionales.
    
    Permite filtrar por estado y paginar resultados.
    """
    try:
        logger.info(f"📋 Listando tareas (status={status}, limit={limit}, offset={offset})")
        
        # Obtener tareas de MongoDB
        tasks = await task_manager.list_tasks(
            status=status,
            limit=limit,
            offset=offset
        )
        
        # Convertir a formato de respuesta
        task_responses = []
        for task in tasks:
            task_responses.append(TaskStatusResponse(
                task_id=task['task_id'],
                status=task['status'],
                progress=task.get('progress'),
                created_at=task['created_at'],
                started_at=task.get('started_at'),
                completed_at=task.get('completed_at'),
                errors=task.get('errors')
            ))
        
        logger.info(f"✅ Retornando {len(task_responses)} tareas")
        return task_responses
        
    except Exception as e:
        logger.error(f"❌ Error listando tareas: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error interno del servidor: {str(e)}"
        )


@router.delete("/{task_id}")
async def delete_task(task_id: str):
    """
    Eliminar una tarea y sus resultados asociados.
    
    Solo se pueden eliminar tareas que no estén en ejecución.
    """
    try:
        logger.info(f"🗑️ Eliminando tarea: {task_id}")
        
        # Verificar que la tarea existe
        task = await task_manager.get_task(task_id)
        
        if not task:
            raise HTTPException(
                status_code=404,
                detail=f"Tarea {task_id} no encontrada"
            )
        
        # Verificar que no esté en ejecución
        if task['status'] == 'running':
            raise HTTPException(
                status_code=400,
                detail=f"No se puede eliminar la tarea {task_id} porque está en ejecución"
            )
        
        # Eliminar tarea y resultados
        await task_manager.delete_task(task_id)
        await result_manager.delete_task_results(task_id)
        
        logger.info(f"✅ Tarea eliminada exitosamente: {task_id}")
        
        return {
            "message": f"Tarea {task_id} eliminada exitosamente",
            "task_id": task_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error eliminando tarea {task_id}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error interno del servidor: {str(e)}"
        )


@router.get("/stats/summary")
async def get_tasks_summary():
    """
    Obtener resumen estadístico de todas las tareas.
    
    Incluye conteos por estado y estadísticas generales.
    """
    try:
        logger.info("📊 Obteniendo resumen de tareas")
        
        # Obtener estadísticas de MongoDB
        stats = await result_manager.get_dashboard_stats()
        
        # Agregar información de tareas en ejecución
        running_count = task_executor.get_running_tasks_count()
        
        summary = {
            "total_tasks": stats.get('total_tasks', 0),
            "completed_tasks": stats.get('completed_tasks', 0),
            "failed_tasks": stats.get('failed_tasks', 0),
            "running_tasks": running_count,
            "total_extracted_items": stats.get('total_extracted_items', 0),
            "last_execution": stats.get('last_execution'),
            "success_rate": stats.get('success_rate', 0)
        }
        
        logger.info(f"✅ Resumen generado: {summary['total_tasks']} tareas totales")
        return summary
        
    except Exception as e:
        logger.error(f"❌ Error obteniendo resumen de tareas: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error interno del servidor: {str(e)}"
        )