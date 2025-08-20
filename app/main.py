"""
🎭 Aplicación Principal - Sistema de Scraping Paramétrico
FastAPI + Playwright + React Support
"""

import asyncio
import sys
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
import structlog
import uvicorn

from .config import settings
from .core.mongodb import init_mongodb, close_mongodb
from .api.v1.tasks import router as tasks_router
from .api.v1.dashboard import router as dashboard_router

# Configurar logging estructurado
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Gestión del ciclo de vida de la aplicación
    """
    # Startup
    logger.info("🚀 Iniciando sistema de scraping basado en tareas")
    
    try:
        # Inicializar MongoDB
        logger.info("🗄️ Conectando a MongoDB...")
        await init_mongodb()
        
        # Verificar dependencias de Playwright
        logger.info("🎭 Verificando instalación de Playwright")
        try:
            from playwright.async_api import async_playwright
            async with async_playwright() as p:
                # Test básico de Playwright
                browser = await p.chromium.launch(headless=True)
                await browser.close()
            logger.info("✅ Playwright configurado correctamente")
        except Exception as e:
            logger.error(f"❌ Error con Playwright: {e}")
            logger.warning("⚠️  Ejecuta: playwright install chromium")
        
        logger.info("✅ Sistema iniciado correctamente")
        
    except Exception as e:
        logger.error(f"❌ Error durante el inicio: {e}")
        raise
    
    yield
    
    # Shutdown
    logger.info("🛑 Cerrando sistema de scraping")
    try:
        await close_mongodb()
        logger.info("✅ MongoDB desconectado correctamente")
    except Exception as e:
        logger.error(f"❌ Error cerrando MongoDB: {e}")


# Crear aplicación FastAPI
app = FastAPI(
    title="🎭 Sistema de Scraping Basado en Tareas",
    description="""
    ## 🚀 API REST para Web Scraping Inteligente
    
    Sistema avanzado de scraping web basado en tareas secuenciales:
    
    ### ✨ Características Principales
    - **🎭 Playwright Integration**: Soporte completo para páginas React y SPA
    - **⚙️ Tareas Secuenciales**: Configuración JSON con acciones programables
    - **🔄 Operaciones Complejas**: Navigate, click, type, wait, extract, conditional
    - **🎲 User-Agent Rotation**: Rotación automática para evitar detección
    - **📊 MongoDB Storage**: Base de datos NoSQL para resultados y tareas
    - **📈 Dashboard Interactivo**: Visualización de datos con gráficos y tablas
    - **🔍 Filtros Avanzados**: Búsqueda por fecha, URL, tipo de datos
    
    ### 🛠️ Tecnologías
    - **FastAPI**: Framework web moderno y rápido
    - **Playwright**: Automatización de navegadores
    - **MongoDB**: Base de datos NoSQL escalable
    - **Motor**: Driver asíncrono para MongoDB
    - **Pydantic**: Validación de datos
    
    ### 📚 Documentación
    - **Swagger UI**: `/docs` (esta página)
    - **ReDoc**: `/redoc`
    - **Dashboard**: `/dashboard/`
    
    ### 🚀 Inicio Rápido
    1. **Crear tarea**: `POST /tasks/create`
    2. **Ver estado**: `GET /tasks/{task_id}/status`
    3. **Obtener resultados**: `GET /tasks/{task_id}/results`
    4. **Dashboard**: `GET /dashboard/`
    """,
    version="1.0.0",
    contact={
        "name": "Sistema de Scraping",
        "url": "https://github.com/tu-repo/scraping-system",
        "email": "admin@scraping-system.com",
    },
    license_info={
        "name": "MIT",
        "url": "https://opensource.org/licenses/MIT",
    },
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

# Configurar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Middleware de hosts confiables
if settings.ENVIRONMENT == "production":
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=settings.ALLOWED_HOSTS
    )


# Middleware de logging
@app.middleware("http")
async def logging_middleware(request: Request, call_next):
    """
    Middleware para logging de requests
    """
    start_time = asyncio.get_event_loop().time()
    
    # Log del request
    logger.info(
        "Request iniciado",
        method=request.method,
        url=str(request.url),
        client_ip=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent", "")
    )
    
    try:
        response = await call_next(request)
        
        # Calcular tiempo de procesamiento
        process_time = asyncio.get_event_loop().time() - start_time
        
        # Log del response
        logger.info(
            "Request completado",
            method=request.method,
            url=str(request.url),
            status_code=response.status_code,
            process_time=round(process_time * 1000, 2)  # en ms
        )
        
        # Agregar header de tiempo de procesamiento
        response.headers["X-Process-Time"] = str(process_time)
        
        return response
        
    except Exception as e:
        # Log de errores
        process_time = asyncio.get_event_loop().time() - start_time
        
        logger.error(
            "Request falló",
            method=request.method,
            url=str(request.url),
            error=str(e),
            process_time=round(process_time * 1000, 2)
        )
        
        raise


# Manejador global de excepciones
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """
    Manejador personalizado para excepciones HTTP
    """
    logger.warning(
        "HTTP Exception",
        status_code=exc.status_code,
        detail=exc.detail,
        url=str(request.url),
        method=request.method
    )
    
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": True,
            "status_code": exc.status_code,
            "message": exc.detail,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "path": str(request.url.path)
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """
    Manejador para excepciones generales no controladas
    """
    logger.error(
        "Excepción no controlada",
        error=str(exc),
        error_type=type(exc).__name__,
        url=str(request.url),
        method=request.method,
        exc_info=True
    )
    
    return JSONResponse(
        status_code=500,
        content={
            "error": True,
            "status_code": 500,
            "message": "Error interno del servidor",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "path": str(request.url.path)
        }
    )


# Rutas principales
@app.get("/", tags=["Root"])
async def root():
    """
    🏠 Endpoint raíz - Información del sistema
    """
    return {
        "message": "🎭 Sistema de Scraping Basado en Tareas",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
        "redoc": "/redoc",
        "dashboard": "/dashboard/",
        "features": [
            "🎭 Playwright Integration",
            "⚙️ Task-based Configuration",
            "🔄 Sequential Operations",
            "🎲 User-Agent Rotation",
            "📊 MongoDB Storage",
            "📈 Interactive Dashboard",
            "🔍 Advanced Filtering"
        ],
        "endpoints": {
            "tasks": "/tasks",
            "dashboard": "/dashboard"
        }
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """
    ❤️ Health check del sistema
    """
    try:
        # Verificar conexión a MongoDB
        from .core.mongodb import client
        if client:
            await client.admin.command("ping")
            database_status = "connected"
        else:
            database_status = "disconnected"
        
        return {
            "status": "healthy",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "database": database_status,
            "version": "1.0.0",
            "environment": getattr(settings, "ENVIRONMENT", "development")
        }
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "error": str(e)
            }
        )


# Configurar archivos estáticos
app.mount("/static", StaticFiles(directory="app/static"), name="static")

# Incluir routers
app.include_router(tasks_router, tags=["Tareas de Scraping"])
app.include_router(dashboard_router, tags=["Dashboard y Visualización"])


# Función para ejecutar el servidor
def run_server():
    """
    🚀 Ejecutar servidor de desarrollo
    """
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level="info" if settings.DEBUG else "warning",
        access_log=settings.DEBUG
    )


if __name__ == "__main__":
    run_server()