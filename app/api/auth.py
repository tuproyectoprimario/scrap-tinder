"""
🔐 Endpoints de Autenticación
Registro, login y gestión de usuarios con JWT
"""

from datetime import timedelta
from typing import Any
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from ..core.auth import AuthManager, create_access_token, get_current_user
from ..models.database import get_db
from ..models.auth_models import User
from ..schemas.auth_schemas import (
    UserCreate, UserResponse, Token, UserUpdate, PasswordChange
)
from ..config import settings

router = APIRouter(prefix="/auth", tags=["Autenticación"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register_user(
    user_data: UserCreate,
    db: Session = Depends(get_db)
) -> Any:
    """
    Registrar nuevo usuario
    
    - **username**: Nombre de usuario único
    - **email**: Correo electrónico único
    - **password**: Contraseña (mínimo 8 caracteres, debe incluir mayúscula, minúscula y número)
    """
    try:
        user = AuthManager.create_user(
            db=db,
            username=user_data.username,
            email=user_data.email,
            password=user_data.password
        )
        
        return UserResponse(
            id=user.id,
            username=user.username,
            email=user.email,
            is_active=user.is_active,
            is_admin=user.is_admin,
            created_at=user.created_at,
            last_login=user.last_login,
            rate_limit_per_hour=user.rate_limit_per_hour,
            rate_limit_per_day=user.rate_limit_per_day
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error interno del servidor: {str(e)}"
        )


@router.post("/login", response_model=Token)
async def login_user(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
) -> Any:
    """
    Iniciar sesión y obtener token de acceso
    
    - **username**: Nombre de usuario o email
    - **password**: Contraseña
    
    Retorna un token JWT válido por el tiempo configurado
    """
    user = AuthManager.authenticate_user(
        db=db,
        username=form_data.username,
        password=form_data.password
    )
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales incorrectas",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Crear token de acceso
    access_token_expires = timedelta(minutes=settings.access_token_expire_minutes)
    access_token = create_access_token(
        data={"sub": user.username, "user_id": str(user.id)},
        expires_delta=access_token_expires
    )
    
    return Token(
        access_token=access_token,
        token_type="bearer",
        expires_in=settings.access_token_expire_minutes * 60
    )


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Obtener información del usuario actual
    
    Requiere token de autenticación válido
    """
    return UserResponse(
        id=current_user.id,
        username=current_user.username,
        email=current_user.email,
        is_active=current_user.is_active,
        is_admin=current_user.is_admin,
        created_at=current_user.created_at,
        last_login=current_user.last_login,
        rate_limit_per_hour=current_user.rate_limit_per_hour,
        rate_limit_per_day=current_user.rate_limit_per_day
    )


@router.put("/me", response_model=UserResponse)
async def update_current_user(
    user_update: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    Actualizar información del usuario actual
    
    - **email**: Nuevo email (opcional)
    - **rate_limit_per_hour**: Nuevo límite por hora (solo admin)
    - **rate_limit_per_day**: Nuevo límite por día (solo admin)
    """
    try:
        # Verificar si el email ya existe (si se está actualizando)
        if user_update.email and user_update.email != current_user.email:
            existing_user = db.query(User).filter(User.email == user_update.email).first()
            if existing_user:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="El email ya está en uso"
                )
            current_user.email = user_update.email
        
        # Solo admin puede cambiar rate limits
        if user_update.rate_limit_per_hour is not None:
            if not current_user.is_admin:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Solo administradores pueden cambiar límites de rate"
                )
            current_user.rate_limit_per_hour = user_update.rate_limit_per_hour
        
        if user_update.rate_limit_per_day is not None:
            if not current_user.is_admin:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Solo administradores pueden cambiar límites de rate"
                )
            current_user.rate_limit_per_day = user_update.rate_limit_per_day
        
        db.commit()
        db.refresh(current_user)
        
        return UserResponse(
            id=current_user.id,
            username=current_user.username,
            email=current_user.email,
            is_active=current_user.is_active,
            is_admin=current_user.is_admin,
            created_at=current_user.created_at,
            last_login=current_user.last_login,
            rate_limit_per_hour=current_user.rate_limit_per_hour,
            rate_limit_per_day=current_user.rate_limit_per_day
        )
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error actualizando usuario: {str(e)}"
        )


@router.post("/change-password")
async def change_password(
    password_data: PasswordChange,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    Cambiar contraseña del usuario actual
    
    - **current_password**: Contraseña actual
    - **new_password**: Nueva contraseña (mínimo 8 caracteres, debe incluir mayúscula, minúscula y número)
    """
    # Verificar contraseña actual
    if not AuthManager.verify_password(password_data.current_password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Contraseña actual incorrecta"
        )
    
    try:
        # Actualizar contraseña
        current_user.hashed_password = AuthManager.get_password_hash(password_data.new_password)
        db.commit()
        
        return {"message": "Contraseña actualizada exitosamente"}
        
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error cambiando contraseña: {str(e)}"
        )


@router.post("/refresh", response_model=Token)
async def refresh_token(
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Renovar token de acceso
    
    Requiere token válido y retorna un nuevo token con tiempo extendido
    """
    # Crear nuevo token
    access_token_expires = timedelta(minutes=settings.access_token_expire_minutes)
    access_token = create_access_token(
        data={"sub": current_user.username, "user_id": str(current_user.id)},
        expires_delta=access_token_expires
    )
    
    return Token(
        access_token=access_token,
        token_type="bearer",
        expires_in=settings.access_token_expire_minutes * 60
    )


@router.post("/logout")
async def logout_user(
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Cerrar sesión
    
    Nota: Con JWT stateless, el logout es principalmente del lado del cliente.
    Este endpoint confirma que el token es válido al momento del logout.
    """
    return {
        "message": f"Usuario {current_user.username} desconectado exitosamente",
        "timestamp": current_user.last_login
    }


@router.get("/validate-token")
async def validate_token(
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Validar si el token actual es válido
    
    Útil para verificar la validez del token sin obtener información completa del usuario
    """
    return {
        "valid": True,
        "user_id": current_user.id,
        "username": current_user.username,
        "is_admin": current_user.is_admin,
        "is_active": current_user.is_active
    }