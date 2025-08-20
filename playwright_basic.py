#!/usr/bin/env python3
"""
Ejemplo básico de Playwright para Python 3.13
Demuestra automatización web básica con Playwright
"""

import asyncio
from playwright.async_api import async_playwright
from typing import Optional


async def ejemplo_basico() -> None:
    """
    Ejemplo básico de navegación web con Playwright
    """
    async with async_playwright() as p:
        # Lanzar navegador (Chromium por defecto)
        browser = await p.chromium.launch(headless=False)  # headless=False para ver el navegador
        
        # Crear nueva página
        page = await browser.new_page()
        
        try:
            print("🚀 Navegando a Google...")
            await page.goto("https://www.google.com")
            
            # Esperar a que la página cargue
            await page.wait_for_load_state("networkidle")
            
            # Obtener el título de la página
            titulo = await page.title()
            print(f"📄 Título de la página: {titulo}")
            
            # Buscar el campo de búsqueda y escribir
            print("🔍 Realizando búsqueda...")
            await page.fill('textarea[name="q"]', "Playwright Python")
            await page.press('textarea[name="q"]', "Enter")
            
            # Esperar a que aparezcan los resultados
            await page.wait_for_selector("#search")
            
            # Obtener el primer resultado
            primer_resultado = await page.query_selector("h3")
            if primer_resultado:
                texto_resultado = await primer_resultado.text_content()
                print(f"🎯 Primer resultado: {texto_resultado}")
            
            # Tomar captura de pantalla
            await page.screenshot(path="busqueda_google.png")
            print("📸 Captura de pantalla guardada como 'busqueda_google.png'")
            
            # Esperar un poco para ver el resultado
            await page.wait_for_timeout(2000)
            
        except Exception as e:
            print(f"❌ Error durante la automatización: {e}")
        
        finally:
            # Cerrar navegador
            await browser.close()
            print("✅ Navegador cerrado")


async def ejemplo_multiples_paginas() -> None:
    """
    Ejemplo de manejo de múltiples páginas
    """
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        
        try:
            # Crear múltiples páginas
            pagina1 = await browser.new_page()
            pagina2 = await browser.new_page()
            
            print("🌐 Navegando a múltiples sitios...")
            
            # Navegar a diferentes sitios en paralelo
            await asyncio.gather(
                pagina1.goto("https://httpbin.org/json"),
                pagina2.goto("https://httpbin.org/html")
            )
            
            # Obtener información de ambas páginas
            titulo1 = await pagina1.title()
            titulo2 = await pagina2.title()
            
            print(f"📄 Página 1: {titulo1}")
            print(f"📄 Página 2: {titulo2}")
            
            # Obtener contenido JSON de la primera página
            contenido_json = await pagina1.text_content("pre")
            print(f"📊 Contenido JSON: {contenido_json[:100]}...")
            
        except Exception as e:
            print(f"❌ Error: {e}")
        
        finally:
            await browser.close()
            print("✅ Todas las páginas cerradas")


async def ejemplo_esperas_inteligentes() -> None:
    """
    Ejemplo de esperas inteligentes y manejo de elementos dinámicos
    """
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()
        
        try:
            print("⏳ Demostrando esperas inteligentes...")
            await page.goto("https://httpbin.org/delay/2")
            
            # Esperar a que la página cargue completamente
            await page.wait_for_load_state("domcontentloaded")
            print("✅ Página cargada después del delay")
            
            # Obtener el contenido
            contenido = await page.text_content("body")
            print(f"📄 Contenido recibido: {len(contenido)} caracteres")
            
        except Exception as e:
            print(f"❌ Error: {e}")
        
        finally:
            await browser.close()


def main() -> None:
    """
    Función principal que ejecuta los ejemplos
    """
    print("🎭 Ejemplos de Playwright para Python 3.13")
    print("=" * 50)
    
    try:
        print("\n1️⃣ Ejecutando ejemplo básico...")
        asyncio.run(ejemplo_basico())
        
        print("\n2️⃣ Ejecutando ejemplo de múltiples páginas...")
        asyncio.run(ejemplo_multiples_paginas())
        
        print("\n3️⃣ Ejecutando ejemplo de esperas inteligentes...")
        asyncio.run(ejemplo_esperas_inteligentes())
        
        print("\n🎉 Todos los ejemplos completados exitosamente!")
        
    except KeyboardInterrupt:
        print("\n⚠️ Ejecución interrumpida por el usuario")
    except Exception as e:
        print(f"\n❌ Error general: {e}")


if __name__ == "__main__":
    main()