"""Utilidades del sistema de scraping."""

from .user_agents import (
    get_random_user_agent,
    get_user_agents_by_browser,
    get_user_agents_by_platform,
    rotate_user_agent,
    is_mobile_user_agent,
    get_browser_from_user_agent,
    get_platform_from_user_agent,
    UserAgentRotator,
    USER_AGENTS,
    DESKTOP_USER_AGENTS,
    MOBILE_USER_AGENTS,
    CHROME_USER_AGENTS,
    FIREFOX_USER_AGENTS,
    SAFARI_USER_AGENTS,
)

__all__ = [
    "get_random_user_agent",
    "get_user_agents_by_browser", 
    "get_user_agents_by_platform",
    "rotate_user_agent",
    "is_mobile_user_agent",
    "get_browser_from_user_agent",
    "get_platform_from_user_agent",
    "UserAgentRotator",
    "USER_AGENTS",
    "DESKTOP_USER_AGENTS",
    "MOBILE_USER_AGENTS",
    "CHROME_USER_AGENTS",
    "FIREFOX_USER_AGENTS",
    "SAFARI_USER_AGENTS",
]