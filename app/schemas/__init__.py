"""
📋 Esquemas de Validación
Esquemas Pydantic para validación de datos de entrada y salida
"""

from .auth_schemas import UserCreate, UserLogin, UserResponse, Token
from .scraping_schemas import (
    ScrapingConfigCreate, ScrapingConfigResponse,
    ScrapingExecuteRequest, ScrapingSessionResponse,
    ScrapingResultResponse, SelectorConfig
)

__all__ = [
    "UserCreate",
    "UserLogin", 
    "UserResponse",
    "Token",
    "ScrapingConfigCreate",
    "ScrapingConfigResponse",
    "ScrapingExecuteRequest",
    "ScrapingSessionResponse",
    "ScrapingResultResponse",
    "SelectorConfig"
]