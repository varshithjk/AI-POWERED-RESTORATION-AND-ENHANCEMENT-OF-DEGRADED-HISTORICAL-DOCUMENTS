"""
MongoDB connection management using Motor (async) and PyMongo (sync for workers).
"""
import logging
from typing import Optional
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import MongoClient, ASCENDING, DESCENDING
from pymongo.errors import ConnectionFailure
from app.core.config import settings

logger = logging.getLogger(__name__)

# Async client for FastAPI — starts as None, lazily initialized on first request
_async_client: Optional[AsyncIOMotorClient] = None
_async_db: Optional[AsyncIOMotorDatabase] = None

# Sync client for Celery workers — starts as None, lazily initialized
_sync_client: Optional[MongoClient] = None


def get_async_client() -> AsyncIOMotorClient:
    global _async_client
    if _async_client is None:
        _async_client = AsyncIOMotorClient(settings.MONGODB_URI)
    return _async_client


def get_async_db() -> AsyncIOMotorDatabase:
    global _async_db
    if _async_db is None:
        _async_db = get_async_client()[settings.MONGODB_DATABASE]
    return _async_db


def get_sync_db():
    """Get synchronous MongoDB database (for Celery workers)."""
    global _sync_client
    if _sync_client is None:
        _sync_client = MongoClient(settings.MONGODB_URI)
    return _sync_client[settings.MONGODB_DATABASE]


async def connect_to_mongodb():
    """Initialize MongoDB connection and create indexes."""
    logger.info("Connecting to MongoDB...")
    try:
        client = get_async_client()
        db = get_async_db()
        # Verify connection
        await client.admin.command("ping")
        logger.info("MongoDB connection successful.")
        await _create_indexes(db)
    except ConnectionFailure as e:
        logger.error(f"MongoDB connection failed: {e}")
        raise


async def close_mongodb_connection():
    """Close MongoDB connection."""
    global _async_client
    if _async_client:
        _async_client.close()
        _async_client = None
        logger.info("MongoDB connection closed.")


async def _create_indexes(db: AsyncIOMotorDatabase):
    """Create all required MongoDB indexes."""
    logger.info("Creating MongoDB indexes...")

    # users: unique email
    await db.users.create_index("email", unique=True)
    await db.users.create_index("createdAt")

    # documents
    await db.documents.create_index("userId")
    await db.documents.create_index("createdAt")
    await db.documents.create_index("status")
    await db.documents.create_index([("userId", ASCENDING), ("createdAt", DESCENDING)])

    # processing_jobs
    await db.processing_jobs.create_index("documentId")
    await db.processing_jobs.create_index("userId")
    await db.processing_jobs.create_index("status")
    await db.processing_jobs.create_index("createdAt")
    await db.processing_jobs.create_index(
        [("documentId", ASCENDING), ("status", ASCENDING)]
    )

    # results
    await db.results.create_index("jobId")
    await db.results.create_index("documentId")
    await db.results.create_index("userId")

    # metrics
    await db.metrics.create_index("jobId")
    await db.metrics.create_index("modelName")

    # experiments
    await db.experiments.create_index("modelName")
    await db.experiments.create_index("createdAt")

    # experiment_metrics
    await db.experiment_metrics.create_index("experimentId")

    # audit_logs
    await db.audit_logs.create_index("userId")
    await db.audit_logs.create_index("timestamp")

    logger.info("MongoDB indexes created.")
