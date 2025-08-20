"""
🎭 Endpoints de Scraping
API REST para scraping paramétrico con soporte React y multi-página
"""

import asyncio
import json
from datetime import datetime
from typing import List, Dict, Any, Optional
from uuid import uuid4
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session

from ..core.auth import get_current_user
from ..core.scraping_engine import ScrapingEngine, PageResult
from ..core.selector_engine import SelectorConfig, ExtractionMethod
from ..models.database import get_db
from ..models.auth_models import User
from ..models.scraping_models import ScrapingSession, ScrapingResult, ScrapingConfig
from ..schemas.scraping_schemas import (
    ScrapingConfigCreate, ScrapingConfigResponse, ScrapingExecuteRequest,
    ScrapingSessionResponse, ScrapingResultResponse, ScrapingResultsListResponse,
    ScrapingStatsResponse, ConfigValidationResponse, SelectorConfig as SelectorConfigSchema
)
from ..config import settings
import structlog

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/scraping", tags=["Scraping"])


@router.post("/config", response_model=ScrapingConfigResponse, status_code=status.HTTP_201_CREATED)
async def create_scraping_config(
    config_data: ScrapingConfigCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    Crear nueva configuración de scraping
    
    - **name**: Nombre descriptivo de la configuración
    - **description**: Descripción opcional
    - **selectors**: Diccionario de selectores por campo
    - **options**: Opciones de scraping (timeouts, delays, etc.)
    
    **Ejemplo de configuración:**
    ```json
    {
        "name": "Scraping de productos",
        "description": "Extrae título, precio e imagen de productos",
        "selectors": {
            "title": {
                "css_selector": "h1.product-title",
                "xpath_selector": "//h1[contains(@class, 'title')]",
                "extraction_method": "text",
                "required": true
            },
            "price": {
                "css_selector": ".price",
                "extraction_method": "text",
                "required": true
            },
            "images": {
                "css_selector": "img.product-image",
                "extraction_method": "src",
                "multiple": true,
                "required": false
            }
        },
        "options": {
            "page_timeout": 30000,
            "wait_for_selector": ".product-loaded",
            "delay_between_requests": 2.0
        }
    }
    ```
    """
    try:
        # Validar configuración
        validation_result = await validate_scraping_config(config_data)
        if not validation_result.valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Configuración inválida: {', '.join(validation_result.errors)}"
            )
        
        # Crear configuración en base de datos
        config = ScrapingConfig(
            name=config_data.name,
            description=config_data.description,
            selectors=config_data.selectors.dict() if config_data.selectors else {},
            options=config_data.options.dict() if config_data.options else {},
            user_id=current_user.id
        )
        
        db.add(config)
        db.commit()
        db.refresh(config)
        
        logger.info(
            "Configuración de scraping creada",
            config_id=config.id,
            user_id=current_user.id,
            name=config.name
        )
        
        return ScrapingConfigResponse(
            id=config.id,
            name=config.name,
            description=config.description,
            selectors=config.selectors,
            options=config.options,
            user_id=config.user_id,
            created_at=config.created_at,
            updated_at=config.updated_at,
            is_active=config.is_active
        )
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error creando configuración: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error interno: {str(e)}"
        )


@router.get("/config", response_model=List[ScrapingConfigResponse])
async def list_scraping_configs(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100
) -> Any:
    """
    Listar configuraciones de scraping del usuario
    
    - **skip**: Número de registros a omitir (paginación)
    - **limit**: Número máximo de registros a retornar
    """
    try:
        configs = db.query(ScrapingConfig).filter(
            ScrapingConfig.user_id == current_user.id,
            ScrapingConfig.is_active == True
        ).offset(skip).limit(limit).all()
        
        return [
            ScrapingConfigResponse(
                id=config.id,
                name=config.name,
                description=config.description,
                selectors=config.selectors,
                options=config.options,
                user_id=config.user_id,
                created_at=config.created_at,
                updated_at=config.updated_at,
                is_active=config.is_active
            )
            for config in configs
        ]
        
    except Exception as e:
        logger.error(f"Error listando configuraciones: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error interno: {str(e)}"
        )


@router.get("/config/{config_id}", response_model=ScrapingConfigResponse)
async def get_scraping_config(
    config_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    Obtener configuración específica de scraping
    """
    config = db.query(ScrapingConfig).filter(
        ScrapingConfig.id == config_id,
        ScrapingConfig.user_id == current_user.id,
        ScrapingConfig.is_active == True
    ).first()
    
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Configuración no encontrada"
        )
    
    return ScrapingConfigResponse(
        id=config.id,
        name=config.name,
        description=config.description,
        selectors=config.selectors,
        options=config.options,
        user_id=config.user_id,
        created_at=config.created_at,
        updated_at=config.updated_at,
        is_active=config.is_active
    )


@router.post("/execute", response_model=ScrapingSessionResponse)
async def execute_scraping(
    request: ScrapingExecuteRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    Ejecutar scraping con configuración específica
    
    **Dos formas de uso:**
    
    1. **Con configuración guardada:**
    ```json
    {
        "config_id": 123,
        "urls": ["https://example.com/page1", "https://example.com/page2"]
    }
    ```
    
    2. **Con configuración inline:**
    ```json
    {
        "urls": ["https://example.com"],
        "config": {
            "selectors": {
                "title": {
                    "css_selector": "h1",
                    "extraction_method": "text"
                }
            }
        }
    }
    ```
    
    **Opciones avanzadas:**
    - **async_execution**: Ejecutar en background (recomendado para múltiples URLs)
    - **store_results**: Guardar resultados en base de datos
    """
    try:
        # Validar request
        if not request.config_id and not request.config:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Debe proporcionar config_id o config"
            )
        
        if not request.urls:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Debe proporcionar al menos una URL"
            )
        
        # Obtener configuración
        if request.config_id:
            config_db = db.query(ScrapingConfig).filter(
                ScrapingConfig.id == request.config_id,
                ScrapingConfig.user_id == current_user.id,
                ScrapingConfig.is_active == True
            ).first()
            
            if not config_db:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Configuración no encontrada"
                )
            
            selectors_dict = config_db.selectors
            options_dict = config_db.options
            config_name = config_db.name
        else:
            selectors_dict = request.config.selectors.dict() if request.config.selectors else {}
            options_dict = request.config.options.dict() if request.config.options else {}
            config_name = "Configuración inline"
        
        # Crear sesión de scraping
        session = ScrapingSession(
            session_id=str(uuid4()),
            user_id=current_user.id,
            config_id=request.config_id,
            urls=request.urls,
            status="pending",
            total_urls=len(request.urls)
        )
        
        db.add(session)
        db.commit()
        db.refresh(session)
        
        logger.info(
            "Sesión de scraping iniciada",
            session_id=session.session_id,
            user_id=current_user.id,
            urls_count=len(request.urls),
            async_execution=request.async_execution
        )
        
        # Ejecutar scraping
        if request.async_execution:
            # Ejecutar en background
            background_tasks.add_task(
                _execute_scraping_background,
                session.id,
                request.urls,
                selectors_dict,
                options_dict,
                request.store_results,
                db
            )
            
            return ScrapingSessionResponse(
                id=session.id,
                session_id=session.session_id,
                status="running",
                total_urls=session.total_urls,
                completed_urls=0,
                success_count=0,
                error_count=0,
                created_at=session.created_at,
                started_at=session.started_at,
                completed_at=None,
                results=[]
            )
        else:
            # Ejecutar sincrónicamente
            results = await _execute_scraping_sync(
                session.id,
                request.urls,
                selectors_dict,
                options_dict,
                request.store_results,
                db
            )
            
            return results
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error ejecutando scraping: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error interno: {str(e)}"
        )


@router.get("/session/{session_id}", response_model=ScrapingSessionResponse)
async def get_scraping_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    Obtener estado de una sesión de scraping
    """
    session = db.query(ScrapingSession).filter(
        ScrapingSession.session_id == session_id,
        ScrapingSession.user_id == current_user.id
    ).first()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Sesión no encontrada"
        )
    
    # Obtener resultados
    results = db.query(ScrapingResult).filter(
        ScrapingResult.session_id == session.id
    ).all()
    
    return ScrapingSessionResponse(
        id=session.id,
        session_id=session.session_id,
        status=session.status,
        total_urls=session.total_urls,
        completed_urls=session.completed_urls,
        success_count=session.success_count,
        error_count=session.error_count,
        created_at=session.created_at,
        started_at=session.started_at,
        completed_at=session.completed_at,
        results=[
            ScrapingResultResponse(
                id=result.id,
                url=result.url,
                success=result.success,
                data=result.data,
                errors=result.errors,
                load_time=result.load_time,
                extraction_time=result.extraction_time,
                created_at=result.created_at
            )
            for result in results
        ]
    )


@router.get("/results", response_model=ScrapingResultsListResponse)
async def list_scraping_results(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    session_id: Optional[str] = None,
    success_only: bool = False,
    skip: int = 0,
    limit: int = 100
) -> Any:
    """
    Listar resultados de scraping
    
    - **session_id**: Filtrar por sesión específica
    - **success_only**: Solo resultados exitosos
    - **skip**: Paginación - registros a omitir
    - **limit**: Paginación - máximo de registros
    """
    try:
        query = db.query(ScrapingResult).join(ScrapingSession).filter(
            ScrapingSession.user_id == current_user.id
        )
        
        if session_id:
            session = db.query(ScrapingSession).filter(
                ScrapingSession.session_id == session_id,
                ScrapingSession.user_id == current_user.id
            ).first()
            if session:
                query = query.filter(ScrapingResult.session_id == session.id)
        
        if success_only:
            query = query.filter(ScrapingResult.success == True)
        
        total = query.count()
        results = query.offset(skip).limit(limit).all()
        
        return ScrapingResultsListResponse(
            total=total,
            skip=skip,
            limit=limit,
            results=[
                ScrapingResultResponse(
                    id=result.id,
                    url=result.url,
                    success=result.success,
                    data=result.data,
                    errors=result.errors,
                    load_time=result.load_time,
                    extraction_time=result.extraction_time,
                    created_at=result.created_at
                )
                for result in results
            ]
        )
        
    except Exception as e:
        logger.error(f"Error listando resultados: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error interno: {str(e)}"
        )


@router.post("/validate-config", response_model=ConfigValidationResponse)
async def validate_scraping_config(
    config_data: ScrapingConfigCreate,
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Validar configuración de scraping sin guardarla
    
    Verifica:
    - Sintaxis de selectores CSS y XPath
    - Configuración de opciones
    - Métodos de extracción válidos
    """
    errors = []
    warnings = []
    
    try:
        # Validar selectores
        if config_data.selectors:
            from ..core.selector_engine import SelectorEngine
            selector_engine = SelectorEngine()
            
            for field_name, selector_config in config_data.selectors.items():
                # Validar CSS
                if selector_config.css_selector:
                    is_valid, error = selector_engine.validate_css_selector(selector_config.css_selector)
                    if not is_valid:
                        errors.append(f"Campo '{field_name}' - CSS: {error}")
                
                # Validar XPath
                if selector_config.xpath_selector:
                    is_valid, error = selector_engine.validate_xpath_selector(selector_config.xpath_selector)
                    if not is_valid:
                        errors.append(f"Campo '{field_name}' - XPath: {error}")
                
                # Validar que tenga al menos un selector
                if not selector_config.css_selector and not selector_config.xpath_selector and not selector_config.text_selector:
                    errors.append(f"Campo '{field_name}' debe tener al menos un selector (CSS, XPath o texto)")
                
                # Validar método de extracción con atributo
                if selector_config.extraction_method == "attribute" and not selector_config.attribute_name:
                    errors.append(f"Campo '{field_name}' con método 'attribute' requiere 'attribute_name'")
        
        # Validar opciones
        if config_data.options:
            if config_data.options.page_timeout and config_data.options.page_timeout < 1000:
                warnings.append("page_timeout muy bajo, recomendado mínimo 5000ms")
            
            if config_data.options.delay_between_requests and config_data.options.delay_between_requests < 0.5:
                warnings.append("delay_between_requests muy bajo, puede causar rate limiting")
        
        return ConfigValidationResponse(
            valid=len(errors) == 0,
            errors=errors,
            warnings=warnings
        )
        
    except Exception as e:
        return ConfigValidationResponse(
            valid=False,
            errors=[f"Error validando configuración: {str(e)}"],
            warnings=[]
        )


@router.get("/stats", response_model=ScrapingStatsResponse)
async def get_scraping_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    Obtener estadísticas de scraping del usuario
    """
    try:
        # Estadísticas de sesiones
        total_sessions = db.query(ScrapingSession).filter(
            ScrapingSession.user_id == current_user.id
        ).count()
        
        completed_sessions = db.query(ScrapingSession).filter(
            ScrapingSession.user_id == current_user.id,
            ScrapingSession.status == "completed"
        ).count()
        
        # Estadísticas de resultados
        total_results = db.query(ScrapingResult).join(ScrapingSession).filter(
            ScrapingSession.user_id == current_user.id
        ).count()
        
        successful_results = db.query(ScrapingResult).join(ScrapingSession).filter(
            ScrapingSession.user_id == current_user.id,
            ScrapingResult.success == True
        ).count()
        
        # Configuraciones activas
        active_configs = db.query(ScrapingConfig).filter(
            ScrapingConfig.user_id == current_user.id,
            ScrapingConfig.is_active == True
        ).count()
        
        return ScrapingStatsResponse(
            total_sessions=total_sessions,
            completed_sessions=completed_sessions,
            total_results=total_results,
            successful_results=successful_results,
            success_rate=round((successful_results / max(total_results, 1)) * 100, 2),
            active_configs=active_configs
        )
        
    except Exception as e:
        logger.error(f"Error obteniendo estadísticas: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error interno: {str(e)}"
        )


# Funciones auxiliares para ejecución de scraping

async def _execute_scraping_sync(
    session_id: int,
    urls: List[str],
    selectors_dict: Dict[str, Any],
    options_dict: Dict[str, Any],
    store_results: bool,
    db: Session
) -> ScrapingSessionResponse:
    """Ejecutar scraping sincrónicamente"""
    session = db.query(ScrapingSession).filter(ScrapingSession.id == session_id).first()
    
    try:
        session.status = "running"
        session.started_at = datetime.utcnow()
        db.commit()
        
        # Convertir configuración a objetos
        selectors = {}
        for field_name, selector_data in selectors_dict.items():
            selectors[field_name] = SelectorConfig(**selector_data)
        
        # Ejecutar scraping
        async with ScrapingEngine() as engine:
            results = await engine.scrape_multiple_pages(
                urls=urls,
                selectors=selectors,
                options=None  # TODO: Convertir options_dict a ScrapingOptions
            )
        
        # Procesar resultados
        session.completed_urls = len(results)
        session.success_count = len([r for r in results if r.success])
        session.error_count = len([r for r in results if not r.success])
        session.status = "completed"
        session.completed_at = datetime.utcnow()
        
        result_responses = []
        
        if store_results:
            # Guardar en base de datos
            for result in results:
                db_result = ScrapingResult(
                    session_id=session.id,
                    url=result.url,
                    success=result.success,
                    data=result.data,
                    errors=result.errors,
                    load_time=result.load_time,
                    extraction_time=result.extraction_time
                )
                db.add(db_result)
                db.commit()
                db.refresh(db_result)
                
                result_responses.append(ScrapingResultResponse(
                    id=db_result.id,
                    url=db_result.url,
                    success=db_result.success,
                    data=db_result.data,
                    errors=db_result.errors,
                    load_time=db_result.load_time,
                    extraction_time=db_result.extraction_time,
                    created_at=db_result.created_at
                ))
        else:
            # Solo retornar resultados sin guardar
            for i, result in enumerate(results):
                result_responses.append(ScrapingResultResponse(
                    id=i,
                    url=result.url,
                    success=result.success,
                    data=result.data,
                    errors=result.errors,
                    load_time=result.load_time,
                    extraction_time=result.extraction_time,
                    created_at=result.timestamp
                ))
        
        db.commit()
        
        return ScrapingSessionResponse(
            id=session.id,
            session_id=session.session_id,
            status=session.status,
            total_urls=session.total_urls,
            completed_urls=session.completed_urls,
            success_count=session.success_count,
            error_count=session.error_count,
            created_at=session.created_at,
            started_at=session.started_at,
            completed_at=session.completed_at,
            results=result_responses
        )
        
    except Exception as e:
        session.status = "failed"
        session.completed_at = datetime.utcnow()
        session.error_message = str(e)
        db.commit()
        
        logger.error(f"Error en scraping sincrónco: {e}")
        raise


async def _execute_scraping_background(
    session_id: int,
    urls: List[str],
    selectors_dict: Dict[str, Any],
    options_dict: Dict[str, Any],
    store_results: bool,
    db: Session
):
    """Ejecutar scraping en background"""
    # Esta función se ejecutaría en background
    # Por simplicidad, aquí solo actualizamos el estado
    session = db.query(ScrapingSession).filter(ScrapingSession.id == session_id).first()
    
    try:
        session.status = "running"
        session.started_at = datetime.utcnow()
        db.commit()
        
        # Simular procesamiento (en implementación real, ejecutar scraping aquí)
        await asyncio.sleep(2)
        
        session.status = "completed"
        session.completed_at = datetime.utcnow()
        session.completed_urls = len(urls)
        session.success_count = len(urls)  # Simulado
        db.commit()
        
    except Exception as e:
        session.status = "failed"
        session.error_message = str(e)
        session.completed_at = datetime.utcnow()
        db.commit()
        
        logger.error(f"Error en scraping background: {e}")