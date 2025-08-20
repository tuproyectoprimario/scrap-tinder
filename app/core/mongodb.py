"""Configuración y gestión de MongoDB para el sistema de scraping basado en tareas."""

import asyncio
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase, AsyncIOMotorCollection
from pymongo import IndexModel, ASCENDING, DESCENDING
from bson import ObjectId
import logging

from app.config import settings

logger = logging.getLogger(__name__)

# Cliente global de MongoDB
client: Optional[AsyncIOMotorClient] = None
database: Optional[AsyncIOMotorDatabase] = None

# Colecciones
tasks_collection: Optional[AsyncIOMotorCollection] = None
results_collection: Optional[AsyncIOMotorCollection] = None
extracted_data_collection: Optional[AsyncIOMotorCollection] = None


async def init_mongodb() -> None:
    """Inicializar conexión a MongoDB y crear índices."""
    global client, database, tasks_collection, results_collection, extracted_data_collection
    
    try:
        # Crear cliente de MongoDB
        mongodb_url = getattr(settings, "mongodb_url", "mongodb://localhost:27017")
        client = AsyncIOMotorClient(mongodb_url)
        
        # Verificar conexión
        await client.admin.command("ping")
        logger.info("✅ Conexión a MongoDB establecida")
        
        # Seleccionar base de datos
        db_name = getattr(settings, "mongodb_database", "scraping_tasks")
        database = client[db_name]
        
        # Configurar colecciones
        tasks_collection = database["tasks"]
        results_collection = database["results"]
        extracted_data_collection = database["extracted_data"]
        
        # Crear índices
        await create_indexes()
        
        logger.info(f"🚀 MongoDB inicializado - Base de datos: {db_name}")
        
    except Exception as e:
        logger.error(f"❌ Error inicializando MongoDB: {str(e)}")
        raise


async def close_mongodb() -> None:
    """Cerrar conexión a MongoDB."""
    global client
    
    if client:
        client.close()
        logger.info("🔒 Conexión a MongoDB cerrada")


async def create_indexes() -> None:
    """Crear índices para optimizar consultas."""
    try:
        # Índices para la colección de tareas
        task_indexes = [
            IndexModel([("status", ASCENDING)]),
            IndexModel([("created_at", DESCENDING)]),
            IndexModel([("updated_at", DESCENDING)]),
            IndexModel([("url", ASCENDING)]),
            IndexModel([("name", ASCENDING)]),
        ]
        await tasks_collection.create_indexes(task_indexes)
        
        # Índices para la colección de resultados
        result_indexes = [
            IndexModel([("task_id", ASCENDING)]),
            IndexModel([("created_at", DESCENDING)]),
            IndexModel([("status", ASCENDING)]),
        ]
        await results_collection.create_indexes(result_indexes)
        
        # Índices para la colección de datos extraídos
        extracted_indexes = [
            IndexModel([("task_id", ASCENDING)]),
            IndexModel([("url", ASCENDING)]),
            IndexModel([("data_type", ASCENDING)]),
            IndexModel([("extracted_at", DESCENDING)]),
        ]
        await extracted_data_collection.create_indexes(extracted_indexes)
        
        logger.info("📊 Índices de MongoDB creados correctamente")
        
    except Exception as e:
        logger.error(f"❌ Error creando índices: {str(e)}")
        raise


class TaskManager:
    """Gestor de tareas en MongoDB."""
    
    @staticmethod
    async def create_task(task_data: Dict[str, Any]) -> str:
        """Crear una nueva tarea."""
        try:
            task_doc = {
                **task_data,
                "created_at": datetime.now(timezone.utc),
                "updated_at": datetime.now(timezone.utc),
                "status": "pending"
            }
            
            result = await tasks_collection.insert_one(task_doc)
            task_id = str(result.inserted_id)
            
            logger.info(f"📝 Tarea creada: {task_id}")
            return task_id
            
        except Exception as e:
            logger.error(f"❌ Error creando tarea: {str(e)}")
            raise
    
    @staticmethod
    async def get_task(task_id: str) -> Optional[Dict[str, Any]]:
        """Obtener una tarea por ID."""
        try:
            task = await tasks_collection.find_one({"_id": ObjectId(task_id)})
            if task:
                task["id"] = str(task["_id"])
                del task["_id"]
            return task
            
        except Exception as e:
            logger.error(f"❌ Error obteniendo tarea {task_id}: {str(e)}")
            return None
    
    @staticmethod
    async def update_task_status(task_id: str, status: str, **kwargs) -> bool:
        """Actualizar el estado de una tarea."""
        try:
            update_data = {
                "status": status,
                "updated_at": datetime.now(timezone.utc),
                **kwargs
            }
            
            result = await tasks_collection.update_one(
                {"_id": ObjectId(task_id)},
                {"$set": update_data}
            )
            
            if result.modified_count > 0:
                logger.info(f"🔄 Tarea {task_id} actualizada: {status}")
                return True
            return False
            
        except Exception as e:
            logger.error(f"❌ Error actualizando tarea {task_id}: {str(e)}")
            return False
    
    @staticmethod
    async def list_tasks(
        status: Optional[str] = None,
        limit: int = 50,
        skip: int = 0,
        sort_by: str = "created_at",
        sort_order: int = -1
    ) -> List[Dict[str, Any]]:
        """Listar tareas con filtros opcionales."""
        try:
            query = {}
            if status:
                query["status"] = status
            
            cursor = tasks_collection.find(query).sort(sort_by, sort_order).skip(skip).limit(limit)
            tasks = []
            
            async for task in cursor:
                task["id"] = str(task["_id"])
                del task["_id"]
                tasks.append(task)
            
            return tasks
            
        except Exception as e:
            logger.error(f"❌ Error listando tareas: {str(e)}")
            return []
    
    @staticmethod
    async def delete_task(task_id: str) -> bool:
        """Eliminar una tarea."""
        try:
            result = await tasks_collection.delete_one({"_id": ObjectId(task_id)})
            
            if result.deleted_count > 0:
                # También eliminar resultados y datos extraídos relacionados
                await results_collection.delete_many({"task_id": task_id})
                await extracted_data_collection.delete_many({"task_id": task_id})
                
                logger.info(f"🗑️ Tarea {task_id} eliminada")
                return True
            return False
            
        except Exception as e:
            logger.error(f"❌ Error eliminando tarea {task_id}: {str(e)}")
            return False
    
    @staticmethod
    async def get_task_stats() -> Dict[str, Any]:
        """Obtener estadísticas de tareas."""
        try:
            pipeline = [
                {
                    "$group": {
                        "_id": "$status",
                        "count": {"$sum": 1}
                    }
                }
            ]
            
            stats = {"total_tasks": 0, "pending_tasks": 0, "running_tasks": 0, "completed_tasks": 0, "failed_tasks": 0}
            
            async for result in tasks_collection.aggregate(pipeline):
                status = result["_id"]
                count = result["count"]
                stats[f"{status}_tasks"] = count
                stats["total_tasks"] += count
            
            return stats
            
        except Exception as e:
            logger.error(f"❌ Error obteniendo estadísticas: {str(e)}")
            return {}


class ResultManager:
    """Gestor de resultados en MongoDB."""
    
    @staticmethod
    async def save_task_result(task_id: str, result_data: Dict[str, Any]) -> str:
        """Guardar resultado de una tarea."""
        try:
            result_doc = {
                "task_id": task_id,
                "result": result_data,
                "created_at": datetime.now(timezone.utc),
                "status": result_data.get("status", "completed")
            }
            
            result = await results_collection.insert_one(result_doc)
            result_id = str(result.inserted_id)
            
            logger.info(f"💾 Resultado guardado para tarea {task_id}: {result_id}")
            return result_id
            
        except Exception as e:
            logger.error(f"❌ Error guardando resultado para tarea {task_id}: {str(e)}")
            raise
    
    @staticmethod
    async def get_task_results(task_id: str) -> List[Dict[str, Any]]:
        """Obtener resultados de una tarea."""
        try:
            cursor = results_collection.find({"task_id": task_id}).sort("created_at", -1)
            results = []
            
            async for result in cursor:
                result["id"] = str(result["_id"])
                del result["_id"]
                results.append(result)
            
            return results
            
        except Exception as e:
            logger.error(f"❌ Error obteniendo resultados para tarea {task_id}: {str(e)}")
            return []
    
    @staticmethod
    async def save_extracted_data(
        task_id: str,
        url: str,
        data: Dict[str, Any],
        data_type: str = "general",
        description: Optional[str] = None
    ) -> str:
        """Guardar datos extraídos."""
        try:
            extracted_doc = {
                "task_id": task_id,
                "url": url,
                "data": data,
                "data_type": data_type,
                "description": description,
                "extracted_at": datetime.now(timezone.utc)
            }
            
            result = await extracted_data_collection.insert_one(extracted_doc)
            extracted_id = str(result.inserted_id)
            
            logger.info(f"📊 Datos extraídos guardados: {extracted_id}")
            return extracted_id
            
        except Exception as e:
            logger.error(f"❌ Error guardando datos extraídos: {str(e)}")
            raise
    
    @staticmethod
    async def get_extracted_data(
        task_id: Optional[str] = None,
        data_type: Optional[str] = None,
        limit: int = 50,
        skip: int = 0
    ) -> List[Dict[str, Any]]:
        """Obtener datos extraídos con filtros opcionales."""
        try:
            query = {}
            if task_id:
                query["task_id"] = task_id
            if data_type:
                query["data_type"] = data_type
            
            cursor = extracted_data_collection.find(query).sort("extracted_at", -1).skip(skip).limit(limit)
            extracted_data = []
            
            async for data in cursor:
                data["id"] = str(data["_id"])
                del data["_id"]
                extracted_data.append(data)
            
            return extracted_data
            
        except Exception as e:
            logger.error(f"❌ Error obteniendo datos extraídos: {str(e)}")
            return []
    
    @staticmethod
    async def get_extracted_data_filtered(
        task_id: Optional[str] = None,
        data_type: Optional[str] = None,
        url_filter: Optional[str] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
        limit: int = 50,
        skip: int = 0
    ) -> Dict[str, Any]:
        """Obtener datos extraídos con filtros avanzados y paginación."""
        try:
            query = {}
            if task_id:
                query["task_id"] = task_id
            if data_type:
                query["data_type"] = data_type
            if url_filter:
                query["url"] = {"$regex": url_filter, "$options": "i"}
            if date_from or date_to:
                date_query = {}
                if date_from:
                    date_query["$gte"] = date_from
                if date_to:
                    date_query["$lte"] = date_to
                query["extracted_at"] = date_query
            
            # Contar total de documentos
            total_count = await extracted_data_collection.count_documents(query)
            
            # Obtener datos paginados
            cursor = extracted_data_collection.find(query).sort("extracted_at", -1).skip(skip).limit(limit)
            extracted_data = []
            
            async for data in cursor:
                data["id"] = str(data["_id"])
                del data["_id"]
                extracted_data.append(data)
            
            return {
                "data": extracted_data,
                "total": total_count,
                "page": (skip // limit) + 1,
                "page_size": limit,
                "total_pages": (total_count + limit - 1) // limit
            }
            
        except Exception as e:
            logger.error(f"❌ Error obteniendo datos extraídos filtrados: {str(e)}")
            return {
                "data": [],
                "total": 0,
                "page": 1,
                "page_size": limit,
                "total_pages": 0
            }
    
    @staticmethod
    async def get_dashboard_stats() -> Dict[str, Any]:
        """Obtener estadísticas para el dashboard."""
        try:
            # Estadísticas de tareas
            task_stats = await TaskManager.get_task_stats()
            
            # Contar datos extraídos
            extracted_count = await extracted_data_collection.count_documents({})
            
            # Tareas por día (últimos 7 días)
            from datetime import timedelta
            seven_days_ago = datetime.now(timezone.utc) - timedelta(days=7)
            
            pipeline = [
                {
                    "$match": {
                        "created_at": {"$gte": seven_days_ago}
                    }
                },
                {
                    "$group": {
                        "_id": {
                            "$dateToString": {
                                "format": "%Y-%m-%d",
                                "date": "$created_at"
                            }
                        },
                        "count": {"$sum": 1}
                    }
                },
                {
                    "$sort": {"_id": 1}
                }
            ]
            
            tasks_by_day = []
            async for result in tasks_collection.aggregate(pipeline):
                tasks_by_day.append({
                    "date": result["_id"],
                    "count": result["count"]
                })
            
            return {
                **task_stats,
                "extracted_items": extracted_count,
                "tasks_by_day": tasks_by_day
            }
            
        except Exception as e:
            logger.error(f"❌ Error obteniendo estadísticas del dashboard: {str(e)}")
            return {}


# Instancias globales
task_manager = TaskManager()
result_manager = ResultManager()