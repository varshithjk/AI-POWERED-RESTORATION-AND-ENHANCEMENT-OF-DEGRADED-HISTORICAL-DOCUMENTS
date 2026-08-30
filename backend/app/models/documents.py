"""
MongoDB document models (not Pydantic API schemas).
These represent the actual stored documents in MongoDB.
"""
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any
from enum import Enum
from bson import ObjectId


class UserRole(str, Enum):
    USER = "USER"
    RESEARCHER = "RESEARCHER"
    ADMIN = "ADMIN"


class DocumentStatus(str, Enum):
    UPLOADED = "UPLOADED"
    VALIDATING = "VALIDATING"
    VALIDATED = "VALIDATED"
    PREPROCESSING = "PREPROCESSING"
    QUEUED = "QUEUED"
    PROCESSING = "PROCESSING"
    EVALUATING = "EVALUATING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class JobStatus(str, Enum):
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class ModelStatus(str, Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    TRAINING = "TRAINING"


class ExperimentStatus(str, Enum):
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


def now_utc() -> datetime:
    return datetime.now(timezone.utc)
