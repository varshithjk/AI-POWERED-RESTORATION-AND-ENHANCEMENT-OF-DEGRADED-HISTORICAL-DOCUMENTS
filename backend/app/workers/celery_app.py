"""
Celery application configuration.
"""
import sys
from celery import Celery
from app.core.config import settings

celery_app = Celery(
    "historical_restoration",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=["app.workers.restoration_task"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,  # 1 task at a time (for GPU memory)
    task_time_limit=1800,  # 30 min max
    task_soft_time_limit=1500,
    broker_connection_retry_on_startup=True,  # suppress Celery 6.0 deprecation warning
    worker_pool="threads" if sys.platform == "darwin" else "prefork",
)

