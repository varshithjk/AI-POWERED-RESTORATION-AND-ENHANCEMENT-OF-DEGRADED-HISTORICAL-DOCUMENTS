"""
Real restoration Celery task.

This task:
1. Updates job progress in MongoDB at every stage
2. Loads and validates the original image
3. Runs the real preprocessing pipeline
4. Loads the actual PyTorch model from checkpoint
5. Runs real tiled inference
6. Saves preprocessed + restored images to storage
7. Computes real metrics (if ground truth provided)
8. Stores all results in MongoDB
9. Handles errors cleanly (marks job FAILED, cleans temp files)

NO FAKE DATA. NO FAKE PROGRESS. NO FAKE METRICS.
"""
import logging
import time
from pathlib import Path
from typing import Optional

from app.workers.celery_app import celery_app
from app.database.connection import get_sync_db
from app.repositories.job_repository import SyncJobRepository
from app.preprocessing.pipeline import preprocess_document
from app.ml.inference import run_inference, get_device_name
from app.evaluation.metrics import evaluate_restoration
from app.storage.file_manager import save_preprocessed, save_restored, delete_file_safely
from app.models.documents import JobStatus, DocumentStatus

logger = logging.getLogger(__name__)


def _update_document_status(db, document_id: str, status: str):
    """Update the document status in MongoDB."""
    from bson import ObjectId
    from datetime import datetime, timezone
    db.documents.update_one(
        {"_id": ObjectId(document_id)},
        {"$set": {"status": status, "updatedAt": datetime.now(timezone.utc)}},
    )


def _store_result(db, result_data: dict) -> str:
    """Store restoration result in MongoDB."""
    from datetime import datetime, timezone
    result_data["createdAt"] = datetime.now(timezone.utc)
    res = db.results.insert_one(result_data)
    return str(res.inserted_id)


def _store_metrics(db, metrics_data: dict):
    """Store metrics in MongoDB."""
    from datetime import datetime, timezone
    metrics_data["createdAt"] = datetime.now(timezone.utc)
    db.metrics.insert_one(metrics_data)


@celery_app.task(bind=True, name="restoration.restore_document")
def restore_document_task(
    self,
    job_id: str,
    document_id: str,
    user_id: str,
    model_name: str,
    model_version: str,
    original_path: str,
    preprocessing_config: dict,
    ground_truth_path: Optional[str] = None,
):
    """
    Main Celery task for real document restoration.
    All steps produce real outputs — no fake data.
    """
    db = get_sync_db()
    job_repo = SyncJobRepository(db)
    temp_files = []

    try:
        # ── Stage 1: Start ─────────────────────────────────────────────────
        device_name = get_device_name()
        job_repo.mark_started(job_id, device_name)
        job_repo.update_progress(job_id, 10, "Validating document", "PROCESSING")
        _update_document_status(db, document_id, DocumentStatus.PREPROCESSING.value)

        # ── Stage 2: Preprocessing ─────────────────────────────────────────
        job_repo.update_progress(job_id, 25, "Preprocessing image")

        preprocess_result = preprocess_document(
            image_path=original_path,
            grayscale=preprocessing_config.get("grayscale", True),
            noise_reduction=preprocessing_config.get("noiseReduction", True),
            noise_method=preprocessing_config.get("noiseMethod", "median"),
            noise_strength=preprocessing_config.get("noiseStrength", 3),
            background_correction=preprocessing_config.get("backgroundCorrection", True),
            contrast_enhancement=preprocessing_config.get("contrastEnhancement", True),
            clahe_clip_limit=preprocessing_config.get("claheClipLimit", 2.0),
            clahe_tile_grid_size=preprocessing_config.get("claheTileGridSize", 8),
            normalization=preprocessing_config.get("normalization", True),
        )

        # Save preprocessed image
        preprocessed_path = save_preprocessed(
            preprocess_result.preprocessed,
            Path(original_path).name,
        )
        temp_files.append(preprocessed_path)

        orig_h, orig_w = preprocess_result.original_size

        # ── Stage 3: Load Model ────────────────────────────────────────────
        job_repo.update_progress(job_id, 45, f"Loading {model_name.upper()} model")
        _update_document_status(db, document_id, DocumentStatus.PROCESSING.value)

        # ── Stage 4: AI Inference ──────────────────────────────────────────
        job_repo.update_progress(job_id, 65, f"AI inference ({model_name.upper()})")

        tile_size = preprocessing_config.get("tileSize", 512)
        overlap = preprocessing_config.get("tileOverlap", 64)
        batch_size = preprocessing_config.get("batchSize", 4)
        seed = preprocessing_config.get("seed", 42)
        clarity_enhancement = preprocessing_config.get("clarityEnhancement", True)

        restored_image, actual_device, inference_time = run_inference(
            preprocessed_image=preprocess_result.preprocessed,
            model_name=model_name,
            tile_size=tile_size,
            overlap=overlap,
            batch_size=batch_size,
            seed=seed,
            clarity_enhancement=clarity_enhancement,
        )

        # Update device info in job and move to post-processing stage
        job_repo.update_progress(job_id, 80, "Post-processing & saving output")

        # ── Stage 5: Post-processing & Save ───────────────────────────────
        restored_path = save_restored(restored_image, model_name, job_id)

        out_h, out_w = restored_image.shape[:2]

        # ── Stage 6: Evaluation ────────────────────────────────────────────
        job_repo.update_progress(
            job_id, 95, "Evaluating quality"
        )
        _update_document_status(db, document_id, DocumentStatus.EVALUATING.value)

        metrics = evaluate_restoration(
            restored_path=restored_path,
            ground_truth_path=ground_truth_path,
            model_name=model_name,
        )

        # ── Stage 7: Store Results in MongoDB ─────────────────────────────
        result_data = {
            "jobId": job_id,
            "documentId": document_id,
            "userId": user_id,
            "originalPath": original_path,
            "preprocessedPath": preprocessed_path,
            "restoredPath": restored_path,
            "modelName": model_name,
            "modelVersion": model_version,
            "inputWidth": orig_w,
            "inputHeight": orig_h,
            "outputWidth": out_w,
            "outputHeight": out_h,
        }
        _store_result(db, result_data)

        metrics_data = {
            "jobId": job_id,
            "documentId": document_id,
            "modelName": model_name,
            **metrics,
        }
        _store_metrics(db, metrics_data)

        # ── Stage 8: Complete ──────────────────────────────────────────────
        total_time = inference_time  # processing time in seconds
        job_repo.mark_completed(job_id, total_time)
        _update_document_status(db, document_id, DocumentStatus.COMPLETED.value)

        logger.info(
            f"Restoration complete: job={job_id}, model={model_name}, "
            f"device={actual_device}, time={total_time:.2f}s"
        )

        return {
            "status": "COMPLETED",
            "jobId": job_id,
            "modelName": model_name,
            "device": actual_device,
            "processingTime": total_time,
        }

    except FileNotFoundError as e:
        error_msg = str(e)
        logger.error(f"Model checkpoint missing for job {job_id}: {error_msg}")
        job_repo.mark_failed(job_id, error_msg)
        _update_document_status(db, document_id, DocumentStatus.FAILED.value)
        # Clean temp files (but NEVER originals)
        for f in temp_files:
            delete_file_safely(f)
        raise

    except Exception as e:
        error_msg = f"{type(e).__name__}: {str(e)}"
        logger.error(f"Restoration failed for job {job_id}: {error_msg}", exc_info=True)
        job_repo.mark_failed(job_id, error_msg)
        _update_document_status(db, document_id, DocumentStatus.FAILED.value)
        for f in temp_files:
            delete_file_safely(f)
        raise
