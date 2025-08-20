"""Utilidades para manejo de user agents aleatorios."""

import random
from typing import List, Optional
import logging

logger = logging.getLogger(__name__)

# Lista de user agents comunes y actualizados
USER_AGENTS = [
    # Chrome en Windows
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36",
    
    # Chrome en macOS
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    
    # Chrome en Linux
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    
    # Firefox en Windows
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:120.0) Gecko/20100101 Firefox/120.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:119.0) Gecko/20100101 Firefox/119.0",
    
    # Firefox en macOS
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:121.0) Gecko/20100101 Firefox/121.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:120.0) Gecko/20100101 Firefox/120.0",
    
    # Firefox en Linux
    "Mozilla/5.0 (X11; Linux x86_64; rv:121.0) Gecko/20100101 Firefox/121.0",
    "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:121.0) Gecko/20100101 Firefox/121.0",
    
    # Safari en macOS
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Safari/605.1.15",
    
    # Edge en Windows
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36 Edg/119.0.0.0",
    
    # Chrome en Android
    "Mozilla/5.0 (Linux; Android 14; SM-G998B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
    "Mozilla/5.0 (Linux; Android 13; SM-A515F) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
    
    # Safari en iOS
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Mobile/15E148 Safari/604.1",
    "Mozilla/5.0 (iPad; CPU OS 17_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Mobile/15E148 Safari/604.1",
]

# User agents específicos por categoría
DESKTOP_USER_AGENTS = [
    ua for ua in USER_AGENTS 
    if not any(mobile in ua for mobile in ['Mobile', 'Android', 'iPhone', 'iPad'])
]

MOBILE_USER_AGENTS = [
    ua for ua in USER_AGENTS 
    if any(mobile in ua for mobile in ['Mobile', 'Android', 'iPhone', 'iPad'])
]

CHROME_USER_AGENTS = [
    ua for ua in USER_AGENTS if 'Chrome' in ua and 'Edg' not in ua
]

FIREFOX_USER_AGENTS = [
    ua for ua in USER_AGENTS if 'Firefox' in ua
]

SAFARI_USER_AGENTS = [
    ua for ua in USER_AGENTS if 'Safari' in ua and 'Chrome' not in ua
]


def get_random_user_agent(category: Optional[str] = None) -> str:
    """
    Obtener un user agent aleatorio.
    
    Args:
        category: Categoría específica ('desktop', 'mobile', 'chrome', 'firefox', 'safari')
    
    Returns:
        User agent string aleatorio
    """
    try:
        if category == 'desktop':
            agents = DESKTOP_USER_AGENTS
        elif category == 'mobile':
            agents = MOBILE_USER_AGENTS
        elif category == 'chrome':
            agents = CHROME_USER_AGENTS
        elif category == 'firefox':
            agents = FIREFOX_USER_AGENTS
        elif category == 'safari':
            agents = SAFARI_USER_AGENTS
        else:
            agents = USER_AGENTS
        
        if not agents:
            logger.warning(f"⚠️ No se encontraron user agents para la categoría: {category}")
            agents = USER_AGENTS
        
        selected_agent = random.choice(agents)
        logger.debug(f"🎭 User agent seleccionado: {selected_agent[:50]}...")
        
        return selected_agent
        
    except Exception as e:
        logger.error(f"❌ Error obteniendo user agent: {str(e)}")
        # Fallback a un user agent por defecto
        return "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"


def get_user_agents_by_browser(browser: str) -> List[str]:
    """
    Obtener lista de user agents para un navegador específico.
    
    Args:
        browser: Nombre del navegador ('chrome', 'firefox', 'safari', 'edge')
    
    Returns:
        Lista de user agents para el navegador especificado
    """
    browser_lower = browser.lower()
    
    if browser_lower == 'chrome':
        return CHROME_USER_AGENTS
    elif browser_lower == 'firefox':
        return FIREFOX_USER_AGENTS
    elif browser_lower == 'safari':
        return SAFARI_USER_AGENTS
    elif browser_lower == 'edge':
        return [ua for ua in USER_AGENTS if 'Edg' in ua]
    else:
        logger.warning(f"⚠️ Navegador no reconocido: {browser}")
        return USER_AGENTS


def get_user_agents_by_platform(platform: str) -> List[str]:
    """
    Obtener lista de user agents para una plataforma específica.
    
    Args:
        platform: Plataforma ('windows', 'macos', 'linux', 'android', 'ios')
    
    Returns:
        Lista de user agents para la plataforma especificada
    """
    platform_lower = platform.lower()
    
    if platform_lower == 'windows':
        return [ua for ua in USER_AGENTS if 'Windows NT' in ua]
    elif platform_lower in ['macos', 'mac']:
        return [ua for ua in USER_AGENTS if 'Macintosh' in ua]
    elif platform_lower == 'linux':
        return [ua for ua in USER_AGENTS if 'Linux' in ua and 'Android' not in ua]
    elif platform_lower == 'android':
        return [ua for ua in USER_AGENTS if 'Android' in ua]
    elif platform_lower == 'ios':
        return [ua for ua in USER_AGENTS if any(ios in ua for ios in ['iPhone', 'iPad'])]
    else:
        logger.warning(f"⚠️ Plataforma no reconocida: {platform}")
        return USER_AGENTS


def rotate_user_agent(current_agent: str, category: Optional[str] = None) -> str:
    """
    Rotar a un user agent diferente al actual.
    
    Args:
        current_agent: User agent actual
        category: Categoría específica para la rotación
    
    Returns:
        Nuevo user agent diferente al actual
    """
    try:
        if category:
            available_agents = get_random_user_agent.__globals__()[f"{category.upper()}_USER_AGENTS"]
        else:
            available_agents = USER_AGENTS
        
        # Filtrar el user agent actual
        different_agents = [ua for ua in available_agents if ua != current_agent]
        
        if not different_agents:
            logger.warning("⚠️ No hay user agents diferentes disponibles")
            return get_random_user_agent(category)
        
        new_agent = random.choice(different_agents)
        logger.debug(f"🔄 User agent rotado: {new_agent[:50]}...")
        
        return new_agent
        
    except Exception as e:
        logger.error(f"❌ Error rotando user agent: {str(e)}")
        return get_random_user_agent(category)


def is_mobile_user_agent(user_agent: str) -> bool:
    """
    Verificar si un user agent corresponde a un dispositivo móvil.
    
    Args:
        user_agent: User agent string a verificar
    
    Returns:
        True si es un user agent móvil, False en caso contrario
    """
    mobile_indicators = ['Mobile', 'Android', 'iPhone', 'iPad', 'iPod', 'BlackBerry', 'Windows Phone']
    return any(indicator in user_agent for indicator in mobile_indicators)


def get_browser_from_user_agent(user_agent: str) -> str:
    """
    Extraer el nombre del navegador de un user agent.
    
    Args:
        user_agent: User agent string
    
    Returns:
        Nombre del navegador detectado
    """
    user_agent_lower = user_agent.lower()
    
    if 'edg' in user_agent_lower:
        return 'Edge'
    elif 'chrome' in user_agent_lower:
        return 'Chrome'
    elif 'firefox' in user_agent_lower:
        return 'Firefox'
    elif 'safari' in user_agent_lower and 'chrome' not in user_agent_lower:
        return 'Safari'
    elif 'opera' in user_agent_lower:
        return 'Opera'
    else:
        return 'Unknown'


def get_platform_from_user_agent(user_agent: str) -> str:
    """
    Extraer la plataforma de un user agent.
    
    Args:
        user_agent: User agent string
    
    Returns:
        Plataforma detectada
    """
    if 'Windows NT' in user_agent:
        return 'Windows'
    elif 'Macintosh' in user_agent:
        return 'macOS'
    elif 'Linux' in user_agent and 'Android' not in user_agent:
        return 'Linux'
    elif 'Android' in user_agent:
        return 'Android'
    elif any(ios in user_agent for ios in ['iPhone', 'iPad', 'iPod']):
        return 'iOS'
    else:
        return 'Unknown'


# Configuración de rotación automática
class UserAgentRotator:
    """Clase para rotación automática de user agents."""
    
    def __init__(self, category: Optional[str] = None, rotation_frequency: int = 10):
        """
        Inicializar rotador de user agents.
        
        Args:
            category: Categoría de user agents a usar
            rotation_frequency: Frecuencia de rotación (cada N requests)
        """
        self.category = category
        self.rotation_frequency = rotation_frequency
        self.current_agent = get_random_user_agent(category)
        self.request_count = 0
        
        logger.info(f"🎭 UserAgentRotator inicializado (categoría: {category}, frecuencia: {rotation_frequency})")
    
    def get_user_agent(self) -> str:
        """
        Obtener user agent actual, rotando si es necesario.
        
        Returns:
            User agent string
        """
        self.request_count += 1
        
        if self.request_count >= self.rotation_frequency:
            self.rotate()
            self.request_count = 0
        
        return self.current_agent
    
    def rotate(self) -> str:
        """
        Forzar rotación a un nuevo user agent.
        
        Returns:
            Nuevo user agent
        """
        old_agent = self.current_agent
        self.current_agent = rotate_user_agent(self.current_agent, self.category)
        
        logger.debug(f"🔄 User agent rotado: {old_agent[:30]}... → {self.current_agent[:30]}...")
        
        return self.current_agent
    
    def reset_counter(self):
        """Reiniciar contador de requests."""
        self.request_count = 0
        logger.debug("🔄 Contador de rotación reiniciado")