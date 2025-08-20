#!/usr/bin/env python3
"""
Ejemplos avanzados de Playwright para Python 3.13
Demuestra características avanzadas de automatización web
"""

import asyncio
import json
from pathlib import Path
from playwright.async_api import async_playwright, Page, Browser
from typing import Dict, List, Optional, Any


class PlaywrightAdvanced:
    """
    Clase para ejemplos avanzados de Playwright
    """
    
    def __init__(self):
        self.screenshots_dir = Path("screenshots")
        self.screenshots_dir.mkdir(exist_ok=True)
    
    async def ejemplo_formularios(self) -> None:
        """
        Ejemplo de llenado automático de formularios
        """
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=False)
            page = await browser.new_page()
            
            try:
                print("📝 Demostrando llenado de formularios...")
                await page.goto("https://httpbin.org/forms/post")
                
                # Llenar diferentes tipos de campos
                await page.fill('input[name="custname"]', "Juan Pérez")
                await page.fill('input[name="custtel"]', "+34 123 456 789")
                await page.fill('input[name="custemail"]', "juan@ejemplo.com")
                
                # Seleccionar radio button
                await page.check('input[value="small"]')
                
                # Seleccionar checkbox
                await page.check('input[name="topping"][value="bacon"]')
                await page.check('input[name="topping"][value="cheese"]')
                
                # Llenar textarea
                await page.fill('textarea[name="comments"]', 
                                "Este es un comentario de prueba desde Playwright")
                
                print("✅ Formulario llenado correctamente")
                
                # Tomar captura antes de enviar
                await page.screenshot(path=self.screenshots_dir / "formulario_llenado.png")
                
                # Enviar formulario
                await page.click('input[type="submit"]')
                
                # Esperar respuesta
                await page.wait_for_load_state("networkidle")
                
                # Verificar que se envió correctamente
                if "httpbin.org" in page.url:
                    print("📤 Formulario enviado exitosamente")
                    
                    # Capturar respuesta
                    await page.screenshot(path=self.screenshots_dir / "formulario_respuesta.png")
                
            except Exception as e:
                print(f"❌ Error en formularios: {e}")
            
            finally:
                await browser.close()
    
    async def ejemplo_capturas_avanzadas(self) -> None:
        """
        Ejemplo de capturas de pantalla avanzadas
        """
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=False)
            page = await browser.new_page()
            
            try:
                print("📸 Demostrando capturas avanzadas...")
                await page.goto("https://httpbin.org/html")
                
                # Captura de pantalla completa
                await page.screenshot(
                    path=self.screenshots_dir / "pagina_completa.png",
                    full_page=True
                )
                
                # Captura de un elemento específico
                elemento_h1 = await page.query_selector("h1")
                if elemento_h1:
                    await elemento_h1.screenshot(
                        path=self.screenshots_dir / "elemento_h1.png"
                    )
                
                # Captura con configuraciones específicas
                await page.screenshot(
                    path=self.screenshots_dir / "captura_personalizada.png",
                    clip={"x": 0, "y": 0, "width": 800, "height": 600}
                )
                
                print("✅ Capturas guardadas en el directorio 'screenshots'")
                
            except Exception as e:
                print(f"❌ Error en capturas: {e}")
            
            finally:
                await browser.close()
    
    async def ejemplo_interceptacion_red(self) -> None:
        """
        Ejemplo de interceptación y monitoreo de red
        """
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=False)
            page = await browser.new_page()
            
            # Lista para almacenar requests
            requests_capturados: List[Dict[str, Any]] = []
            
            # Interceptar requests
            async def manejar_request(request):
                requests_capturados.append({
                    "url": request.url,
                    "method": request.method,
                    "headers": dict(request.headers),
                    "timestamp": asyncio.get_event_loop().time()
                })
                print(f"🌐 Request: {request.method} {request.url}")
            
            # Interceptar responses
            async def manejar_response(response):
                print(f"📥 Response: {response.status} {response.url}")
            
            try:
                print("🕵️ Demostrando interceptación de red...")
                
                # Configurar interceptores
                page.on("request", manejar_request)
                page.on("response", manejar_response)
                
                # Navegar y capturar tráfico
                await page.goto("https://httpbin.org/json")
                await page.wait_for_load_state("networkidle")
                
                # Hacer más requests
                await page.goto("https://httpbin.org/html")
                await page.wait_for_load_state("networkidle")
                
                print(f"📊 Total de requests capturados: {len(requests_capturados)}")
                
                # Guardar log de requests
                with open("network_log.json", "w", encoding="utf-8") as f:
                    json.dump(requests_capturados, f, indent=2, ensure_ascii=False)
                
                print("💾 Log de red guardado en 'network_log.json'")
                
            except Exception as e:
                print(f"❌ Error en interceptación: {e}")
            
            finally:
                await browser.close()
    
    async def ejemplo_mobile_emulation(self) -> None:
        """
        Ejemplo de emulación de dispositivos móviles
        """
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=False)
            
            try:
                print("📱 Demostrando emulación móvil...")
                
                # Emular iPhone 12
                iphone = p.devices["iPhone 12"]
                page = await browser.new_page(**iphone)
                
                await page.goto("https://httpbin.org/html")
                await page.wait_for_load_state("networkidle")
                
                # Captura en modo móvil
                await page.screenshot(
                    path=self.screenshots_dir / "vista_mobile.png",
                    full_page=True
                )
                
                print(f"📱 Viewport: {page.viewport_size}")
                print(f"🔧 User Agent: {await page.evaluate('navigator.userAgent')}")
                
                # Simular gestos táctiles
                await page.tap("body")
                
                print("✅ Emulación móvil completada")
                
            except Exception as e:
                print(f"❌ Error en emulación móvil: {e}")
            
            finally:
                await browser.close()
    
    async def ejemplo_pdf_generation(self) -> None:
        """
        Ejemplo de generación de PDFs
        """
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)  # PDF requiere headless
            page = await browser.new_page()
            
            try:
                print("📄 Generando PDF...")
                
                # Crear contenido HTML personalizado
                html_content = """
                <!DOCTYPE html>
                <html>
                <head>
                    <title>Reporte Playwright</title>
                    <style>
                        body { font-family: Arial, sans-serif; margin: 40px; }
                        h1 { color: #2E86AB; }
                        .info { background: #f0f8ff; padding: 20px; border-radius: 5px; }
                        .timestamp { color: #666; font-size: 12px; }
                    </style>
                </head>
                <body>
                    <h1>🎭 Reporte de Playwright</h1>
                    <div class="info">
                        <h2>Información del Sistema</h2>
                        <p><strong>Python:</strong> 3.13</p>
                        <p><strong>Playwright:</strong> Última versión</p>
                        <p><strong>Navegador:</strong> Chromium</p>
                    </div>
                    <h2>Características Implementadas</h2>
                    <ul>
                        <li>✅ Automatización básica</li>
                        <li>✅ Llenado de formularios</li>
                        <li>✅ Capturas de pantalla</li>
                        <li>✅ Interceptación de red</li>
                        <li>✅ Emulación móvil</li>
                        <li>✅ Generación de PDF</li>
                    </ul>
                    <div class="timestamp">
                        Generado automáticamente por Playwright
                    </div>
                </body>
                </html>
                """
                
                await page.set_content(html_content)
                
                # Generar PDF
                await page.pdf(
                    path="reporte_playwright.pdf",
                    format="A4",
                    print_background=True,
                    margin={
                        "top": "1cm",
                        "right": "1cm",
                        "bottom": "1cm",
                        "left": "1cm"
                    }
                )
                
                print("📄 PDF generado: 'reporte_playwright.pdf'")
                
            except Exception as e:
                print(f"❌ Error generando PDF: {e}")
            
            finally:
                await browser.close()
    
    async def ejemplo_performance_monitoring(self) -> None:
        """
        Ejemplo de monitoreo de rendimiento
        """
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=False)
            page = await browser.new_page()
            
            try:
                print("⚡ Monitoreando rendimiento...")
                
                # Iniciar medición de rendimiento
                await page.goto("https://httpbin.org/delay/1")
                
                # Obtener métricas de rendimiento
                performance_timing = await page.evaluate("""
                    () => {
                        const timing = performance.timing;
                        return {
                            navigationStart: timing.navigationStart,
                            domContentLoaded: timing.domContentLoadedEventEnd - timing.navigationStart,
                            loadComplete: timing.loadEventEnd - timing.navigationStart,
                            firstPaint: performance.getEntriesByType('paint')[0]?.startTime || 0
                        };
                    }
                """)
                
                print("📊 Métricas de rendimiento:")
                print(f"   DOM Content Loaded: {performance_timing['domContentLoaded']}ms")
                print(f"   Load Complete: {performance_timing['loadComplete']}ms")
                print(f"   First Paint: {performance_timing['firstPaint']}ms")
                
                # Guardar métricas
                with open("performance_metrics.json", "w") as f:
                    json.dump(performance_timing, f, indent=2)
                
                print("💾 Métricas guardadas en 'performance_metrics.json'")
                
            except Exception as e:
                print(f"❌ Error en monitoreo: {e}")
            
            finally:
                await browser.close()


async def main() -> None:
    """
    Función principal que ejecuta todos los ejemplos avanzados
    """
    print("🎭 Ejemplos Avanzados de Playwright para Python 3.13")
    print("=" * 60)
    
    playwright_advanced = PlaywrightAdvanced()
    
    ejemplos = [
        ("Llenado de Formularios", playwright_advanced.ejemplo_formularios),
        ("Capturas Avanzadas", playwright_advanced.ejemplo_capturas_avanzadas),
        ("Interceptación de Red", playwright_advanced.ejemplo_interceptacion_red),
        ("Emulación Móvil", playwright_advanced.ejemplo_mobile_emulation),
        ("Generación de PDF", playwright_advanced.ejemplo_pdf_generation),
        ("Monitoreo de Rendimiento", playwright_advanced.ejemplo_performance_monitoring)
    ]
    
    for i, (nombre, funcion) in enumerate(ejemplos, 1):
        try:
            print(f"\n{i}️⃣ Ejecutando: {nombre}")
            print("-" * 40)
            await funcion()
            print(f"✅ {nombre} completado")
            
            # Pausa entre ejemplos
            await asyncio.sleep(1)
            
        except KeyboardInterrupt:
            print(f"\n⚠️ Ejecución interrumpida en: {nombre}")
            break
        except Exception as e:
            print(f"❌ Error en {nombre}: {e}")
            continue
    
    print("\n🎉 Todos los ejemplos avanzados completados!")
    print("📁 Archivos generados:")
    print("   - screenshots/ (capturas de pantalla)")
    print("   - network_log.json (log de red)")
    print("   - reporte_playwright.pdf (reporte en PDF)")
    print("   - performance_metrics.json (métricas de rendimiento)")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n⚠️ Ejecución interrumpida por el usuario")
    except Exception as e:
        print(f"\n❌ Error general: {e}")