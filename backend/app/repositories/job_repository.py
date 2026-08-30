"""
Job repository — MongoDB operations for the processing_jobs collection.
"""
from typing import Optional, List
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase
from app.models.documents import JobStatus, now_utc


class JobRepository:
    def __init__(self, db: AsyncIOMotorDatabase):
        self.collection = db.processing_jobs

    async def create(
        self,
        document_id: str,
        user_id: str,
        model_name: str,
        model_version: str,
        preprocessing_config: dict,
    ) -> dict:
        doc = {
            "documentId": document_id,
            "userId": user_id,
            "modelName": model_name,
            "modelVersion": model_version,
            "status": JobStatus.PENDING.value,
            "progress": 0,
            "currentStage": "Queued",
            "preprocessingConfig": preprocessing_config,
            "device": None,
            "startedAt": None,
            "completedAt": None,
            "processingTime": None,
            "errorMessage": None,
            "createdAt": now_utc(),
            "updatedAt": now_utc(),
        }
        result = await self.collection.insert_one(doc)
        doc["_id"] = result.inserted_id
        return doc

    async def get_by_id(self, job_id: str) -> Optional[dict]:
        try:
            return await self.collection.find_one({"_id": ObjectId(job_id)})
        except Exception:
            return None

    async def get_by_document(self, document_id: str) -> List[dict]:
        cursor = self.collection.find({"documentId": document_id}).sort("createdAt", -1)
        return await cursor.to_list(length=50)

    async def get_by_user(self, user_id: str, skip: int = 0, limit: int = 20) -> List[dict]:
        cursor = (
            self.collection.find({"userId": user_id})
            .sort("createdAt", -1)
            .skip(skip)
            .limit(limit)
        )
        return await cursor.to_list(length=limit)

    async def update_progress(
        self,
        job_id: str,
        progress: int,
        current_stage: str,
        status: Optional[JobStatus] = None,
        device: Optional[str] = None,
    ) -> bool:
        update_fields = {
            "progress": progress,
            "currentStage": current_stage,
            "updatedAt": now_utc(),
        }
        if status:
            update_fields["status"] = status.value
        if device:
            update_fields["device"] = device
        result = await self.collection.update_one(
            {"_id": ObjectId(job_id)}, {"$set": update_fields}
        )
        return result.modified_count > 0

    async def mark_started(self, job_id: str, device: str) -> bool:
        result = await self.collection.update_one(
            {"_id": ObjectId(job_id)},
            {
                "$set": {
                    "status": JobStatus.PROCESSING.value,
                    "startedAt": now_utc(),
                    "device": device,
                    "updatedAt": now_utc(),
                }
            },
        )
        return result.modified_count > 0

    async def mark_completed(self, job_id: str, processing_time: float) -> bool:
        result = await self.collection.update_one(
            {"_id": ObjectId(job_id)},
            {
                "$set": {
                    "status": JobStatus.COMPLETED.value,
                    "progress": 100,
                    "currentStage": "Completed",
                    "completedAt": now_utc(),
                    "processingTime": processing_time,
                    "updatedAt": now_utc(),
                }
            },
        )
        return result.modified_count > 0

    async def mark_failed(self, job_id: str, error_message: str) -> bool:
        result = await self.collection.update_one(
            {"_id": ObjectId(job_id)},
            {
                "$set": {
                    "status": JobStatus.FAILED.value,
                    "currentStage": "Failed",
                    "errorMessage": error_message,
                    "completedAt": now_utc(),
                    "updatedAt": now_utc(),
                }
            },
        )
        return result.modified_count > 0

    async def count_by_status(self, status: JobStatus) -> int:
        return await self.collection.count_documents({"status": status.value})

    async def get_recent(self, limit: int = 10) -> List[dict]:
        cursor = self.collection.find({}).sort("createdAt", -1).limit(limit)
        return await cursor.to_list(length=limit)


class SyncJobRepository:
    """Synchronous job repository for use in Celery workers."""

    def __init__(self, db):
        self.collection = db.processing_jobs

    def update_progress(
        self,
        job_id: str,
        progress: int,
        current_stage: str,
        status: Optional[str] = None,
    ):
        update_fields = {
            "progress": progress,
            "currentStage": current_stage,
            "updatedAt": now_utc(),
        }
        if status:
            update_fields["status"] = status
        self.collection.update_one(
            {"_id": ObjectId(job_id)}, {"$set": update_fields}
        )

    def mark_started(self, job_id: str, device: str):
        self.collection.update_one(
            {"_id": ObjectId(job_id)},
            {
                "$set": {
                    "status": "PROCESSING",
                    "startedAt": now_utc(),
                    "device": device,
                    "updatedAt": now_utc(),
                }
            },
        )

    def mark_completed(self, job_id: str, processing_time: float):
        self.collection.update_one(
            {"_id": ObjectId(job_id)},
            {
                "$set": {
                    "status": "COMPLETED",
                    "progress": 100,
                    "currentStage": "Completed",
                    "completedAt": now_utc(),
                    "processingTime": processing_time,
                    "updatedAt": now_utc(),
                }
            },
        )

    def mark_failed(self, job_id: str, error_message: str):
        self.collection.update_one(
            {"_id": ObjectId(job_id)},
            {
                "$set": {
                    "status": "FAILED",
                    "currentStage": "Failed",
                    "errorMessage": error_message,
                    "completedAt": now_utc(),
                    "updatedAt": now_utc(),
                }
            },
        )
