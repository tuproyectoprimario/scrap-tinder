"""
👑 Endpoints de Administración
API REST para administración del sistema de scraping
"""

from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, desc

from ..core.auth import get_current_admin_user
from ..models.database import get_db
from ..models.auth_models import User
from ..models.scraping_models import ScrapingSession, ScrapingResult, ScrapingConfig
from ..schemas.auth_schemas import UserResponse, UserUpdate
from ..schemas.scraping_schemas import ScrapingSessionResponse, ScrapingStatsResponse
import structlog

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/users", response_model=List[UserResponse])
async def list_users(
    current_admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
    is_active: Optional[bool] = None
) -> Any:
    """
    Listar todos los usuarios del sistema
    
    - **skip**: Registros a omitir (paginación)
    - **limit**: Máximo de registros a retornar
    - **is_active**: Filtrar por estado activo/inactivo
    """
    try:
        query = db.query(User)
        
        if is_active is not None:
            query = query.filter(User.is_active == is_active)
        
        users = query.offset(skip).limit(limit).all()
        
        return [
            UserResponse(
                id=user.id,
                username=user.username,
                email=user.email,
                full_name=user.full_name,
                is_active=user.is_active,
                is_admin=user.is_admin,
                created_at=user.created_at,
                last_login=user.last_login,
                rate_limit_requests=user.rate_limit_requests,
                rate_limit_window=user.rate_limit_window
            )
            for user in users
        ]
        
    except Exception as e:
        logger.error(f"Error listando usuarios: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error interno: {str(e)}"
        )


@router.get("/users/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: int,
    current_admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    Obtener información detallada de un usuario
    """
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado"
        )
    
    return UserResponse(
        id=user.id,
        username=user.username,
        email=user.email,
        full_name=user.full_name,
        is_active=user.is_active,
        is_admin=user.is_admin,
        created_at=user.created_at,
        last_login=user.last_login,
        rate_limit_requests=user.rate_limit_requests,
        rate_limit_window=user.rate_limit_window
    )


@router.put("/users/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: int,
    user_update: UserUpdate,
    current_admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    Actualizar información de un usuario
    
    Permite modificar:
    - Estado activo/inactivo
    - Permisos de administrador
    - Límites de rate limiting
    - Información personal
    """
    try:
        user = db.query(User).filter(User.id == user_id).first()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuario no encontrado"
            )
        
        # Prevenir que el admin se desactive a sí mismo
        if user.id == current_admin.id and user_update.is_active is False:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No puedes desactivar tu propia cuenta"
            )
        
        # Actualizar campos
        update_data = user_update.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(user, field, value)
        
        user.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(user)
        
        logger.info(
            "Usuario actualizado por admin",
            admin_id=current_admin.id,
            user_id=user.id,
            changes=list(update_data.keys())
        )
        
        return UserResponse(
            id=user.id,
            username=user.username,
            email=user.email,
            full_name=user.full_name,
            is_active=user.is_active,
            is_admin=user.is_admin,
            created_at=user.created_at,
            last_login=user.last_login,
            rate_limit_requests=user.rate_limit_requests,
            rate_limit_window=user.rate_limit_window
        )
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error actualizando usuario: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error interno: {str(e)}"
        )


@router.delete("/users/{user_id}")
async def delete_user(
    user_id: int,
    current_admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    Eliminar un usuario del sistema
    
    **Nota:** Esta acción es irreversible y eliminará:
    - El usuario
    - Todas sus configuraciones de scraping
    - Todas sus sesiones y resultados
    """
    try:
        user = db.query(User).filter(User.id == user_id).first()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuario no encontrado"
            )
        
        # Prevenir que el admin se elimine a sí mismo
        if user.id == current_admin.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No puedes eliminar tu propia cuenta"
            )
        
        # Eliminar datos relacionados
        db.query(ScrapingResult).filter(
            ScrapingResult.session_id.in_(
                db.query(ScrapingSession.id).filter(ScrapingSession.user_id == user_id)
            )
        ).delete(synchronize_session=False)
        
        db.query(ScrapingSession).filter(ScrapingSession.user_id == user_id).delete()
        db.query(ScrapingConfig).filter(ScrapingConfig.user_id == user_id).delete()
        
        # Eliminar usuario
        db.delete(user)
        db.commit()
        
        logger.warning(
            "Usuario eliminado por admin",
            admin_id=current_admin.id,
            deleted_user_id=user_id,
            deleted_username=user.username
        )
        
        return {"message": f"Usuario {user.username} eliminado exitosamente"}
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error eliminando usuario: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error interno: {str(e)}"
        )


@router.get("/sessions", response_model=List[ScrapingSessionResponse])
async def list_all_sessions(
    current_admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
    status_filter: Optional[str] = Query(None, description="Filtrar por estado: pending, running, completed, failed"),
    user_id: Optional[int] = Query(None, description="Filtrar por ID de usuario")
) -> Any:
    """
    Listar todas las sesiones de scraping del sistema
    
    - **skip**: Registros a omitir (paginación)
    - **limit**: Máximo de registros a retornar
    - **status_filter**: Filtrar por estado de sesión
    - **user_id**: Filtrar por usuario específico
    """
    try:
        query = db.query(ScrapingSession)
        
        if status_filter:
            query = query.filter(ScrapingSession.status == status_filter)
        
        if user_id:
            query = query.filter(ScrapingSession.user_id == user_id)
        
        sessions = query.order_by(desc(ScrapingSession.created_at)).offset(skip).limit(limit).all()
        
        return [
            ScrapingSessionResponse(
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
                results=[]  # No incluir resultados para performance
            )
            for session in sessions
        ]
        
    except Exception as e:
        logger.error(f"Error listando sesiones: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error interno: {str(e)}"
        )


@router.get("/stats/system", response_model=Dict[str, Any])
async def get_system_stats(
    current_admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    Obtener estadísticas generales del sistema
    
    Incluye:
    - Estadísticas de usuarios
    - Estadísticas de scraping
    - Rendimiento del sistema
    - Actividad reciente
    """
    try:
        # Estadísticas de usuarios
        total_users = db.query(User).count()
        active_users = db.query(User).filter(User.is_active == True).count()
        admin_users = db.query(User).filter(User.is_admin == True).count()
        
        # Estadísticas de scraping
        total_sessions = db.query(ScrapingSession).count()
        completed_sessions = db.query(ScrapingSession).filter(
            ScrapingSession.status == "completed"
        ).count()
        failed_sessions = db.query(ScrapingSession).filter(
            ScrapingSession.status == "failed"
        ).count()
        running_sessions = db.query(ScrapingSession).filter(
            ScrapingSession.status == "running"
        ).count()
        
        total_results = db.query(ScrapingResult).count()
        successful_results = db.query(ScrapingResult).filter(
            ScrapingResult.success == True
        ).count()
        
        # Actividad reciente (últimas 24 horas)
        yesterday = datetime.utcnow() - timedelta(days=1)
        recent_sessions = db.query(ScrapingSession).filter(
            ScrapingSession.created_at >= yesterday
        ).count()
        
        recent_users = db.query(User).filter(
            User.last_login >= yesterday
        ).count()
        
        # Top usuarios por actividad
        top_users = db.query(
            User.username,
            func.count(ScrapingSession.id).label('session_count')
        ).join(ScrapingSession).group_by(User.id, User.username).order_by(
            desc('session_count')
        ).limit(5).all()
        
        # Configuraciones más utilizadas
        top_configs = db.query(
            ScrapingConfig.name,
            func.count(ScrapingSession.id).label('usage_count')
        ).join(ScrapingSession).group_by(
            ScrapingConfig.id, ScrapingConfig.name
        ).order_by(desc('usage_count')).limit(5).all()
        
        return {
            "users": {
                "total": total_users,
                "active": active_users,
                "admins": admin_users,
                "recent_logins": recent_users
            },
            "scraping": {
                "total_sessions": total_sessions,
                "completed_sessions": completed_sessions,
                "failed_sessions": failed_sessions,
                "running_sessions": running_sessions,
                "success_rate": round((completed_sessions / max(total_sessions, 1)) * 100, 2),
                "total_results": total_results,
                "successful_results": successful_results,
                "extraction_success_rate": round((successful_results / max(total_results, 1)) * 100, 2)
            },
            "activity": {
                "recent_sessions": recent_sessions,
                "top_users": [
                    {"username": username, "sessions": count}
                    for username, count in top_users
                ],
                "top_configs": [
                    {"name": name, "usage": count}
                    for name, count in top_configs
                ]
            },
            "system": {
                "timestamp": datetime.utcnow().isoformat(),
                "uptime_check": "OK"  # Placeholder para checks de salud
            }
        }
        
    except Exception as e:
        logger.error(f"Error obteniendo estadísticas del sistema: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error interno: {str(e)}"
        )


@router.get("/stats/performance", response_model=Dict[str, Any])
async def get_performance_stats(
    current_admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db),
    days: int = Query(7, description="Días hacia atrás para análisis")
) -> Any:
    """
    Obtener estadísticas de rendimiento del sistema
    
    - **days**: Número de días hacia atrás para el análisis
    """
    try:
        start_date = datetime.utcnow() - timedelta(days=days)
        
        # Tiempos promedio de carga
        avg_load_time = db.query(func.avg(ScrapingResult.load_time)).filter(
            ScrapingResult.created_at >= start_date,
            ScrapingResult.success == True
        ).scalar() or 0
        
        avg_extraction_time = db.query(func.avg(ScrapingResult.extraction_time)).filter(
            ScrapingResult.created_at >= start_date,
            ScrapingResult.success == True
        ).scalar() or 0
        
        # Distribución de errores
        error_distribution = db.query(
            ScrapingResult.errors,
            func.count(ScrapingResult.id).label('count')
        ).filter(
            ScrapingResult.created_at >= start_date,
            ScrapingResult.success == False,
            ScrapingResult.errors.isnot(None)
        ).group_by(ScrapingResult.errors).all()
        
        # Actividad por día
        daily_activity = db.query(
            func.date(ScrapingSession.created_at).label('date'),
            func.count(ScrapingSession.id).label('sessions'),
            func.sum(ScrapingSession.total_urls).label('total_urls'),
            func.sum(ScrapingSession.success_count).label('successful_extractions')
        ).filter(
            ScrapingSession.created_at >= start_date
        ).group_by(func.date(ScrapingSession.created_at)).all()
        
        return {
            "period": {
                "start_date": start_date.isoformat(),
                "end_date": datetime.utcnow().isoformat(),
                "days": days
            },
            "performance": {
                "avg_load_time_ms": round(avg_load_time, 2),
                "avg_extraction_time_ms": round(avg_extraction_time, 2),
                "total_processing_time_ms": round(avg_load_time + avg_extraction_time, 2)
            },
            "errors": {
                "distribution": [
                    {"error": error, "count": count}
                    for error, count in error_distribution
                ]
            },
            "daily_activity": [
                {
                    "date": str(date),
                    "sessions": sessions,
                    "total_urls": total_urls or 0,
                    "successful_extractions": successful_extractions or 0
                }
                for date, sessions, total_urls, successful_extractions in daily_activity
            ]
        }
        
    except Exception as e:
        logger.error(f"Error obteniendo estadísticas de rendimiento: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error interno: {str(e)}"
        )


@router.post("/maintenance/cleanup")
async def cleanup_old_data(
    current_admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db),
    days_old: int = Query(30, description="Eliminar datos más antiguos que X días")
) -> Any:
    """
    Limpiar datos antiguos del sistema
    
    - **days_old**: Eliminar sesiones y resultados más antiguos que X días
    """
    try:
        cutoff_date = datetime.utcnow() - timedelta(days=days_old)
        
        # Obtener sesiones antiguas
        old_sessions = db.query(ScrapingSession).filter(
            ScrapingSession.created_at < cutoff_date
        ).all()
        
        old_session_ids = [session.id for session in old_sessions]
        
        # Eliminar resultados asociados
        deleted_results = db.query(ScrapingResult).filter(
            ScrapingResult.session_id.in_(old_session_ids)
        ).delete(synchronize_session=False)
        
        # Eliminar sesiones
        deleted_sessions = db.query(ScrapingSession).filter(
            ScrapingSession.created_at < cutoff_date
        ).delete(synchronize_session=False)
        
        db.commit()
        
        logger.info(
            "Limpieza de datos completada",
            admin_id=current_admin.id,
            cutoff_date=cutoff_date.isoformat(),
            deleted_sessions=deleted_sessions,
            deleted_results=deleted_results
        )
        
        return {
            "message": "Limpieza completada exitosamente",
            "deleted_sessions": deleted_sessions,
            "deleted_results": deleted_results,
            "cutoff_date": cutoff_date.isoformat()
        }
        
    except Exception as e:
        db.rollback()
        logger.error(f"Error en limpieza de datos: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error interno: {str(e)}"
        )


@router.get("/health")
async def health_check(
    current_admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    Verificar salud del sistema
    """
    try:
        # Test de base de datos
        db.execute("SELECT 1")
        
        # Test de conteos básicos
        user_count = db.query(User).count()
        session_count = db.query(ScrapingSession).count()
        
        return {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "database": "connected",
            "users": user_count,
            "sessions": session_count,
            "version": "1.0.0"
        }
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {
            "status": "unhealthy",
            "timestamp": datetime.utcnow().isoformat(),
            "error": str(e)
        }