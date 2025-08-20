#!/usr/bin/env python3
"""
🚀 Script de Ejecución - Sistema de Scraping Paramétrico
Ejecuta el servidor FastAPI con configuración automática
"""

import os
import sys
import asyncio
from pathlib import Path

# Agregar el directorio raíz al path
root_dir = Path(__file__).parent
sys.path.insert(0, str(root_dir))

def setup_environment():
    """
    🔧 Configurar entorno de desarrollo
    """
    print("🔧 Configurando entorno...")
    
    # Verificar archivo .env
    env_file = root_dir / ".env"
    env_example = root_dir / ".env.example"
    
    if not env_file.exists() and env_example.exists():
        print("📋 Creando archivo .env desde .env.example")
        env_file.write_text(env_example.read_text(encoding='utf-8'), encoding='utf-8')
        print("⚠️  IMPORTANTE: Revisa y ajusta las variables en .env")
    
    # Cargar variables de entorno
    try:
        from dotenv import load_dotenv
        load_dotenv(env_file)
        print("✅ Variables de entorno cargadas")
    except ImportError:
        print("⚠️  python-dotenv no instalado, usando variables del sistema")
    
    # Verificar dependencias críticas
    try:
        import playwright
        print("✅ Playwright disponible")
    except ImportError:
        print("❌ Playwright no instalado")
        print("📦 Ejecuta: pip install playwright && playwright install chromium")
        return False
    
    try:
        import fastapi
        print("✅ FastAPI disponible")
    except ImportError:
        print("❌ FastAPI no instalado")
        print("📦 Ejecuta: pip install -r requirements.txt")
        return False
    
    return True


def check_playwright_browsers():
    """
    🎭 Verificar navegadores de Playwright
    """
    print("🎭 Verificando navegadores de Playwright...")
    
    try:
        from playwright.async_api import async_playwright
        
        async def check_browsers():
            async with async_playwright() as p:
                try:
                    browser = await p.chromium.launch(headless=True)
                    await browser.close()
                    print("✅ Chromium disponible")
                    return True
                except Exception as e:
                    print(f"❌ Error con Chromium: {e}")
                    print("🔧 Ejecuta: playwright install chromium")
                    return False
        
        return asyncio.run(check_browsers())
        
    except Exception as e:
        print(f"❌ Error verificando Playwright: {e}")
        return False


def create_directories():
    """
    📁 Crear directorios necesarios
    """
    print("📁 Creando directorios...")
    
    directories = [
        "storage",
        "logs",
        "temp"
    ]
    
    for directory in directories:
        dir_path = root_dir / directory
        dir_path.mkdir(exist_ok=True)
        print(f"📂 {directory}/")
    
    print("✅ Directorios creados")


def run_development_server():
    """
    🚀 Ejecutar servidor de desarrollo
    """
    print("🚀 Iniciando servidor de desarrollo...")
    print("📚 Documentación disponible en: http://localhost:8000/docs")
    print("🔄 ReDoc disponible en: http://localhost:8000/redoc")
    print("❤️  Health check en: http://localhost:8000/health")
    print("👑 Credenciales admin: admin / admin123")
    print("-" * 50)
    
    try:
        from app.main import run_server
        run_server()
    except KeyboardInterrupt:
        print("\n🛑 Servidor detenido por el usuario")
    except Exception as e:
        print(f"❌ Error ejecutando servidor: {e}")
        sys.exit(1)


def run_production_server():
    """
    🏭 Ejecutar servidor de producción
    """
    print("🏭 Iniciando servidor de producción...")
    
    try:
        import uvicorn
        uvicorn.run(
            "app.main:app",
            host="0.0.0.0",
            port=int(os.getenv("PORT", 8000)),
            workers=int(os.getenv("WORKERS", 1)),
            log_level="warning",
            access_log=False
        )
    except Exception as e:
        print(f"❌ Error ejecutando servidor de producción: {e}")
        sys.exit(1)


def main():
    """
    🎯 Función principal
    """
    print("🎭 Sistema de Scraping Paramétrico")
    print("=" * 50)
    
    # Configurar entorno
    if not setup_environment():
        sys.exit(1)
    
    # Crear directorios
    create_directories()
    
    # Verificar Playwright (opcional en desarrollo)
    if not check_playwright_browsers():
        print("⚠️  Playwright no configurado correctamente")
        print("🔄 El servidor iniciará, pero el scraping puede fallar")
        print("🔧 Ejecuta: playwright install chromium")
    
    # Determinar modo de ejecución
    environment = os.getenv("ENVIRONMENT", "development")
    
    if environment == "production":
        run_production_server()
    else:
        run_development_server()


if __name__ == "__main__":
    main()