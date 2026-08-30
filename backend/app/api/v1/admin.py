"""
Admin, Models, and Experiments API routes.
GET  /api/admin/statistics
GET  /api/models
GET  /api/models/{id}
PUT  /api/models/{id}
POST /api/experiments
GET  /api/experiments
GET  /api/experiments/{id}
GET  /api/experiments/{id}/metrics
"""
import logging
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.api.dependencies import get_db, get_current_user, require_admin, require_researcher_or_admin
from app.repositories.result_repository import (
    ModelRegistryRepository,
    ExperimentRepository,
    ExperimentMetricsRepository,
    AuditLogRepository,
)
from app.repositories.job_repository import JobRepository
from app.schemas.api import (
    AdminStatisticsResponse,
    ModelRegistryResponse,
    ModelUpdateRequest,
    ExperimentCreateRequest,
    ExperimentResponse,
    ExperimentMetricResponse,
    MessageResponse,
)
from app.models.documents import ModelStatus, ExperimentStatus

logger = logging.getLogger(__name__)

admin_router = APIRouter(prefix="/api/admin", tags=["Admin"])
models_router = APIRouter(prefix="/api/models", tags=["Models"])
experiments_router = APIRouter(prefix="/api/experiments", tags=["Experiments"])


# ─── Admin ────────────────────────────────────────────────────────────────────

@admin_router.get("/statistics", response_model=AdminStatisticsResponse)
async def get_statistics(
    db: AsyncIOMotorDatabase = Depends(get_db),
    current_user: dict = Depends(require_admin),
):
    """
    Get platform statistics using MongoDB aggregation pipelines.
    Real-time data from actual MongoDB — no hardcoded values.
    """
    # Use aggregation for efficiency
    pipeline_user_count = [{"$count": "total"}]
    user_result = await db.users.aggregate(pipeline_user_count).to_list(1)
    total_users = user_result[0]["total"] if user_result else 0

    pipeline_docs = [{"$count": "total"}]
    docs_result = await db.documents.aggregate(pipeline_docs).to_list(1)
    total_docs = docs_result[0]["total"] if docs_result else 0

    pipeline_jobs = [
        {
            "$group": {
                "_id": "$status",
                "count": {"$sum": 1},
                "avgTime": {"$avg": "$processingTime"},
            }
        }
    ]
    job_stats = await db.processing_jobs.aggregate(pipeline_jobs).to_list(20)
    status_map = {s["_id"]: s for s in job_stats}
    completed_jobs = status_map.get("COMPLETED", {}).get("count", 0)
    failed_jobs = status_map.get("FAILED", {}).get("count", 0)
    processing_jobs = status_map.get("PROCESSING", {}).get("count", 0)
    avg_time = status_map.get("COMPLETED", {}).get("avgTime")

    # Model usage aggregation
    pipeline_model_usage = [
        {"$match": {"status": "COMPLETED"}},
        {"$group": {"_id": "$modelName", "count": {"$sum": 1}}},
    ]
    model_usage_raw = await db.processing_jobs.aggregate(pipeline_model_usage).to_list(10)
    model_usage = {m["_id"]: m["count"] for m in model_usage_raw}

    # Recent jobs
    recent_cursor = db.processing_jobs.find({}).sort("createdAt", -1).limit(10)
    recent_raw = await recent_cursor.to_list(10)
    recent_jobs = []
    for j in recent_raw:
        recent_jobs.append({
            "jobId": str(j["_id"]),
            "modelName": j.get("modelName"),
            "status": j.get("status"),
            "progress": j.get("progress", 0),
            "createdAt": j.get("createdAt").isoformat() if j.get("createdAt") else None,
        })

    return AdminStatisticsResponse(
        totalUsers=total_users,
        totalDocuments=total_docs,
        completedJobs=completed_jobs,
        failedJobs=failed_jobs,
        processingJobs=processing_jobs,
        avgProcessingTime=round(avg_time, 2) if avg_time else None,
        modelUsage=model_usage,
        recentJobs=recent_jobs,
    )


# ─── Models ───────────────────────────────────────────────────────────────────

def _model_to_response(m: dict) -> ModelRegistryResponse:
    return ModelRegistryResponse(
        id=str(m["_id"]),
        name=m["name"],
        version=m["version"],
        description=m.get("description", ""),
        status=m.get("status", ModelStatus.INACTIVE.value),
        checkpointPath=m.get("checkpointPath"),
        dataset=m.get("dataset"),
        trainingSplit=m.get("trainingSplit"),
        epochs=m.get("epochs"),
        batchSize=m.get("batchSize"),
        metrics=m.get("metrics"),
        createdAt=m["createdAt"],
        updatedAt=m["updatedAt"],
    )


@models_router.get("", response_model=List[ModelRegistryResponse])
async def list_models(
    db: AsyncIOMotorDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """List all registered models."""
    repo = ModelRegistryRepository(db)
    models = await repo.get_all()
    return [_model_to_response(m) for m in models]


@models_router.get("/{model_id}", response_model=ModelRegistryResponse)
async def get_model(
    model_id: str,
    db: AsyncIOMotorDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Get a specific model by ID."""
    repo = ModelRegistryRepository(db)
    model = await repo.get_by_id(model_id)
    if not model:
        raise HTTPException(status_code=404, detail="Model not found")
    return _model_to_response(model)


@models_router.put("/{model_id}", response_model=ModelRegistryResponse)
async def update_model(
    model_id: str,
    body: ModelUpdateRequest,
    db: AsyncIOMotorDatabase = Depends(get_db),
    current_user: dict = Depends(require_admin),
):
    """Update model status (activate/deactivate). Admin only."""
    repo = ModelRegistryRepository(db)
    model = await repo.get_by_id(model_id)
    if not model:
        raise HTTPException(status_code=404, detail="Model not found")

    if body.status:
        await repo.update_status(model_id, body.status)

    await AuditLogRepository(db).log(
        user_id=str(current_user["_id"]),
        action="MODEL_UPDATE",
        resource="models",
        resource_id=model_id,
        metadata={"status": body.status.value if body.status else None},
    )

    model = await repo.get_by_id(model_id)
    return _model_to_response(model)


# ─── Experiments ──────────────────────────────────────────────────────────────

def _exp_to_response(e: dict) -> ExperimentResponse:
    return ExperimentResponse(
        id=str(e["_id"]),
        name=e["name"],
        modelName=e["modelName"],
        modelVersion=e.get("modelVersion", "1.0"),
        dataset=e["dataset"],
        status=e.get("status", ExperimentStatus.RUNNING.value),
        trainSplit=e.get("trainSplit", 0.7),
        testSplit=e.get("testSplit", 0.3),
        batchSize=e.get("batchSize", 16),
        epochs=e.get("epochs", 20),
        learningRate=e.get("learningRate", 0.001),
        optimizer=e.get("optimizer", "adam"),
        lossFunction=e.get("lossFunction", "l1"),
        createdAt=e["createdAt"],
        completedAt=e.get("completedAt"),
    )


@experiments_router.post("", response_model=ExperimentResponse, status_code=201)
async def create_experiment(
    body: ExperimentCreateRequest,
    db: AsyncIOMotorDatabase = Depends(get_db),
    current_user: dict = Depends(require_researcher_or_admin),
):
    """Create a new training experiment record."""
    repo = ExperimentRepository(db)
    exp_data = body.model_dump()
    exp_data["status"] = ExperimentStatus.RUNNING.value
    exp_data["userId"] = str(current_user["_id"])
    exp = await repo.create(exp_data)
    return _exp_to_response(exp)


@experiments_router.get("", response_model=List[ExperimentResponse])
async def list_experiments(
    db: AsyncIOMotorDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """List all experiments."""
    repo = ExperimentRepository(db)
    exps = await repo.get_all()
    return [_exp_to_response(e) for e in exps]


@experiments_router.get("/{exp_id}", response_model=ExperimentResponse)
async def get_experiment(
    exp_id: str,
    db: AsyncIOMotorDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Get a specific experiment."""
    repo = ExperimentRepository(db)
    exp = await repo.get_by_id(exp_id)
    if not exp:
        raise HTTPException(status_code=404, detail="Experiment not found")
    return _exp_to_response(exp)


@experiments_router.get("/{exp_id}/metrics", response_model=List[ExperimentMetricResponse])
async def get_experiment_metrics(
    exp_id: str,
    db: AsyncIOMotorDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Get per-epoch metrics for an experiment."""
    repo = ExperimentMetricsRepository(db)
    metrics = await repo.get_by_experiment(exp_id)
    result = []
    for m in metrics:
        result.append(ExperimentMetricResponse(
            id=str(m["_id"]),
            experimentId=m["experimentId"],
            epoch=m["epoch"],
            trainingLoss=m["trainingLoss"],
            validationLoss=m["validationLoss"],
            accuracy=m.get("accuracy"),
            precision=m.get("precision"),
            recall=m.get("recall"),
            f1Score=m.get("f1Score"),
            psnr=m.get("psnr"),
            ssim=m.get("ssim"),
            createdAt=m["createdAt"],
        ))
    return result
