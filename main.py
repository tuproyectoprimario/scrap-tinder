#!/usr/bin/env python3
"""
Proyecto Base Python 3.13
Un proyecto básico de Python que demuestra las características de Python 3.13
"""

import sys
from typing import Optional


def main() -> None:
    """
    Función principal del programa
    """
    print("¡Bienvenido al proyecto base Python 3.13!")
    print(f"Versión de Python: {sys.version}")
    
    # Ejemplo de uso de type hints mejorados en Python 3.13
    resultado = calcular_suma(10, 20)
    print(f"Resultado de la suma: {resultado}")
    
    # Ejemplo de manejo de datos
    datos = procesar_datos([1, 2, 3, 4, 5])
    print(f"Datos procesados: {datos}")


def calcular_suma(a: int, b: int) -> int:
    """
    Calcula la suma de dos números enteros
    
    Args:
        a (int): Primer número
        b (int): Segundo número
    
    Returns:
        int: La suma de a y b
    """
    return a + b


def procesar_datos(lista: list[int]) -> list[int]:
    """
    Procesa una lista de números aplicando una transformación
    
    Args:
        lista (list[int]): Lista de números enteros
    
    Returns:
        list[int]: Lista procesada con números multiplicados por 2
    """
    return [x * 2 for x in lista]


def obtener_configuracion() -> dict[str, str | int]:
    """
    Retorna la configuración básica del proyecto
    
    Returns:
        dict: Diccionario con configuración
    """
    return {
        "nombre": "Proyecto Base Python",
        "version": "1.0.0",
        "python_version": "3.13",
        "autor": "Desarrollador"
    }


if __name__ == "__main__":
    main()