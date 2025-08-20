"""Router para el dashboard de visualización de datos."""

import asyncio
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Any
from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field
import logging
import json

from app.core.mongodb import task_manager, result_manager
from app.core.task_engine import task_executor
from app.config import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/dashboard", tags=["dashboard"])
templates = Jinja2Templates(directory="app/templates")


# Modelos Pydantic
class DashboardStats(BaseModel):
    """Modelo para estadísticas del dashboard."""
    total_tasks: int = Field(..., description="Total de tareas")
    completed_tasks: int = Field(..., description="Tareas completadas")
    failed_tasks: int = Field(..., description="Tareas fallidas")
    running_tasks: int = Field(..., description="Tareas en ejecución")
    pending_tasks: int = Field(..., description="Tareas pendientes")
    total_extracted_items: int = Field(..., description="Total de elementos extraídos")
    success_rate: float = Field(..., description="Tasa de éxito")
    last_execution: Optional[str] = Field(None, description="Última ejecución")


class ExtractedDataItem(BaseModel):
    """Modelo para elemento de datos extraídos."""
    id: str = Field(..., description="ID único del elemento")
    task_id: str = Field(..., description="ID de la tarea")
    type: str = Field(..., description="Tipo de datos")
    description: str = Field(..., description="Descripción")
    source_url: str = Field(..., description="URL de origen")
    extracted_at: str = Field(..., description="Timestamp de extracción")
    data: Dict[str, Any] = Field(..., description="Datos extraídos")


class TaskSummary(BaseModel):
    """Modelo para resumen de tareas."""
    task_id: str = Field(..., description="ID de la tarea")
    name: str = Field(..., description="Nombre de la tarea")
    status: str = Field(..., description="Estado")
    created_at: str = Field(..., description="Fecha de creación")
    completed_at: Optional[str] = Field(None, description="Fecha de finalización")
    extracted_items: int = Field(..., description="Elementos extraídos")
    duration: Optional[float] = Field(None, description="Duración en segundos")


class CreateTaskRequest(BaseModel):
    """Modelo para crear una nueva tarea de scraping."""
    name: str = Field(..., description="Nombre de la tarea")
    url: str = Field(..., description="URL a scrapear")
    task_type: str = Field("basic", description="Tipo de tarea")
    selectors: Optional[Dict[str, str]] = Field(None, description="Selectores CSS")
    description: Optional[str] = Field(None, description="Descripción de la tarea")
    parameters: Optional[Dict[str, Any]] = Field(None, description="Parámetros adicionales")


@router.get("/favicon.ico")
async def get_favicon():
    """Servir el favicon del dashboard."""
    return FileResponse("app/static/favicon.ico", media_type="image/svg+xml")


@router.get("/", response_class=HTMLResponse)
async def dashboard_home(request: Request):
    """
    Página principal del dashboard con interfaz web.
    
    Muestra una interfaz completa con tablas, gráficos y filtros.
    """
    try:
        logger.info("🏠 Iniciando carga del dashboard")
        
        # Obtener estadísticas básicas con manejo de errores
        try:
            stats = await get_dashboard_statistics()
            logger.info(f"📊 Estadísticas obtenidas: {stats.total_tasks} tareas")
        except Exception as stats_error:
            logger.error(f"❌ Error obteniendo estadísticas: {str(stats_error)}")
            # Usar estadísticas por defecto si hay error
            stats = {
                'total_tasks': 0,
                'completed_tasks': 0,
                'running_tasks': 0,
                'failed_tasks': 0,
                'pending_tasks': 0,
                'total_extracted_items': 0,
                'success_rate': 0.0
            }
        
        # Usar template refactorizado
        dashboard_title = getattr(settings, 'dashboard_title', 'Dashboard de Scraping')
        logger.info(f"🎨 Cargando template refactorizado del dashboard: {dashboard_title}")
        
        return templates.TemplateResponse(
            "dashboard_refactored.html",
            {
                "request": request,
                "title": dashboard_title,
                "stats": stats
            }
        )

    except Exception as e:
        logger.error(f"❌ Error crítico generando dashboard: {str(e)}")
        logger.error(f"📍 Tipo de error: {type(e).__name__}")
        
        # Generar página de error simple
        error_html = f"""
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Error - Dashboard</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
</head>
<body class="bg-light">
    <div class="container mt-5">
        <div class="row justify-content-center">
            <div class="col-md-6">
                <div class="card">
                    <div class="card-body text-center">
                        <h1 class="text-danger">⚠️ Error del Dashboard</h1>
                        <p class="text-muted">Ha ocurrido un error al cargar el dashboard.</p>
                        <p><strong>Error:</strong> {str(e)}</p>
                        <a href="/dashboard/" class="btn btn-primary">Reintentar</a>
                        <a href="/docs" class="btn btn-secondary">API Docs</a>
                    </div>
                </div>
            </div>
        </div>
    </div>
</body>
</html>
        """
        
        return HTMLResponse(content=error_html, status_code=500)


@router.get("/api/stats", response_model=DashboardStats)
async def get_dashboard_statistics():
    """
    Obtener estadísticas completas del dashboard.
    
    Incluye conteos de tareas por estado y métricas de rendimiento.
    """
    try:
        logger.info("📊 Obteniendo estadísticas del dashboard")
        
        # Obtener estadísticas de MongoDB con manejo de errores
        try:
            mongo_stats = await result_manager.get_dashboard_stats()
            logger.info(f"📈 Estadísticas de MongoDB obtenidas: {mongo_stats}")
        except Exception as mongo_error:
            logger.error(f"❌ Error obteniendo estadísticas de MongoDB: {str(mongo_error)}")
            mongo_stats = {}
        
        # Obtener tareas en ejecución con manejo de errores
        try:
            running_count = task_executor.get_running_tasks_count()
            logger.info(f"🏃 Tareas en ejecución: {running_count}")
        except Exception as running_error:
            logger.error(f"❌ Error obteniendo tareas en ejecución: {str(running_error)}")
            running_count = 0
        
        # Calcular tareas pendientes (estimación)
        total_tasks = mongo_stats.get('total_tasks', 0)
        completed_tasks = mongo_stats.get('completed_tasks', 0)
        failed_tasks = mongo_stats.get('failed_tasks', 0)
        pending_tasks = max(0, total_tasks - completed_tasks - failed_tasks - running_count)
        
        # Calcular tasa de éxito
        success_rate = 0.0
        if total_tasks > 0:
            success_rate = (completed_tasks / total_tasks) * 100
        
        stats = DashboardStats(
            total_tasks=total_tasks,
            completed_tasks=completed_tasks,
            failed_tasks=failed_tasks,
            running_tasks=running_count,
            pending_tasks=pending_tasks,
            total_extracted_items=mongo_stats.get('extracted_items', 0),
            success_rate=success_rate,
            last_execution=mongo_stats.get('last_execution')
        )
        
        logger.info(f"✅ Estadísticas generadas: {stats.total_tasks} tareas totales, {stats.success_rate:.1f}% éxito")
        return stats
        
    except Exception as e:
        logger.error(f"❌ Error crítico obteniendo estadísticas: {str(e)}")
        # Devolver estadísticas por defecto en lugar de lanzar excepción
        return DashboardStats(
            total_tasks=0,
            completed_tasks=0,
            failed_tasks=0,
            running_tasks=0,
            pending_tasks=0,
            total_extracted_items=0,
            success_rate=0.0,
            last_execution=None
        )


@router.get("/api/extracted-data")
async def get_extracted_data(
    date_from: Optional[str] = Query(None, description="Fecha desde (YYYY-MM-DD)"),
    date_to: Optional[str] = Query(None, description="Fecha hasta (YYYY-MM-DD)"),
    source_url: Optional[str] = Query(None, description="Filtrar por URL de origen"),
    data_type: Optional[str] = Query(None, description="Filtrar por tipo de datos"),
    description: Optional[str] = Query(None, description="Filtrar por descripción"),
    page: int = Query(1, ge=1, description="Número de página"),
    page_size: int = Query(50, ge=1, le=200, description="Elementos por página")
):
    """
    Obtener datos extraídos con filtros opcionales y paginación.
    
    Permite filtrar por fecha, URL, tipo y descripción.
    """
    try:
        logger.info(f"📋 Obteniendo datos extraídos (page={page}, page_size={page_size})")
        
        # Convertir fechas si están presentes
        date_from_dt = None
        date_to_dt = None
        if date_from:
            date_from_dt = datetime.fromisoformat(f"{date_from}T00:00:00+00:00")
        if date_to:
            date_to_dt = datetime.fromisoformat(f"{date_to}T23:59:59+00:00")
        
        # Calcular skip para paginación
        skip = (page - 1) * page_size
        
        # Obtener datos usando el nuevo método
        result = await result_manager.get_extracted_data_filtered(
            data_type=data_type,
            url_filter=source_url,
            date_from=date_from_dt,
            date_to=date_to_dt,
            limit=page_size,
            skip=skip
        )
        
        # Convertir a formato de respuesta
        data_items = []
        for item in result['data']:
            data_items.append({
                "id": item['id'],
                "task_id": item['task_id'],
                "type": item.get('data_type', 'unknown'),
                "description": item.get('description', ''),
                "source_url": item.get('url', ''),
                "extracted_at": item.get('extracted_at', ''),
                "data": item.get('data', {})
            })
        
        # Retornar con información de paginación
        response = {
            "data": data_items,
            "total": result['total'],
            "page": result['page'],
            "page_size": result['page_size'],
            "total_pages": result['total_pages']
        }
        
        logger.info(f"✅ Retornando {len(data_items)} elementos de datos (página {page} de {result['total_pages']})")
        return response
        
    except Exception as e:
        logger.error(f"❌ Error obteniendo datos extraídos: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error interno del servidor: {str(e)}"
        )


@router.post("/api/tasks")
async def create_task(task_request: CreateTaskRequest):
    """
    Crear una nueva tarea de scraping desde el dashboard.
    """
    try:
        logger.info(f"🆕 Creando nueva tarea: {task_request.name}")
        
        # Preparar parámetros de la tarea
        task_params = {
            "name": task_request.name,
            "url": task_request.url,
            "type": task_request.task_type,
            "description": task_request.description or f"Tarea de scraping para {task_request.url}",
            "parameters": task_request.parameters or {},
            "selectors": task_request.selectors or {}
        }
        
        # Crear la tarea en MongoDB
        task_id = await task_manager.create_task(
            task_type=task_request.task_type,
            url=task_request.url,
            name=task_request.name,
            parameters=task_params
        )
        
        if not task_id:
            raise HTTPException(
                status_code=500,
                detail="No se pudo crear la tarea"
            )
        
        logger.info(f"✅ Tarea creada exitosamente: {task_id}")
        
        return {
            "message": "Tarea creada exitosamente",
            "task_id": task_id,
            "name": task_request.name,
            "url": task_request.url,
            "status": "pending"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error creando tarea: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error interno del servidor: {str(e)}"
        )


@router.post("/api/tasks/{task_id}/start")
async def start_task(task_id: str):
    """
    Iniciar una tarea específica.
    """
    try:
        logger.info(f"▶️ Iniciando tarea: {task_id}")
        
        # Verificar que la tarea existe
        task = await task_manager.get_task(task_id)
        if not task:
            raise HTTPException(
                status_code=404,
                detail=f"Tarea {task_id} no encontrada"
            )
        
        # Verificar que la tarea no esté ya en ejecución
        if task_executor.is_task_running(task_id):
            raise HTTPException(
                status_code=400,
                detail=f"La tarea {task_id} ya está en ejecución"
            )
        
        # Iniciar la tarea
        success = await task_executor.execute_task(task_id)
        
        if not success:
            raise HTTPException(
                status_code=500,
                detail=f"No se pudo iniciar la tarea {task_id}"
            )
        
        logger.info(f"✅ Tarea {task_id} iniciada exitosamente")
        
        return {
            "message": f"Tarea {task_id} iniciada exitosamente",
            "task_id": task_id,
            "status": "running"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error iniciando tarea {task_id}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error interno del servidor: {str(e)}"
        )


@router.get("/api/extracted-data/{item_id}")
async def get_extracted_data_item(item_id: str):
    """
    Obtener un elemento específico de datos extraídos.
    
    Retorna la estructura JSON completa del elemento.
    """
    try:
        logger.info(f"📄 Obteniendo elemento de datos: {item_id}")
        
        # Obtener elemento de MongoDB
        item = await result_manager.get_extracted_data_item(item_id)
        
        if not item:
            raise HTTPException(
                status_code=404,
                detail=f"Elemento {item_id} no encontrado"
            )
        
        # Convertir ObjectId a string para JSON
        item['_id'] = str(item['_id'])
        
        logger.info(f"✅ Elemento encontrado: {item_id}")
        return item
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error obteniendo elemento {item_id}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error interno del servidor: {str(e)}"
        )


@router.get("/api/tasks")
async def get_tasks_summary(
    status: Optional[str] = Query(None, description="Filtrar por estado"),
    page: int = Query(1, ge=1, description="Número de página"),
    page_size: int = Query(20, ge=1, le=100, description="Tareas por página")
):
    """
    Obtener resumen de tareas con filtros y paginación.
    
    Incluye información básica y métricas de rendimiento.
    """
    try:
        logger.info(f"📋 Obteniendo resumen de tareas (page={page}, page_size={page_size}, status={status})")
        
        # Calcular skip para paginación
        skip = (page - 1) * page_size
        
        # Obtener tareas de MongoDB
        tasks = await task_manager.list_tasks(
            status=status,
            limit=page_size,
            skip=skip
        )
        
        # Contar total de tareas
        from app.core.mongodb import tasks_collection
        query = {}
        if status:
            query["status"] = status
        total_tasks = await tasks_collection.count_documents(query)
        
        # Convertir a formato de respuesta
        task_summaries = []
        for task in tasks:
            # Calcular duración si está completada
            duration = None
            if task.get('completed_at') and task.get('started_at'):
                try:
                    start = task['started_at'] if isinstance(task['started_at'], datetime) else datetime.fromisoformat(str(task['started_at']).replace('Z', '+00:00'))
                    end = task['completed_at'] if isinstance(task['completed_at'], datetime) else datetime.fromisoformat(str(task['completed_at']).replace('Z', '+00:00'))
                    duration = (end - start).total_seconds()
                except:
                    duration = None
            
            # Obtener número de elementos extraídos
            extracted_items = 0
            if task['status'] == 'completed':
                results = await result_manager.get_task_results(task.get('id', task.get('_id', '')))
                if results:
                    extracted_items = len(results) if isinstance(results, list) else results.get('total_items', 0)
            
            task_summaries.append({
                "task_id": task.get('id', str(task.get('_id', ''))),
                "name": task.get('name', task.get('type', 'Sin nombre')),
                "status": task['status'],
                "created_at": task['created_at'].isoformat() if isinstance(task['created_at'], datetime) else str(task['created_at']),
                "completed_at": task['completed_at'].isoformat() if task.get('completed_at') and isinstance(task['completed_at'], datetime) else str(task.get('completed_at', '')),
                "extracted_items": extracted_items,
                "duration": duration
            })
        
        # Calcular total de páginas
        total_pages = (total_tasks + page_size - 1) // page_size
        
        response = {
            "data": task_summaries,
            "total": total_tasks,
            "page": page,
            "page_size": page_size,
            "total_pages": total_pages
        }
        
        logger.info(f"✅ Retornando {len(task_summaries)} resúmenes de tareas (página {page} de {total_pages})")
        return response
        
    except Exception as e:
        logger.error(f"❌ Error obteniendo resumen de tareas: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error interno del servidor: {str(e)}"
        )


@router.get("/api/tasks/{task_id}/status")
async def get_task_status(task_id: str):
    """
    Obtener el estado y detalles de una tarea específica.
    """
    try:
        logger.info(f"📋 Obteniendo estado de tarea: {task_id}")
        
        # Obtener tarea de MongoDB
        task = await task_manager.get_task(task_id)
        
        if not task:
            raise HTTPException(
                status_code=404,
                detail=f"Tarea {task_id} no encontrada"
            )
        
        # Obtener información adicional si está completada
        extracted_items = 0
        if task['status'] == 'completed':
            results = await result_manager.get_task_results(task_id)
            if results:
                extracted_items = len(results) if isinstance(results, list) else results.get('total_items', 0)
        
        response = {
            "task_id": task.get('id', str(task.get('_id', ''))),
            "status": task['status'],
            "name": task.get('name', task.get('type', 'Sin nombre')),
            "created_at": task['created_at'].isoformat() if isinstance(task['created_at'], datetime) else str(task['created_at']),
            "updated_at": task['updated_at'].isoformat() if isinstance(task['updated_at'], datetime) else str(task['updated_at']),
            "completed_at": task['completed_at'].isoformat() if task.get('completed_at') and isinstance(task['completed_at'], datetime) else None,
            "extracted_items": extracted_items,
            "parameters": task.get('parameters', {}),
            "error_message": task.get('error_message')
        }
        
        logger.info(f"✅ Retornando estado de tarea {task_id}: {task['status']}")
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error obteniendo estado de tarea {task_id}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error interno del servidor: {str(e)}"
        )


@router.get("/api/tasks/{task_id}/results")
async def get_task_results_dashboard(task_id: str):
    """
    Obtener los resultados de una tarea específica.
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
        
        # Obtener resultados
        results = await result_manager.get_task_results(task_id)
        
        if not results:
            return {
                "task_id": task_id,
                "status": task['status'],
                "results": [],
                "total_items": 0
            }
        
        response = {
            "task_id": task_id,
            "status": task['status'],
            "results": results if isinstance(results, list) else [results],
            "total_items": len(results) if isinstance(results, list) else 1
        }
        
        logger.info(f"✅ Retornando resultados de tarea {task_id}: {response['total_items']} elementos")
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error obteniendo resultados de tarea {task_id}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error interno del servidor: {str(e)}"
        )


@router.delete("/api/tasks/{task_id}")
async def delete_task(task_id: str):
    """
    Eliminar una tarea y sus resultados asociados.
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
        
        # Eliminar tarea
        deleted = await task_manager.delete_task(task_id)
        
        if not deleted:
            raise HTTPException(
                status_code=500,
                detail=f"No se pudo eliminar la tarea {task_id}"
            )
        
        logger.info(f"✅ Tarea {task_id} eliminada exitosamente")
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


@router.get("/api/export")
async def export_data(
    format: str = Query("json", description="Formato de exportación: json, csv"),
    date_from: Optional[str] = Query(None, description="Fecha desde (YYYY-MM-DD)"),
    date_to: Optional[str] = Query(None, description="Fecha hasta (YYYY-MM-DD)")
):
    """
    Exportar datos extraídos en diferentes formatos.
    
    Soporta JSON y CSV con filtros de fecha opcionales.
    """
    try:
        logger.info(f"📤 Exportando datos en formato {format}")
        
        # Convertir fechas si están presentes
        date_from_dt = None
        date_to_dt = None
        if date_from:
            date_from_dt = datetime.fromisoformat(f"{date_from}T00:00:00+00:00")
        if date_to:
            date_to_dt = datetime.fromisoformat(f"{date_to}T23:59:59+00:00")
        
        # Obtener datos
        result = await result_manager.get_extracted_data_filtered(
            date_from=date_from_dt,
            date_to=date_to_dt,
            limit=1000,  # Límite para exportación
            skip=0
        )
        extracted_data = result['data']
        
        if format.lower() == 'json':
            # Exportar como JSON
            export_data = []
            for item in extracted_data:
                item['_id'] = str(item['_id'])
                export_data.append(item)
            
            return JSONResponse(
                content=export_data,
                headers={
                    'Content-Disposition': f'attachment; filename="scraped_data_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json"'
                }
            )
        
        elif format.lower() == 'csv':
            # Exportar como CSV (implementación básica)
            import csv
            import io
            
            output = io.StringIO()
            writer = csv.writer(output)
            
            # Escribir encabezados
            writer.writerow(['task_id', 'data_type', 'description', 'url', 'extracted_at', 'data_json'])
            
            # Escribir datos
            for item in extracted_data:
                writer.writerow([
                    item.get('task_id', ''),
                    item.get('data_type', ''),
                    item.get('description', ''),
                    item.get('url', ''),
                    item.get('extracted_at', ''),
                    json.dumps(item.get('data', {}), ensure_ascii=False)
                ])
            
            csv_content = output.getvalue()
            output.close()
            
            return JSONResponse(
                content={'csv_data': csv_content},
                headers={
                    'Content-Disposition': f'attachment; filename="scraped_data_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv"'
                }
            )
        
        else:
            raise HTTPException(
                status_code=400,
                detail=f"Formato no soportado: {format}. Use 'json' o 'csv'"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error exportando datos: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error interno del servidor: {str(e)}"
        )