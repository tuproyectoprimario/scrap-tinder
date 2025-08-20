# 🎭 Sistema de Scraping Paramétrico

Sistema completo de web scraping con soporte para páginas React, configuración JSON y API REST.

## ✨ Características Principales

- **🎭 Playwright Integration**: Soporte completo para páginas React y SPA
- **⚙️ Configuración JSON**: Selectores CSS y XPath parametrizables
- **🔄 Multi-página**: Scraping de múltiples URLs en una sola ejecución
- **🔐 Autenticación JWT**: Sistema seguro de usuarios y permisos
- **🍪 Gestión de Sesiones**: Manejo automático de cookies y sesiones
- **🎲 User-Agent Rotation**: Rotación automática para evitar detección
- **📊 Almacenamiento**: Base de datos para resultados y configuraciones
- **👑 Panel de Admin**: Gestión completa del sistema

## 🛠️ Tecnologías

- **FastAPI**: Framework web moderno y rápido
- **Playwright**: Automatización de navegadores
- **SQLAlchemy**: ORM para base de datos
- **JWT**: Autenticación segura
- **Pydantic**: Validación de datos
- **Structlog**: Logging estructurado

## 🚀 Instalación Rápida

### 1. Clonar el repositorio
```bash
git clone <tu-repositorio>
cd scrap-tinder
```

### 2. Crear entorno virtual
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

### 3. Instalar dependencias
```bash
pip install -r requirements.txt
```

### 4. Instalar navegadores de Playwright
```bash
playwright install chromium
```

### 5. Configurar entorno
```bash
# Copia el archivo de ejemplo
cp .env.example .env

# Edita las variables según tu entorno
# IMPORTANTE: Cambia SECRET_KEY por una clave segura
```

### 6. Ejecutar el servidor
```bash
python run.py
```

¡Listo! El servidor estará disponible en `http://localhost:8000`

## 📚 Documentación

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **Arquitectura**: Ver `documentation.md`

## 🔑 Credenciales por Defecto

- **Usuario**: `admin`
- **Contraseña**: `admin123`

⚠️ **IMPORTANTE**: Cambia estas credenciales en producción.

## 🎯 Uso Básico

### 1. Autenticación

```bash
# Registrar nuevo usuario
curl -X POST "http://localhost:8000/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "mi_usuario",
    "email": "usuario@email.com",
    "password": "mi_password",
    "full_name": "Mi Nombre"
  }'

# Iniciar sesión
curl -X POST "http://localhost:8000/auth/login" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "mi_usuario",
    "password": "mi_password"
  }'
```

### 2. Crear Configuración de Scraping

```bash
curl -X POST "http://localhost:8000/scraping/config" \
  -H "Authorization: Bearer TU_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Scraping de productos",
    "description": "Extrae título, precio e imagen",
    "selectors": {
      "title": {
        "css_selector": "h1.product-title",
        "extraction_method": "text",
        "required": true
      },
      "price": {
        "css_selector": ".price",
        "extraction_method": "text",
        "required": true
      },
      "images": {
        "css_selector": "img.product-image",
        "extraction_method": "src",
        "multiple": true
      }
    }
  }'
```

### 3. Ejecutar Scraping

```bash
curl -X POST "http://localhost:8000/scraping/execute" \
  -H "Authorization: Bearer TU_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "config_id": 1,
    "urls": [
      "https://example.com/producto1",
      "https://example.com/producto2"
    ],
    "async_execution": false,
    "store_results": true
  }'
```

## ⚙️ Configuración Avanzada

### Selectores CSS vs XPath

El sistema prioriza CSS sobre XPath:

```json
{
  "title": {
    "css_selector": "h1.title",           // Prioridad #1
    "xpath_selector": "//h1[@class='title']", // Fallback
    "extraction_method": "text"
  }
}
```

### Métodos de Extracción

- `text`: Texto del elemento
- `html`: HTML interno
- `attribute`: Valor de atributo específico
- `src`: Atributo src (imágenes)
- `href`: Atributo href (enlaces)

### Opciones de Scraping

```json
{
  "options": {
    "page_timeout": 30000,
    "wait_for_selector": ".content-loaded",
    "delay_between_requests": 2.0,
    "user_agent_rotation": true,
    "handle_cookies": true,
    "wait_for_react": true
  }
}
```

## 🔧 Configuración de Entorno

### Variables Principales

```env
# Seguridad
SECRET_KEY=tu_clave_secreta_super_segura
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Base de datos
DATABASE_URL=sqlite:///./scraping_system.db

# Playwright
PLAYWRIGHT_HEADLESS=true
PLAYWRIGHT_TIMEOUT=30000

# Rate limiting
DEFAULT_RATE_LIMIT_REQUESTS=100
DEFAULT_RATE_LIMIT_WINDOW=3600
```

### Base de Datos

#### SQLite (Desarrollo)
```env
DATABASE_URL=sqlite:///./scraping_system.db
```

#### PostgreSQL (Producción)
```env
DATABASE_URL=postgresql://usuario:password@localhost/scraping_db
```

## 🏭 Despliegue en Producción

### 1. Configurar variables de entorno
```env
ENVIRONMENT=production
DEBUG=false
SECRET_KEY=clave_super_segura_generada_con_openssl
DATABASE_URL=postgresql://...
```

### 2. Usar servidor ASGI
```bash
# Con Gunicorn
pip install gunicorn
gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker

# Con Uvicorn
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

### 3. Proxy reverso (Nginx)
```nginx
server {
    listen 80;
    server_name tu-dominio.com;
    
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

## 🐳 Docker

### Dockerfile
```dockerfile
FROM python:3.13-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
RUN playwright install chromium

COPY . .
EXPOSE 8000

CMD ["python", "run.py"]
```

### Docker Compose
```yaml
version: '3.8'
services:
  app:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://user:pass@db:5432/scraping
    depends_on:
      - db
  
  db:
    image: postgres:15
    environment:
      POSTGRES_DB: scraping
      POSTGRES_USER: user
      POSTGRES_PASSWORD: pass
```

## 🧪 Testing

```bash
# Ejecutar tests
pytest

# Con cobertura
pytest --cov=app

# Tests específicos
pytest tests/test_scraping.py
```

## 📊 Monitoreo

### Health Check
```bash
curl http://localhost:8000/health
```

### Métricas de Admin
```bash
curl -H "Authorization: Bearer ADMIN_TOKEN" \
  http://localhost:8000/admin/stats/system
```

## 🔍 Troubleshooting

### Playwright no funciona
```bash
# Reinstalar navegadores
playwright install chromium

# Verificar instalación
python -c "from playwright.sync_api import sync_playwright; print('OK')"
```

### Error de base de datos
```bash
# Recrear tablas
python -c "from app.models.database import create_tables; create_tables()"
```

### Problemas de permisos
```bash
# Verificar usuario admin
python -c "from app.core.auth import create_default_admin_user; import asyncio; asyncio.run(create_default_admin_user())"
```

## 🤝 Contribuir

1. Fork el proyecto
2. Crea una rama para tu feature (`git checkout -b feature/nueva-funcionalidad`)
3. Commit tus cambios (`git commit -am 'Agregar nueva funcionalidad'`)
4. Push a la rama (`git push origin feature/nueva-funcionalidad`)
5. Abre un Pull Request

## 📄 Licencia

Este proyecto está bajo la Licencia MIT. Ver `LICENSE` para más detalles.

## 🆘 Soporte

- **Issues**: [GitHub Issues](https://github.com/tu-repo/issues)
- **Documentación**: `/docs` en el servidor
- **Email**: admin@scraping-system.com

## 🎯 Roadmap

- [ ] Soporte para proxies
- [ ] Capturas de pantalla
- [ ] Exportación a CSV/Excel
- [ ] Webhooks para notificaciones
- [ ] Dashboard web
- [ ] Integración con APIs externas
- [ ] Scraping programado (cron jobs)
- [ ] Análisis de rendimiento avanzado

---

**¡Feliz Scraping! 🎭✨**

## Uso

Ejecuta el programa principal:

```bash
python main.py
```

## Estructura del Proyecto

```
scrap-tinder/
├── main.py                    # Archivo principal del programa
├── playwright_basic.py        # Ejemplos básicos de Playwright
├── playwright_advanced.py     # Ejemplos avanzados de Playwright
├── requirements.txt           # Dependencias del proyecto
├── README.md                 # Este archivo
├── .gitignore                # Archivos a ignorar en Git
└── screenshots/              # Capturas de pantalla generadas
```

## Características de Python 3.13

Este proyecto aprovecha las siguientes características de Python 3.13:

- **Type hints mejorados**: Uso de sintaxis moderna para anotaciones de tipo
- **Mejor rendimiento**: Optimizaciones en el intérprete
- **Nuevas características del lenguaje**: Sintaxis y funcionalidades actualizadas
- **Compatibilidad con Playwright**: Soporte completo para automatización web moderna

## 🎭 Playwright - Automatización Web

### ¿Qué es Playwright?

Playwright es un framework moderno de automatización web que permite:

- **Multi-navegador**: Chromium, Firefox, Safari (WebKit)
- **Multi-plataforma**: Windows, Linux, macOS
- **Multi-lenguaje**: Python, JavaScript, Java, .NET
- **Velocidad**: Ejecución rápida y confiable
- **Características modernas**: Auto-espera, interceptación de red, emulación móvil

### Instalación de Playwright

1. **Instalar dependencias**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Instalar navegadores**:
   ```bash
   python -m playwright install
   ```

### Ejemplos Incluidos

#### 📚 Ejemplos Básicos (`playwright_basic.py`)

```bash
python playwright_basic.py
```

**Características demostradas**:
- ✅ Navegación básica web
- ✅ Búsquedas automatizadas
- ✅ Manejo de múltiples páginas
- ✅ Esperas inteligentes
- ✅ Capturas de pantalla básicas

#### 🚀 Ejemplos Avanzados (`playwright_advanced.py`)

```bash
python playwright_advanced.py
```

**Características avanzadas**:
- 📝 **Llenado automático de formularios**
- 📸 **Capturas de pantalla avanzadas**
- 🕵️ **Interceptación y monitoreo de red**
- 📱 **Emulación de dispositivos móviles**
- 📄 **Generación automática de PDFs**
- ⚡ **Monitoreo de rendimiento web**

### Casos de Uso Comunes

#### 1. Testing Automatizado
```python
# Ejemplo de test con pytest-playwright
import pytest
from playwright.sync_api import Page

def test_busqueda_google(page: Page):
    page.goto("https://google.com")
    page.fill("input[name='q']", "Playwright Python")
    page.press("input[name='q']", "Enter")
    assert "Playwright" in page.title()
```

#### 2. Web Scraping
```python
# Extracción de datos
async def extraer_datos(page):
    await page.goto("https://ejemplo.com")
    datos = await page.query_selector_all(".producto")
    return [await item.text_content() for item in datos]
```

#### 3. Automatización de Tareas
```python
# Automatización de formularios
async def llenar_formulario(page):
    await page.fill("#nombre", "Juan Pérez")
    await page.select_option("#pais", "España")
    await page.click("#enviar")
```

### Configuración Avanzada

#### Configuración de Navegador
```python
# Configuración personalizada
browser = await p.chromium.launch(
    headless=False,          # Mostrar navegador
    slow_mo=1000,           # Ralentizar acciones
    args=["--start-maximized"]  # Maximizar ventana
)
```

#### Configuración de Página
```python
# Configurar página
page = await browser.new_page(
    viewport={"width": 1920, "height": 1080},
    user_agent="Mi User Agent Personalizado"
)
```

### Archivos Generados

Al ejecutar los ejemplos, se generarán automáticamente:

- 📁 `screenshots/` - Capturas de pantalla
- 📄 `reporte_playwright.pdf` - Reporte en PDF
- 📊 `network_log.json` - Log de requests de red
- ⚡ `performance_metrics.json` - Métricas de rendimiento

### Mejores Prácticas

1. **Usar esperas explícitas**:
   ```python
   await page.wait_for_selector(".elemento")
   await page.wait_for_load_state("networkidle")
   ```

2. **Manejo de errores**:
   ```python
   try:
       await page.click(".boton", timeout=5000)
   except TimeoutError:
       print("Elemento no encontrado")
   ```

3. **Limpieza de recursos**:
   ```python
   try:
       # Tu código aquí
       pass
   finally:
       await browser.close()
   ```

### Troubleshooting

#### Problemas Comunes

1. **Error: "playwright not found"**
   ```bash
   python -m playwright install
   ```

2. **Navegador no se abre**
   ```python
   # Cambiar headless=False
   browser = await p.chromium.launch(headless=False)
   ```

3. **Elementos no encontrados**
   ```python
   # Aumentar timeout
   await page.wait_for_selector(".elemento", timeout=10000)
   ```

### Recursos Adicionales

- 📖 [Documentación oficial de Playwright](https://playwright.dev/python/)
- 🎯 [Selector de elementos](https://playwright.dev/python/docs/selectors)
- 🧪 [Testing con Playwright](https://playwright.dev/python/docs/test-runners)
- 📱 [Emulación de dispositivos](https://playwright.dev/python/docs/emulation)

## Desarrollo

### Herramientas incluidas

- **pytest**: Framework de testing
- **black**: Formateador de código
- **flake8**: Linter para verificar estilo de código
- **mypy**: Verificador de tipos estáticos

### Ejecutar tests

```bash
pytest
```

### Formatear código

```bash
black .
```

### Verificar estilo de código

```bash
flake8 .
```

### Verificar tipos

```bash
mypy .
```

## Contribución

1. Fork el proyecto
2. Crea una rama para tu feature (`git checkout -b feature/nueva-caracteristica`)
3. Commit tus cambios (`git commit -am 'Agrega nueva característica'`)
4. Push a la rama (`git push origin feature/nueva-caracteristica`)
5. Crea un Pull Request

## Licencia

Este proyecto está bajo la Licencia MIT. Ver el archivo `LICENSE` para más detalles.

## Autor

Desarrollador - Proyecto Base Python 3.13