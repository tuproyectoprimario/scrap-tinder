"""
🔐 Modelos de Autenticación
Definiciones de modelos para usuarios y autenticación
"""

from sqlalchemy import Column, String, Boolean, DateTime, Integer
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
from typing import Dict, Any
import uuid

from .database import Base


class User(Base):
    """Modelo de usuario para autenticación"""
    
    __tablename__ = "users"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    username = Column(String, unique=True, index=True, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    
    # Estado del usuario
    is_active = Column(Boolean, default=True)
    is_admin = Column(Boolean, default=False)
    
    # Metadatos
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    last_login = Column(DateTime, nullable=True)
    
    # Límites y configuración
    max_concurrent_sessions = Column(Integer, default=5)
    api_rate_limit = Column(Integer, default=100)  # requests per hour
    
    # Relaciones
    scraping_sessions = relationship("ScrapingSession", back_populates="user", cascade="all, delete-orphan")
    scraping_configs = relationship("ScrapingConfig", back_populates="user", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<User(id={self.id}, username={self.username}, email={self.email})>"
    
    def to_dict(self, include_sensitive: bool = False) -> Dict[str, Any]:
        """
        Convierte el modelo a diccionario
        
        Args:
            include_sensitive: Si incluir información sensible como hashed_password
        """
        data = {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "is_active": self.is_active,
            "is_admin": self.is_admin,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "last_login": self.last_login.isoformat() if self.last_login else None,
            "max_concurrent_sessions": self.max_concurrent_sessions,
            "api_rate_limit": self.api_rate_limit
        }
        
        if include_sensitive:
            data["hashed_password"] = self.hashed_password
            
        return data
    
    def update_last_login(self):
        """Actualiza el timestamp del último login"""
        self.last_login = func.now()
    
    @property
    def active_sessions_count(self) -> int:
        """Cuenta las sesiones activas del usuario"""
        return len([s for s in self.scraping_sessions if s.status in ["pending", "running"]])
    
    def can_create_session(self) -> bool:
        """Verifica si el usuario puede crear una nueva sesión"""
        return self.active_sessions_count < self.max_concurrent_sessions