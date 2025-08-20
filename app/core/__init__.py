"""
🎭 Core del Sistema de Scraping
Componentes centrales para MongoDB, motor de tareas y utilidades
"""

from .mongodb import init_mongodb, close_mongodb, TaskManager, ResultManager
from .task_engine import TaskEngine, TaskExecutor

__all__ = [
    "init_mongodb",
    "close_mongodb", 
    "TaskManager",
    "ResultManager",
    "TaskEngine",
    "TaskExecutor"
]