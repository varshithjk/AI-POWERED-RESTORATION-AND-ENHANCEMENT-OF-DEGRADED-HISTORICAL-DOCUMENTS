"""
Result repository — MongoDB operations for results, metrics, models, experiments.
"""
from typing import Optional, List, Dict, Any
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase
from app.models.documents import ModelStatus, ExperimentStatus, now_utc


class ResultRepository:
    def __init__(self, db: AsyncIOMotorDatabase):
        self.collection = db.results

    async def create(
        self,
        job_id: str,
        document_id: str,
        user_id: str,
        original_path: str,
        preprocessed_path: Optional[str],
        restored_path: str,
        model_name: str,
        model_version: str,
        input_width: int,
        input_height: int,
        output_width: int,
        output_height: int,
    ) -> dict:
        doc = {
            "jobId": job_id,
            "documentId": document_id,
            "userId": user_id,
            "originalPath": original_path,
            "preprocessedPath": preprocessed_path,
            "restoredPath": restored_path,
            "modelName": model_name,
            "modelVersion": model_version,
            "inputWidth": input_width,
            "inputHeight": input_height,
            "outputWidth": output_width,
            "outputHeight": output_height,
            "createdAt": now_utc(),
        }
        result = await self.collection.insert_one(doc)
        doc["_id"] = result.inserted_id
        return doc

    async def get_by_job(self, job_id: str) -> Optional[dict]:
        return await self.collection.find_one({"jobId": job_id})

    async def get_by_id(self, result_id: str) -> Optional[dict]:
        try:
            return await self.collection.find_one({"_id": ObjectId(result_id)})
        except Exception:
            return None

    async def get_by_document(self, document_id: str) -> List[dict]:
        cursor = self.collection.find({"documentId": document_id}).sort("createdAt", -1)
        return await cursor.to_list(length=10)


class MetricsRepository:
    def __init__(self, db: AsyncIOMotorDatabase):
        self.collection = db.metrics

    async def create(
        self,
        job_id: str,
        document_id: str,
        model_name: str,
        ground_truth_available: bool,
        accuracy: Optional[float] = None,
        precision: Optional[float] = None,
        recall: Optional[float] = None,
        f1_score: Optional[float] = None,
        psnr: Optional[float] = None,
        ssim: Optional[float] = None,
    ) -> dict:
        doc = {
            "jobId": job_id,
            "documentId": document_id,
            "modelName": model_name,
            "groundTruthAvailable": ground_truth_available,
            # Only store metrics when ground truth is available
            "accuracy": accuracy if ground_truth_available else None,
            "precision": precision if ground_truth_available else None,
            "recall": recall if ground_truth_available else None,
            "f1Score": f1_score if ground_truth_available else None,
            "psnr": psnr if ground_truth_available else None,
            "ssim": ssim if ground_truth_available else None,
            "createdAt": now_utc(),
        }
        result = await self.collection.insert_one(doc)
        doc["_id"] = result.inserted_id
        return doc

    async def get_by_job(self, job_id: str) -> Optional[dict]:
        return await self.collection.find_one({"jobId": job_id})


class ModelRegistryRepository:
    def __init__(self, db: AsyncIOMotorDatabase):
        self.collection = db.models

    async def create(self, model_data: dict) -> dict:
        model_data["createdAt"] = now_utc()
        model_data["updatedAt"] = now_utc()
        result = await self.collection.insert_one(model_data)
        model_data["_id"] = result.inserted_id
        return model_data

    async def get_all(self) -> List[dict]:
        cursor = self.collection.find({}).sort("createdAt", -1)
        return await cursor.to_list(length=50)

    async def get_by_id(self, model_id: str) -> Optional[dict]:
        try:
            return await self.collection.find_one({"_id": ObjectId(model_id)})
        except Exception:
            return None

    async def get_by_name_version(self, name: str, version: str) -> Optional[dict]:
        return await self.collection.find_one({"name": name, "version": version})

    async def update_status(self, model_id: str, status: ModelStatus) -> bool:
        result = await self.collection.update_one(
            {"_id": ObjectId(model_id)},
            {"$set": {"status": status.value, "updatedAt": now_utc()}},
        )
        return result.modified_count > 0

    async def upsert_model(self, name: str, version: str, data: dict) -> dict:
        data["updatedAt"] = now_utc()
        result = await self.collection.find_one_and_update(
            {"name": name, "version": version},
            {"$set": data, "$setOnInsert": {"createdAt": now_utc()}},
            upsert=True,
            return_document=True,
        )
        return result


class ExperimentRepository:
    def __init__(self, db: AsyncIOMotorDatabase):
        self.collection = db.experiments
        self.metrics_collection = None

    def _set_metrics_collection(self, db):
        self.metrics_collection = db.experiment_metrics

    async def create(self, experiment_data: dict) -> dict:
        experiment_data["createdAt"] = now_utc()
        experiment_data["updatedAt"] = now_utc()
        result = await self.collection.insert_one(experiment_data)
        experiment_data["_id"] = result.inserted_id
        return experiment_data

    async def get_by_id(self, exp_id: str) -> Optional[dict]:
        try:
            return await self.collection.find_one({"_id": ObjectId(exp_id)})
        except Exception:
            return None

    async def get_all(self, skip: int = 0, limit: int = 20) -> List[dict]:
        cursor = self.collection.find({}).sort("createdAt", -1).skip(skip).limit(limit)
        return await cursor.to_list(length=limit)

    async def update_status(
        self,
        exp_id: str,
        status: ExperimentStatus,
        checkpoint_path: Optional[str] = None,
    ) -> bool:
        update = {
            "status": status.value,
            "updatedAt": now_utc(),
        }
        if status == ExperimentStatus.COMPLETED:
            update["completedAt"] = now_utc()
        if checkpoint_path:
            update["checkpointPath"] = checkpoint_path
        result = await self.collection.update_one(
            {"_id": ObjectId(exp_id)}, {"$set": update}
        )
        return result.modified_count > 0


class ExperimentMetricsRepository:
    def __init__(self, db: AsyncIOMotorDatabase):
        self.collection = db.experiment_metrics

    async def create_batch(self, metrics_list: List[dict]) -> bool:
        if metrics_list:
            await self.collection.insert_many(metrics_list)
        return True

    async def get_by_experiment(self, exp_id: str) -> List[dict]:
        cursor = self.collection.find({"experimentId": exp_id}).sort("epoch", 1)
        return await cursor.to_list(length=500)


class AuditLogRepository:
    def __init__(self, db: AsyncIOMotorDatabase):
        self.collection = db.audit_logs

    async def log(
        self,
        user_id: str,
        action: str,
        resource: str,
        resource_id: Optional[str] = None,
        metadata: Optional[dict] = None,
    ):
        doc = {
            "userId": user_id,
            "action": action,
            "resource": resource,
            "resourceId": resource_id,
            "metadata": metadata or {},
            "timestamp": now_utc(),
        }
        await self.collection.insert_one(doc)
