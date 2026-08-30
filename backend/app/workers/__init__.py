"""Workers module init."""
from app.workers.celery_app import celery_app
from app.workers.restoration_task import restore_document_task

__all__ = ["celery_app", "restore_document_task"]
