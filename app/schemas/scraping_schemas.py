"""
🎭 Esquemas de Scraping
Esquemas Pydantic para validación de datos de scraping
"""

from pydantic import BaseModel, Field, validator, HttpUrl
from typing import Dict, List, Optional, Any, Union, Literal
from datetime import datetime
from enum import Enum


class SelectorType(str, Enum):
    """Tipos de datos que se pueden extraer"""
    TEXT = "text"
    LINKS = "links"
    IMAGES = "images"
    ATTRIBUTE = "attribute"
    HTML = "html"


class ExtractionMethod(str, Enum):
    """Métodos de extracción"""
    CSS = "css"
    XPATH = "xpath"
    MIXED = "mixed"


class SelectorConfig(BaseModel):
    """Configuración de un selector"""
    css: Optional[str] = Field(None, description="Selector CSS")
    xpath: Optional[str] = Field(None, description="Selector XPath")
    type: SelectorType = Field(..., description="Tipo de dato a extraer")
    attribute: Optional[str] = Field(None, description="Atributo a extraer (para links/images)")
    multiple: bool = Field(default=True, description="Si extraer múltiples elementos")
    required: bool = Field(default=False, description="Si el selector es obligatorio")
    
    @validator('css', 'xpath')
    def at_least_one_selector(cls, v, values):
        """Validar que al menos un selector esté presente"""
        if not v and not values.get('css') and not values.get('xpath'):
            raise ValueError('Debe proporcionar al menos un selector CSS o XPath')
        return v
    
    @validator('attribute')
    def validate_attribute_for_type(cls, v, values):
        """Validar que el atributo sea requerido para ciertos tipos"""
        selector_type = values.get('type')
        if selector_type in [SelectorType.LINKS, SelectorType.IMAGES] and not v:
            if selector_type == SelectorType.LINKS:
                return 'href'  # Default para links
            elif selector_type == SelectorType.IMAGES:
                return 'src'   # Default para imágenes
        return v


class ScrapingOptions(BaseModel):
    """Opciones de configuración para scraping"""
    wait_for_selector: Optional[str] = Field(None, description="Selector a esperar antes de extraer")
    timeout: int = Field(default=30000, ge=5000, le=120000, description="Timeout en milisegundos")
    delay_between_pages: int = Field(default=1000, ge=0, le=10000, description="Delay entre páginas en ms")
    multi_page: bool = Field(default=False, description="Si procesar múltiples páginas")
    save_session: bool = Field(default=True, description="Si guardar cookies/sesión")
    rotate_user_agent: bool = Field(default=True, description="Si rotar user agents")
    headless: bool = Field(default=True, description="Si ejecutar en modo headless")
    take_screenshot: bool = Field(default=False, description="Si tomar capturas de pantalla")
    max_pages: int = Field(default=10, ge=1, le=100, description="Máximo número de páginas")


class ScrapingConfigCreate(BaseModel):
    """Esquema para crear configuración de scraping"""
    name: str = Field(..., min_length=1, max_length=100, description="Nombre de la configuración")
    description: Optional[str] = Field(None, max_length=500, description="Descripción")
    target_url: HttpUrl = Field(..., description="URL objetivo")
    pages: Optional[List[HttpUrl]] = Field(default=[], description="URLs adicionales")
    selectors: Dict[str, SelectorConfig] = Field(..., description="Configuración de selectores")
    options: ScrapingOptions = Field(default_factory=ScrapingOptions, description="Opciones de scraping")
    tags: Optional[List[str]] = Field(default=[], description="Tags para organizar")
    category: Optional[str] = Field(None, max_length=50, description="Categoría")
    
    @validator('selectors')
    def validate_selectors_not_empty(cls, v):
        """Validar que haya al menos un selector"""
        if not v:
            raise ValueError('Debe proporcionar al menos un selector')
        return v


class ScrapingConfigResponse(ScrapingConfigCreate):
    """Esquema de respuesta para configuración de scraping"""
    id: str
    user_id: str
    created_at: datetime
    updated_at: datetime
    is_active: bool
    usage_count: int
    
    class Config:
        from_attributes = True


class ScrapingExecuteRequest(BaseModel):
    """Esquema para ejecutar scraping"""
    config_id: Optional[str] = Field(None, description="ID de configuración guardada")
    config: Optional[ScrapingConfigCreate] = Field(None, description="Configuración inline")
    
    @validator('config')
    def validate_config_or_id(cls, v, values):
        """Validar que se proporcione config_id o config"""
        if not v and not values.get('config_id'):
            raise ValueError('Debe proporcionar config_id o config')
        if v and values.get('config_id'):
            raise ValueError('No puede proporcionar tanto config_id como config')
        return v


class ScrapingSessionResponse(BaseModel):
    """Esquema de respuesta para sesión de scraping"""
    id: str
    user_id: str
    status: str
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime] = None
    target_url: str
    total_pages: int
    pages_processed: int
    total_results: int
    progress_percentage: float
    error_message: Optional[str] = None
    user_agent: Optional[str] = None
    browser_type: str
    
    class Config:
        from_attributes = True


class ScrapingResultResponse(BaseModel):
    """Esquema de respuesta para resultado de scraping"""
    id: str
    session_id: str
    source_url: str
    page_title: Optional[str] = None
    page_number: int
    extracted_data: Dict[str, Any]
    extraction_timestamp: datetime
    selectors_used: Optional[Dict[str, Any]] = None
    extraction_method: Optional[str] = None
    extraction_time_ms: Optional[int] = None
    status: str
    error_details: Optional[str] = None
    
    class Config:
        from_attributes = True


class ScrapingResultsListResponse(BaseModel):
    """Esquema de respuesta para lista de resultados"""
    session: ScrapingSessionResponse
    results: List[ScrapingResultResponse]
    total_results: int
    page: int
    page_size: int
    total_pages: int


class ScrapingStatsResponse(BaseModel):
    """Esquema de respuesta para estadísticas de scraping"""
    total_sessions: int
    active_sessions: int
    completed_sessions: int
    failed_sessions: int
    total_results: int
    total_pages_scraped: int
    average_extraction_time_ms: Optional[float] = None
    most_used_selectors: Dict[str, int]
    success_rate: float


class ConfigValidationResponse(BaseModel):
    """Esquema de respuesta para validación de configuración"""
    is_valid: bool
    errors: List[str] = []
    warnings: List[str] = []
    estimated_time_minutes: Optional[float] = None
    estimated_pages: Optional[int] = None