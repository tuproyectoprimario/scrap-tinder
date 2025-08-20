"""
🔄 Rotador de User Agents
Sistema para rotar automáticamente user agents y evitar detección
"""

import random
from typing import List, Optional
from dataclasses import dataclass
import structlog

logger = structlog.get_logger(__name__)


@dataclass
class UserAgentInfo:
    """Información de un User Agent"""
    agent: str
    browser: str
    platform: str
    mobile: bool = False


class UserAgentRotator:
    """
    Rotador inteligente de User Agents
    Mantiene una lista de user agents actualizados y los rota automáticamente
    """
    
    def __init__(self):
        self.user_agents = self._load_user_agents()
        self.current_index = 0
        self.used_agents = set()
        
    def _load_user_agents(self) -> List[UserAgentInfo]:
        """Cargar lista de user agents actualizados"""
        return [
            # Chrome Windows
            UserAgentInfo(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Chrome", "Windows"
            ),
            UserAgentInfo(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
                "Chrome", "Windows"
            ),
            UserAgentInfo(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36",
                "Chrome", "Windows"
            ),
            
            # Chrome macOS
            UserAgentInfo(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Chrome", "macOS"
            ),
            UserAgentInfo(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
                "Chrome", "macOS"
            ),
            
            # Firefox Windows
            UserAgentInfo(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
                "Firefox", "Windows"
            ),
            UserAgentInfo(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:120.0) Gecko/20100101 Firefox/120.0",
                "Firefox", "Windows"
            ),
            
            # Firefox macOS
            UserAgentInfo(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:121.0) Gecko/20100101 Firefox/121.0",
                "Firefox", "macOS"
            ),
            
            # Safari macOS
            UserAgentInfo(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15",
                "Safari", "macOS"
            ),
            UserAgentInfo(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15",
                "Safari", "macOS"
            ),
            
            # Edge Windows
            UserAgentInfo(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0",
                "Edge", "Windows"
            ),
            
            # Chrome Linux
            UserAgentInfo(
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Chrome", "Linux"
            ),
            
            # Mobile Chrome Android
            UserAgentInfo(
                "Mozilla/5.0 (Linux; Android 10; SM-G973F) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
                "Chrome", "Android", mobile=True
            ),
            UserAgentInfo(
                "Mozilla/5.0 (Linux; Android 11; Pixel 5) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
                "Chrome", "Android", mobile=True
            ),
            
            # Mobile Safari iOS
            UserAgentInfo(
                "Mozilla/5.0 (iPhone; CPU iPhone OS 17_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Mobile/15E148 Safari/604.1",
                "Safari", "iOS", mobile=True
            ),
            UserAgentInfo(
                "Mozilla/5.0 (iPad; CPU OS 17_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Mobile/15E148 Safari/604.1",
                "Safari", "iOS", mobile=True
            ),
        ]
    
    def get_random_agent(self, mobile_only: bool = False, desktop_only: bool = False) -> str:
        """
        Obtener un user agent aleatorio
        
        Args:
            mobile_only: Solo user agents móviles
            desktop_only: Solo user agents de escritorio
            
        Returns:
            User agent string
        """
        available_agents = self.user_agents
        
        if mobile_only:
            available_agents = [ua for ua in self.user_agents if ua.mobile]
        elif desktop_only:
            available_agents = [ua for ua in self.user_agents if not ua.mobile]
        
        if not available_agents:
            logger.warning("No hay user agents disponibles para los filtros especificados")
            return self.user_agents[0].agent
        
        selected = random.choice(available_agents)
        
        logger.debug(
            "User agent seleccionado",
            browser=selected.browser,
            platform=selected.platform,
            mobile=selected.mobile
        )
        
        return selected.agent
    
    def get_next_agent(self) -> str:
        """
        Obtener el siguiente user agent en rotación secuencial
        
        Returns:
            User agent string
        """
        if self.current_index >= len(self.user_agents):
            self.current_index = 0
        
        agent = self.user_agents[self.current_index]
        self.current_index += 1
        
        logger.debug(
            "User agent rotado",
            index=self.current_index - 1,
            browser=agent.browser,
            platform=agent.platform
        )
        
        return agent.agent
    
    def get_agent_by_browser(self, browser: str, mobile: bool = False) -> Optional[str]:
        """
        Obtener user agent por tipo de navegador
        
        Args:
            browser: Tipo de navegador (Chrome, Firefox, Safari, Edge)
            mobile: Si debe ser móvil
            
        Returns:
            User agent string o None si no se encuentra
        """
        matching_agents = [
            ua for ua in self.user_agents 
            if ua.browser.lower() == browser.lower() and ua.mobile == mobile
        ]
        
        if not matching_agents:
            logger.warning(
                "No se encontró user agent para el navegador especificado",
                browser=browser,
                mobile=mobile
            )
            return None
        
        selected = random.choice(matching_agents)
        
        logger.debug(
            "User agent seleccionado por navegador",
            browser=selected.browser,
            platform=selected.platform,
            mobile=selected.mobile
        )
        
        return selected.agent
    
    def get_fresh_agent(self) -> str:
        """
        Obtener un user agent que no haya sido usado recientemente
        
        Returns:
            User agent string
        """
        # Si todos han sido usados, resetear
        if len(self.used_agents) >= len(self.user_agents):
            self.used_agents.clear()
            logger.debug("Reseteando lista de user agents usados")
        
        # Buscar agentes no usados
        unused_agents = [
            ua for ua in self.user_agents 
            if ua.agent not in self.used_agents
        ]
        
        if not unused_agents:
            # Fallback a aleatorio si no hay no usados
            return self.get_random_agent()
        
        selected = random.choice(unused_agents)
        self.used_agents.add(selected.agent)
        
        logger.debug(
            "User agent fresco seleccionado",
            browser=selected.browser,
            platform=selected.platform,
            used_count=len(self.used_agents)
        )
        
        return selected.agent
    
    def get_agent_info(self, agent: str) -> Optional[UserAgentInfo]:
        """
        Obtener información de un user agent
        
        Args:
            agent: User agent string
            
        Returns:
            Información del user agent o None si no se encuentra
        """
        for ua_info in self.user_agents:
            if ua_info.agent == agent:
                return ua_info
        return None
    
    def add_custom_agent(self, agent: str, browser: str, platform: str, mobile: bool = False):
        """
        Agregar un user agent personalizado
        
        Args:
            agent: User agent string
            browser: Tipo de navegador
            platform: Plataforma
            mobile: Si es móvil
        """
        custom_agent = UserAgentInfo(agent, browser, platform, mobile)
        self.user_agents.append(custom_agent)
        
        logger.info(
            "User agent personalizado agregado",
            browser=browser,
            platform=platform,
            mobile=mobile
        )
    
    def get_stats(self) -> dict:
        """
        Obtener estadísticas de los user agents
        
        Returns:
            Diccionario con estadísticas
        """
        total = len(self.user_agents)
        mobile_count = len([ua for ua in self.user_agents if ua.mobile])
        desktop_count = total - mobile_count
        
        browsers = {}
        platforms = {}
        
        for ua in self.user_agents:
            browsers[ua.browser] = browsers.get(ua.browser, 0) + 1
            platforms[ua.platform] = platforms.get(ua.platform, 0) + 1
        
        return {
            "total_agents": total,
            "mobile_agents": mobile_count,
            "desktop_agents": desktop_count,
            "used_agents": len(self.used_agents),
            "browsers": browsers,
            "platforms": platforms,
            "current_index": self.current_index
        }