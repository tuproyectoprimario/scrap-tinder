"""
🔐 Esquemas de Autenticación
Esquemas Pydantic para validación de datos de autenticación
"""

from pydantic import BaseModel, EmailStr, Field, validator
from typing import Optional
from datetime import datetime


class UserBase(BaseModel):
    """Esquema base para usuario"""
    username: str = Field(..., min_length=3, max_length=50, description="Nombre de usuario")
    email: EmailStr = Field(..., description="Correo electrónico")


class UserCreate(UserBase):
    """Esquema para crear usuario"""
    password: str = Field(..., min_length=8, max_length=100, description="Contraseña")
    
    @validator('password')
    def validate_password(cls, v):
        """Validar que la contraseña tenga al menos una mayúscula, minúscula y número"""
        if not any(c.isupper() for c in v):
            raise ValueError('La contraseña debe tener al menos una mayúscula')
        if not any(c.islower() for c in v):
            raise ValueError('La contraseña debe tener al menos una minúscula')
        if not any(c.isdigit() for c in v):
            raise ValueError('La contraseña debe tener al menos un número')
        return v


class UserLogin(BaseModel):
    """Esquema para login de usuario"""
    username: str = Field(..., description="Nombre de usuario o email")
    password: str = Field(..., description="Contraseña")


class UserResponse(UserBase):
    """Esquema de respuesta para usuario"""
    id: str
    is_active: bool
    is_admin: bool
    created_at: datetime
    last_login: Optional[datetime] = None
    max_concurrent_sessions: int
    api_rate_limit: int
    
    class Config:
        from_attributes = True


class UserUpdate(BaseModel):
    """Esquema para actualizar usuario"""
    email: Optional[EmailStr] = None
    is_active: Optional[bool] = None
    max_concurrent_sessions: Optional[int] = Field(None, ge=1, le=20)
    api_rate_limit: Optional[int] = Field(None, ge=10, le=1000)


class Token(BaseModel):
    """Esquema para token de acceso"""
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse


class TokenData(BaseModel):
    """Esquema para datos del token"""
    username: Optional[str] = None
    user_id: Optional[str] = None


class PasswordChange(BaseModel):
    """Esquema para cambio de contraseña"""
    current_password: str = Field(..., description="Contraseña actual")
    new_password: str = Field(..., min_length=8, max_length=100, description="Nueva contraseña")
    
    @validator('new_password')
    def validate_new_password(cls, v):
        """Validar que la nueva contraseña tenga al menos una mayúscula, minúscula y número"""
        if not any(c.isupper() for c in v):
            raise ValueError('La contraseña debe tener al menos una mayúscula')
        if not any(c.islower() for c in v):
            raise ValueError('La contraseña debe tener al menos una minúscula')
        if not any(c.isdigit() for c in v):
            raise ValueError('La contraseña debe tener al menos un número')
        return v