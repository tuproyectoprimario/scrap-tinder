"""
🎯 Motor de Selectores
Sistema inteligente para selección de elementos con prioridad CSS y fallback XPath
"""

from typing import List, Dict, Any, Optional, Union, Tuple
from dataclasses import dataclass
from enum import Enum
import re
import structlog
from playwright.async_api import Page, ElementHandle, Locator

logger = structlog.get_logger(__name__)


class SelectorType(str, Enum):
    """Tipos de selectores soportados"""
    CSS = "css"
    XPATH = "xpath"
    TEXT = "text"
    PLACEHOLDER = "placeholder"
    ROLE = "role"


class ExtractionMethod(str, Enum):
    """Métodos de extracción de datos"""
    TEXT = "text"
    HTML = "html"
    ATTRIBUTE = "attribute"
    HREF = "href"
    SRC = "src"
    VALUE = "value"
    INNER_TEXT = "innerText"
    TEXT_CONTENT = "textContent"


@dataclass
class SelectorConfig:
    """Configuración de un selector"""
    css_selector: Optional[str] = None
    xpath_selector: Optional[str] = None
    text_selector: Optional[str] = None
    attribute_name: Optional[str] = None
    extraction_method: ExtractionMethod = ExtractionMethod.TEXT
    multiple: bool = False
    required: bool = True
    timeout: int = 5000
    wait_for: Optional[str] = None  # 'visible', 'hidden', 'attached', 'detached'


@dataclass
class ExtractionResult:
    """Resultado de extracción"""
    success: bool
    data: Union[str, List[str], None]
    selector_used: Optional[str]
    selector_type: Optional[SelectorType]
    error: Optional[str] = None
    element_count: int = 0


class SelectorEngine:
    """
    Motor de selectores con estrategia CSS-first y fallback XPath
    Implementa la prioridad especificada: CSS primero, XPath como arma secreta
    """
    
    def __init__(self):
        self.stats = {
            "css_success": 0,
            "xpath_success": 0,
            "css_failures": 0,
            "xpath_failures": 0,
            "total_extractions": 0
        }
    
    async def extract_data(
        self, 
        page: Page, 
        config: SelectorConfig,
        field_name: str = "unknown"
    ) -> ExtractionResult:
        """
        Extraer datos usando la estrategia CSS-first con fallback XPath
        
        Args:
            page: Página de Playwright
            config: Configuración del selector
            field_name: Nombre del campo para logging
            
        Returns:
            Resultado de la extracción
        """
        self.stats["total_extractions"] += 1
        
        logger.debug(
            "Iniciando extracción",
            field=field_name,
            css=config.css_selector,
            xpath=config.xpath_selector,
            method=config.extraction_method
        )
        
        # Estrategia 1: Intentar CSS primero (Prioridad #1)
        if config.css_selector:
            result = await self._try_css_extraction(page, config, field_name)
            if result.success:
                self.stats["css_success"] += 1
                logger.debug(
                    "✅ Extracción CSS exitosa",
                    field=field_name,
                    selector=config.css_selector,
                    count=result.element_count
                )
                return result
            else:
                self.stats["css_failures"] += 1
                logger.debug(
                    "❌ CSS falló, intentando XPath",
                    field=field_name,
                    css_error=result.error
                )
        
        # Estrategia 2: XPath como arma secreta (Prioridad #2)
        if config.xpath_selector:
            result = await self._try_xpath_extraction(page, config, field_name)
            if result.success:
                self.stats["xpath_success"] += 1
                logger.debug(
                    "✅ Extracción XPath exitosa (arma secreta)",
                    field=field_name,
                    selector=config.xpath_selector,
                    count=result.element_count
                )
                return result
            else:
                self.stats["xpath_failures"] += 1
                logger.warning(
                    "❌ Ambos selectores fallaron",
                    field=field_name,
                    xpath_error=result.error
                )
        
        # Estrategia 3: Selector por texto si está disponible
        if config.text_selector:
            result = await self._try_text_extraction(page, config, field_name)
            if result.success:
                logger.debug(
                    "✅ Extracción por texto exitosa",
                    field=field_name,
                    text=config.text_selector
                )
                return result
        
        # Si todo falla
        error_msg = f"Todos los selectores fallaron para el campo '{field_name}'"
        logger.error(error_msg, field=field_name)
        
        return ExtractionResult(
            success=False,
            data=None,
            selector_used=None,
            selector_type=None,
            error=error_msg
        )
    
    async def _try_css_extraction(
        self, 
        page: Page, 
        config: SelectorConfig, 
        field_name: str
    ) -> ExtractionResult:
        """Intentar extracción con selector CSS"""
        try:
            # Esperar por el elemento si se especifica
            if config.wait_for:
                await page.wait_for_selector(
                    config.css_selector,
                    state=config.wait_for,
                    timeout=config.timeout
                )
            
            # Obtener elementos
            if config.multiple:
                elements = await page.query_selector_all(config.css_selector)
                if not elements:
                    return ExtractionResult(
                        success=False,
                        data=None,
                        selector_used=config.css_selector,
                        selector_type=SelectorType.CSS,
                        error="No se encontraron elementos"
                    )
                
                # Extraer datos de múltiples elementos
                data = []
                for element in elements:
                    extracted = await self._extract_from_element(element, config)
                    if extracted:
                        data.append(extracted)
                
                return ExtractionResult(
                    success=len(data) > 0,
                    data=data,
                    selector_used=config.css_selector,
                    selector_type=SelectorType.CSS,
                    element_count=len(elements)
                )
            
            else:
                element = await page.query_selector(config.css_selector)
                if not element:
                    return ExtractionResult(
                        success=False,
                        data=None,
                        selector_used=config.css_selector,
                        selector_type=SelectorType.CSS,
                        error="Elemento no encontrado"
                    )
                
                data = await self._extract_from_element(element, config)
                
                return ExtractionResult(
                    success=data is not None,
                    data=data,
                    selector_used=config.css_selector,
                    selector_type=SelectorType.CSS,
                    element_count=1
                )
        
        except Exception as e:
            return ExtractionResult(
                success=False,
                data=None,
                selector_used=config.css_selector,
                selector_type=SelectorType.CSS,
                error=str(e)
            )
    
    async def _try_xpath_extraction(
        self, 
        page: Page, 
        config: SelectorConfig, 
        field_name: str
    ) -> ExtractionResult:
        """Intentar extracción con selector XPath (arma secreta)"""
        try:
            # XPath no soporta wait_for_selector directamente, usar locator
            locator = page.locator(f"xpath={config.xpath_selector}")
            
            if config.wait_for:
                await locator.first.wait_for(
                    state=config.wait_for,
                    timeout=config.timeout
                )
            
            # Obtener elementos
            if config.multiple:
                count = await locator.count()
                if count == 0:
                    return ExtractionResult(
                        success=False,
                        data=None,
                        selector_used=config.xpath_selector,
                        selector_type=SelectorType.XPATH,
                        error="No se encontraron elementos"
                    )
                
                # Extraer datos de múltiples elementos
                data = []
                for i in range(count):
                    element_locator = locator.nth(i)
                    extracted = await self._extract_from_locator(element_locator, config)
                    if extracted:
                        data.append(extracted)
                
                return ExtractionResult(
                    success=len(data) > 0,
                    data=data,
                    selector_used=config.xpath_selector,
                    selector_type=SelectorType.XPATH,
                    element_count=count
                )
            
            else:
                # Verificar que existe al menos un elemento
                count = await locator.count()
                if count == 0:
                    return ExtractionResult(
                        success=False,
                        data=None,
                        selector_used=config.xpath_selector,
                        selector_type=SelectorType.XPATH,
                        error="Elemento no encontrado"
                    )
                
                data = await self._extract_from_locator(locator.first, config)
                
                return ExtractionResult(
                    success=data is not None,
                    data=data,
                    selector_used=config.xpath_selector,
                    selector_type=SelectorType.XPATH,
                    element_count=1
                )
        
        except Exception as e:
            return ExtractionResult(
                success=False,
                data=None,
                selector_used=config.xpath_selector,
                selector_type=SelectorType.XPATH,
                error=str(e)
            )
    
    async def _try_text_extraction(
        self, 
        page: Page, 
        config: SelectorConfig, 
        field_name: str
    ) -> ExtractionResult:
        """Intentar extracción por texto"""
        try:
            locator = page.get_by_text(config.text_selector)
            
            if config.multiple:
                count = await locator.count()
                if count == 0:
                    return ExtractionResult(
                        success=False,
                        data=None,
                        selector_used=config.text_selector,
                        selector_type=SelectorType.TEXT,
                        error="No se encontraron elementos"
                    )
                
                data = []
                for i in range(count):
                    element_locator = locator.nth(i)
                    extracted = await self._extract_from_locator(element_locator, config)
                    if extracted:
                        data.append(extracted)
                
                return ExtractionResult(
                    success=len(data) > 0,
                    data=data,
                    selector_used=config.text_selector,
                    selector_type=SelectorType.TEXT,
                    element_count=count
                )
            
            else:
                count = await locator.count()
                if count == 0:
                    return ExtractionResult(
                        success=False,
                        data=None,
                        selector_used=config.text_selector,
                        selector_type=SelectorType.TEXT,
                        error="Elemento no encontrado"
                    )
                
                data = await self._extract_from_locator(locator.first, config)
                
                return ExtractionResult(
                    success=data is not None,
                    data=data,
                    selector_used=config.text_selector,
                    selector_type=SelectorType.TEXT,
                    element_count=1
                )
        
        except Exception as e:
            return ExtractionResult(
                success=False,
                data=None,
                selector_used=config.text_selector,
                selector_type=SelectorType.TEXT,
                error=str(e)
            )
    
    async def _extract_from_element(
        self, 
        element: ElementHandle, 
        config: SelectorConfig
    ) -> Optional[str]:
        """Extraer datos de un ElementHandle"""
        try:
            if config.extraction_method == ExtractionMethod.TEXT:
                return await element.text_content()
            elif config.extraction_method == ExtractionMethod.INNER_TEXT:
                return await element.inner_text()
            elif config.extraction_method == ExtractionMethod.HTML:
                return await element.inner_html()
            elif config.extraction_method == ExtractionMethod.ATTRIBUTE:
                if config.attribute_name:
                    return await element.get_attribute(config.attribute_name)
            elif config.extraction_method == ExtractionMethod.HREF:
                return await element.get_attribute("href")
            elif config.extraction_method == ExtractionMethod.SRC:
                return await element.get_attribute("src")
            elif config.extraction_method == ExtractionMethod.VALUE:
                return await element.get_attribute("value")
            
            return None
        
        except Exception as e:
            logger.warning(f"Error extrayendo datos del elemento: {e}")
            return None
    
    async def _extract_from_locator(
        self, 
        locator: Locator, 
        config: SelectorConfig
    ) -> Optional[str]:
        """Extraer datos de un Locator"""
        try:
            if config.extraction_method == ExtractionMethod.TEXT:
                return await locator.text_content()
            elif config.extraction_method == ExtractionMethod.INNER_TEXT:
                return await locator.inner_text()
            elif config.extraction_method == ExtractionMethod.HTML:
                return await locator.inner_html()
            elif config.extraction_method == ExtractionMethod.ATTRIBUTE:
                if config.attribute_name:
                    return await locator.get_attribute(config.attribute_name)
            elif config.extraction_method == ExtractionMethod.HREF:
                return await locator.get_attribute("href")
            elif config.extraction_method == ExtractionMethod.SRC:
                return await locator.get_attribute("src")
            elif config.extraction_method == ExtractionMethod.VALUE:
                return await locator.get_attribute("value")
            
            return None
        
        except Exception as e:
            logger.warning(f"Error extrayendo datos del locator: {e}")
            return None
    
    def validate_css_selector(self, selector: str) -> Tuple[bool, Optional[str]]:
        """
        Validar sintaxis de selector CSS
        
        Args:
            selector: Selector CSS a validar
            
        Returns:
            Tupla (es_válido, mensaje_error)
        """
        if not selector or not selector.strip():
            return False, "Selector CSS vacío"
        
        # Validaciones básicas de sintaxis CSS
        try:
            # Verificar caracteres no permitidos
            if re.search(r'[<>]', selector):
                return False, "Selector CSS contiene caracteres no válidos"
            
            # Verificar que no sea XPath
            if selector.startswith('//') or selector.startswith('./'):
                return False, "Parece ser un selector XPath, no CSS"
            
            return True, None
        
        except Exception as e:
            return False, f"Error validando selector CSS: {e}"
    
    def validate_xpath_selector(self, selector: str) -> Tuple[bool, Optional[str]]:
        """
        Validar sintaxis de selector XPath
        
        Args:
            selector: Selector XPath a validar
            
        Returns:
            Tupla (es_válido, mensaje_error)
        """
        if not selector or not selector.strip():
            return False, "Selector XPath vacío"
        
        try:
            # Validaciones básicas de sintaxis XPath
            if not (selector.startswith('//') or selector.startswith('./') or 
                   selector.startswith('/') or selector.startswith('(')):
                return False, "XPath debe comenzar con //, ./, / o ("
            
            # Verificar balance de paréntesis
            if selector.count('(') != selector.count(')'):
                return False, "Paréntesis desbalanceados en XPath"
            
            # Verificar balance de corchetes
            if selector.count('[') != selector.count(']'):
                return False, "Corchetes desbalanceados en XPath"
            
            return True, None
        
        except Exception as e:
            return False, f"Error validando selector XPath: {e}"
    
    def get_stats(self) -> Dict[str, Any]:
        """Obtener estadísticas del motor de selectores"""
        total_attempts = self.stats["css_success"] + self.stats["css_failures"] + \
                        self.stats["xpath_success"] + self.stats["xpath_failures"]
        
        css_success_rate = 0
        xpath_success_rate = 0
        
        if self.stats["css_success"] + self.stats["css_failures"] > 0:
            css_success_rate = self.stats["css_success"] / (
                self.stats["css_success"] + self.stats["css_failures"]
            ) * 100
        
        if self.stats["xpath_success"] + self.stats["xpath_failures"] > 0:
            xpath_success_rate = self.stats["xpath_success"] / (
                self.stats["xpath_success"] + self.stats["xpath_failures"]
            ) * 100
        
        return {
            "total_extractions": self.stats["total_extractions"],
            "total_attempts": total_attempts,
            "css_success": self.stats["css_success"],
            "css_failures": self.stats["css_failures"],
            "css_success_rate": round(css_success_rate, 2),
            "xpath_success": self.stats["xpath_success"],
            "xpath_failures": self.stats["xpath_failures"],
            "xpath_success_rate": round(xpath_success_rate, 2),
            "css_first_strategy_effectiveness": round(
                (self.stats["css_success"] / max(total_attempts, 1)) * 100, 2
            )
        }
    
    def reset_stats(self):
        """Resetear estadísticas"""
        self.stats = {
            "css_success": 0,
            "xpath_success": 0,
            "css_failures": 0,
            "xpath_failures": 0,
            "total_extractions": 0
        }