"""
🔧 Configuración del Sistema
Manejo centralizado de configuraciones y variables de entorno
"""

import os
from typing import List, Optional
from pydantic import Field
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()


class Settings(BaseSettings):
    """Configuración principal de la aplicación"""
    
    model_config = {"extra": "allow", "env_file": ".env", "case_sensitive": False}
    
    # API Configuration
    app_name: str = Field(default="Scraping API", env="APP_NAME")
    app_version: str = Field(default="1.0.0", env="APP_VERSION")
    debug: bool = Field(default=False, env="DEBUG")
    host: str = Field(default="0.0.0.0", env="HOST")
    port: int = Field(default=8000, env="PORT")
    
    # MongoDB Configuration
    mongodb_url: str = Field(default="mongodb://localhost:27017", env="MONGODB_URL")
    mongodb_database: str = Field(default="scraping_tasks", env="MONGODB_DATABASE")
    mongodb_timeout: int = Field(default=10000, env="MONGODB_TIMEOUT")
    
    # CORS and Environment
    cors_origins: List[str] = Field(default=["*"], env="CORS_ORIGINS")
    environment: str = Field(default="development", env="ENVIRONMENT")
    allowed_hosts: List[str] = Field(default=["*"], env="ALLOWED_HOSTS")
    
    # Compatibility aliases
    @property
    def CORS_ORIGINS(self) -> List[str]:
        return self.cors_origins
    
    @property
    def ENVIRONMENT(self) -> str:
        return self.environment
    
    @property
    def ALLOWED_HOSTS(self) -> List[str]:
        return self.allowed_hosts
    
    @property
    def HOST(self) -> str:
        return self.host
    
    @property
    def PORT(self) -> int:
        return self.port
    
    @property
    def DEBUG(self) -> bool:
        return self.debug
    
    # Task System Configuration
    max_concurrent_tasks: int = Field(default=5, env="MAX_CONCURRENT_TASKS")
    task_timeout: int = Field(default=300000, env="TASK_TIMEOUT")  # 5 minutes
    task_retry_attempts: int = Field(default=3, env="TASK_RETRY_ATTEMPTS")
    
    # Playwright Configuration
    browser_type: str = Field(default="chromium", env="BROWSER_TYPE")
    headless: bool = Field(default=True, env="HEADLESS")
    timeout: int = Field(default=30000, env="TIMEOUT")
    
    # User Agents
    default_user_agents: List[str] = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:121.0) Gecko/20100101 Firefox/121.0"
    ]
    
    # Rate Limiting
    rate_limit_requests: int = Field(default=100, env="RATE_LIMIT_REQUESTS")
    rate_limit_window: int = Field(default=3600, env="RATE_LIMIT_WINDOW")  # 1 hour
    
    # Logging
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    log_format: str = Field(default="json", env="LOG_FORMAT")
    
    # Dashboard Configuration
    dashboard_title: str = Field(default="Sistema de Scraping - Dashboard", env="DASHBOARD_TITLE")
    dashboard_refresh_interval: int = Field(default=30, env="DASHBOARD_REFRESH_INTERVAL")  # seconds
    max_dashboard_items: int = Field(default=1000, env="MAX_DASHBOARD_ITEMS")


# Instancia global de configuración
settings = Settings()


class ScrapingDefaults:
    """Configuraciones por defecto para scraping"""
    
    WAIT_FOR_LOAD_TIMEOUT = 10000
    NAVIGATION_TIMEOUT = 30000
    ELEMENT_TIMEOUT = 5000
    
    # Selectores comunes para detectar carga de React
    REACT_LOAD_INDICATORS = [
        "[data-reactroot]",
        "#root",
        ".App",
        "[data-react-helmet]"
    ]
    
    # Selectores para detectar contenido cargado
    CONTENT_LOAD_INDICATORS = [
        ".content-loaded",
        ".page-loaded",
        "[data-loaded='true']",
        ".main-content"
    ]


class MongoDBConfig:
    """Configuración específica de MongoDB"""
    
    @staticmethod
    def get_mongodb_url() -> str:
        """Obtiene la URL de conexión a MongoDB"""
        return settings.mongodb_url
    
    @staticmethod
    def get_database_name() -> str:
        """Obtiene el nombre de la base de datos"""
        return settings.mongodb_database
    
    @staticmethod
    def get_connection_timeout() -> int:
        """Obtiene el timeout de conexión"""
        return settings.mongodb_timeout
    
    @staticmethod
    def get_connection_config() -> dict:
        """Configuración completa de conexión a MongoDB"""
        return {
            "host": settings.mongodb_url,
            "serverSelectionTimeoutMS": settings.mongodb_timeout,
            "connectTimeoutMS": settings.mongodb_timeout,
            "socketTimeoutMS": settings.mongodb_timeout
        }


class TaskConfig:
    """Configuración específica del sistema de tareas"""
    
    @staticmethod
    def get_max_concurrent_tasks() -> int:
        """Obtiene el máximo número de tareas concurrentes"""
        return settings.max_concurrent_tasks
    
    @staticmethod
    def get_task_timeout() -> int:
        """Obtiene el timeout para tareas"""
        return settings.task_timeout
    
    @staticmethod
    def get_retry_attempts() -> int:
        """Obtiene el número de intentos de reintento"""
        return settings.task_retry_attempts