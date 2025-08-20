"""
🎭 Modelos de Scraping
Definiciones de modelos para resultados, sesiones y configuraciones de scraping
"""

from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, JSON, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
from typing import Dict, Any, Optional, List
import uuid

from .database import Base


class ScrapingSession(Base):
    """Modelo para sesiones de scraping"""
    
    __tablename__ = "scraping_sessions"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    status = Column(String, default="pending")  # pending, running, completed, failed
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    completed_at = Column(DateTime, nullable=True)
    
    # Configuración de scraping
    target_url = Column(String, nullable=False)
    config_json = Column(JSON, nullable=False)
    
    # Metadatos de ejecución
    total_pages = Column(Integer, default=0)
    pages_processed = Column(Integer, default=0)
    total_results = Column(Integer, default=0)
    error_message = Column(Text, nullable=True)
    
    # Información del navegador
    user_agent = Column(String, nullable=True)
    browser_type = Column(String, default="chromium")
    
    # Relaciones
    user = relationship("User", back_populates="scraping_sessions")
    results = relationship("ScrapingResult", back_populates="session", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<ScrapingSession(id={self.id}, status={self.status}, url={self.target_url})>"
    
    @property
    def progress_percentage(self) -> float:
        """Calcula el porcentaje de progreso"""
        if self.total_pages == 0:
            return 0.0
        return (self.pages_processed / self.total_pages) * 100
    
    def to_dict(self) -> Dict[str, Any]:
        """Convierte el modelo a diccionario"""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "target_url": self.target_url,
            "config_json": self.config_json,
            "total_pages": self.total_pages,
            "pages_processed": self.pages_processed,
            "total_results": self.total_results,
            "progress_percentage": self.progress_percentage,
            "error_message": self.error_message,
            "user_agent": self.user_agent,
            "browser_type": self.browser_type
        }


class ScrapingResult(Base):
    """Modelo para resultados de scraping"""
    
    __tablename__ = "scraping_results"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String, ForeignKey("scraping_sessions.id"), nullable=False)
    
    # Información de la página
    source_url = Column(String, nullable=False)
    page_title = Column(String, nullable=True)
    page_number = Column(Integer, default=1)
    
    # Datos extraídos
    extracted_data = Column(JSON, nullable=False)
    extraction_timestamp = Column(DateTime, default=func.now())
    
    # Metadatos de extracción
    selectors_used = Column(JSON, nullable=True)  # Qué selectores se usaron
    extraction_method = Column(String, nullable=True)  # css, xpath, mixed
    extraction_time_ms = Column(Integer, nullable=True)  # Tiempo de extracción en ms
    
    # Estado
    status = Column(String, default="success")  # success, partial, failed
    error_details = Column(Text, nullable=True)
    
    # Relaciones
    session = relationship("ScrapingSession", back_populates="results")
    
    def __repr__(self):
        return f"<ScrapingResult(id={self.id}, url={self.source_url}, status={self.status})>"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convierte el modelo a diccionario"""
        return {
            "id": self.id,
            "session_id": self.session_id,
            "source_url": self.source_url,
            "page_title": self.page_title,
            "page_number": self.page_number,
            "extracted_data": self.extracted_data,
            "extraction_timestamp": self.extraction_timestamp.isoformat() if self.extraction_timestamp else None,
            "selectors_used": self.selectors_used,
            "extraction_method": self.extraction_method,
            "extraction_time_ms": self.extraction_time_ms,
            "status": self.status,
            "error_details": self.error_details
        }


class ScrapingConfig(Base):
    """Modelo para configuraciones de scraping guardadas"""
    
    __tablename__ = "scraping_configs"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    
    # Información básica
    name = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    
    # Configuración JSON
    config_json = Column(JSON, nullable=False)
    
    # Metadatos
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    is_active = Column(Boolean, default=True)
    usage_count = Column(Integer, default=0)
    
    # Categorización
    tags = Column(JSON, nullable=True)  # Lista de tags para organizar
    category = Column(String, nullable=True)
    
    # Relaciones
    user = relationship("User", back_populates="scraping_configs")
    
    def __repr__(self):
        return f"<ScrapingConfig(id={self.id}, name={self.name}, user_id={self.user_id})>"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convierte el modelo a diccionario"""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "name": self.name,
            "description": self.description,
            "config_json": self.config_json,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "is_active": self.is_active,
            "usage_count": self.usage_count,
            "tags": self.tags,
            "category": self.category
        }
    
    def increment_usage(self):
        """Incrementa el contador de uso"""
        self.usage_count += 1