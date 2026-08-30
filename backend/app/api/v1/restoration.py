"""
Restoration API routes.
POST /api/restoration           — Start restoration job
POST /api/restoration/compare  — Compare all models
GET  /api/restoration/{jobId}  — Get job info
GET  /api/restoration/{jobId}/status  — Poll job status
GET  /api/restoration/{jobId}/result  — Get result
GET  /api/restoration/{jobId}/download — Download as ZIP
"""
import io
import json
import logging
import zipfile
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Query
from fastapi.responses import FileResponse, StreamingResponse
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.api.dependencies import get_db, get_current_user
from app.repositories.document_repository import DocumentRepository
from app.repositories.job_repository import JobRepository
from app.repositories.result_repository import ResultRepository, MetricsRepository, AuditLogRepository
from typing import Optional, Tuple
from app.schemas.api import (
    RestorationRequest,
    JobStatusResponse,
    ResultResponse,
    MetricsResponse,
    OCRResponse,
    ReconstructionResponse,
    MessageResponse,
)
from app.storage.file_manager import get_file_url, get_absolute_path
from app.models.documents import JobStatus, DocumentStatus

router = APIRouter(prefix="/api/restoration", tags=["Restoration"])
logger = logging.getLogger(__name__)


def _job_to_status(job: dict) -> JobStatusResponse:
    return JobStatusResponse(
        jobId=str(job["_id"]),
        documentId=job["documentId"],
        modelName=job["modelName"],
        status=job["status"],
        progress=job.get("progress", 0),
        currentStage=job.get("currentStage", ""),
        device=job.get("device"),
        errorMessage=job.get("errorMessage"),
        startedAt=job.get("startedAt"),
        completedAt=job.get("completedAt"),
        processingTime=job.get("processingTime"),
        createdAt=job["createdAt"],
    )


def _result_to_response(result: dict) -> ResultResponse:
    return ResultResponse(
        id=str(result["_id"]),
        jobId=result["jobId"],
        documentId=result["documentId"],
        userId=result["userId"],
        modelName=result["modelName"],
        modelVersion=result["modelVersion"],
        inputWidth=result["inputWidth"],
        inputHeight=result["inputHeight"],
        outputWidth=result["outputWidth"],
        outputHeight=result["outputHeight"],
        originalUrl=get_file_url(result["originalPath"]),
        preprocessedUrl=get_file_url(result["preprocessedPath"]) if result.get("preprocessedPath") else None,
        restoredUrl=get_file_url(result["restoredPath"]),
        reconstructedUrl=get_file_url(result["reconstructedPath"]) if result.get("reconstructedPath") else None,
        createdAt=result["createdAt"],
    )


async def _dispatch_restoration(
    document_id: str,
    user_id: str,
    model_name: str,
    model_version: str,
    original_path: str,
    preprocessing_config: dict,
    db: AsyncIOMotorDatabase,
    ground_truth_path: Optional[str] = None,
) -> dict:
    """Create a job in MongoDB and dispatch to Celery worker."""
    from app.workers.restoration_task import restore_document_task

    job_repo = JobRepository(db)
    doc_repo = DocumentRepository(db)

    # Create job record in MongoDB
    job = await job_repo.create(
        document_id=document_id,
        user_id=user_id,
        model_name=model_name,
        model_version=model_version,
        preprocessing_config=preprocessing_config,
    )
    job_id = str(job["_id"])

    # Update document status
    await doc_repo.update_status(document_id, DocumentStatus.QUEUED)

    # Dispatch to Celery worker
    restore_document_task.delay(
        job_id=job_id,
        document_id=document_id,
        user_id=user_id,
        model_name=model_name,
        model_version=model_version,
        original_path=original_path,
        preprocessing_config=preprocessing_config,
        ground_truth_path=ground_truth_path,
    )

    return job


@router.post("", response_model=JobStatusResponse, status_code=202)
async def start_restoration(
    body: RestorationRequest,
    db: AsyncIOMotorDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """
    Start an AI restoration job for a document.
    Returns immediately with job ID. Poll /status for progress.
    """
    if body.model == "compare_all":
        raise HTTPException(
            status_code=400,
            detail="Use POST /api/restoration/compare for multi-model comparison",
        )

    doc_repo = DocumentRepository(db)
    doc = await doc_repo.get_by_id(body.documentId, user_id=str(current_user["_id"]))
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    # Resolve ground truth path if provided
    gt_path = None
    if body.groundTruthDocumentId:
        gt_doc = await doc_repo.get_by_id(body.groundTruthDocumentId)
        if gt_doc:
            gt_path = gt_doc["originalPath"]

    job = await _dispatch_restoration(
        document_id=body.documentId,
        user_id=str(current_user["_id"]),
        model_name=body.model,
        model_version="1.0",
        original_path=doc["originalPath"],
        preprocessing_config=body.preprocessing.model_dump(),
        db=db,
        ground_truth_path=gt_path,
    )

    await AuditLogRepository(db).log(
        user_id=str(current_user["_id"]),
        action="RESTORATION_STARTED",
        resource="jobs",
        resource_id=str(job["_id"]),
        metadata={"model": body.model, "documentId": body.documentId},
    )

    return _job_to_status(job)


@router.post("/compare", response_model=list)
async def compare_all_models(
    body: RestorationRequest,
    db: AsyncIOMotorDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """
    Run restoration independently with R-Net, U-Net, and S-Net.
    Each model produces a SEPARATE, INDEPENDENT output.
    Not the same output renamed three times.
    """
    doc_repo = DocumentRepository(db)
    doc = await doc_repo.get_by_id(body.documentId, user_id=str(current_user["_id"]))
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    jobs = []
    for model_name in ["rnet", "unet", "snet"]:
        job = await _dispatch_restoration(
            document_id=body.documentId,
            user_id=str(current_user["_id"]),
            model_name=model_name,
            model_version="1.0",
            original_path=doc["originalPath"],
            preprocessing_config=body.preprocessing.model_dump(),
            db=db,
        )
        jobs.append(_job_to_status(job))

    return jobs


@router.get("/{job_id}", response_model=JobStatusResponse)
async def get_job(
    job_id: str,
    db: AsyncIOMotorDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Get job information by ID."""
    job = await JobRepository(db).get_by_id(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job["userId"] != str(current_user["_id"]) and current_user["role"] != "ADMIN":
        raise HTTPException(status_code=403, detail="Access denied")
    return _job_to_status(job)


@router.get("/{job_id}/status", response_model=JobStatusResponse)
async def get_job_status(
    job_id: str,
    db: AsyncIOMotorDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Poll actual job status from MongoDB. No fake progress."""
    return await get_job(job_id, db, current_user)


async def _resolve_result_and_job(identifier: str, db: AsyncIOMotorDatabase) -> Tuple[Optional[dict], Optional[dict]]:
    """Resolve job and result by jobId, resultId, or documentId."""
    job_repo = JobRepository(db)
    result_repo = ResultRepository(db)

    # 1. Try as jobId
    job = await job_repo.get_by_id(identifier)
    result = await result_repo.get_by_job(identifier) if job else None

    # 2. Try as result _id
    if not result:
        result = await result_repo.get_by_id(identifier)
        if result and not job:
            job = await job_repo.get_by_id(result.get("jobId", ""))

    # 3. Try as documentId
    if not result:
        results = await result_repo.get_by_document(identifier)
        if results:
            result = results[0]
            if not job:
                job = await job_repo.get_by_id(result.get("jobId", ""))

    return job, result


@router.get("/{job_id}/result", response_model=ResultResponse)
async def get_job_result(
    job_id: str,
    db: AsyncIOMotorDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Get the restoration result for a completed job or document."""
    job, result = await _resolve_result_and_job(job_id, db)
    if not result:
        raise HTTPException(status_code=404, detail="Result not found")

    return _result_to_response(result)


@router.get("/{job_id}/metrics", response_model=MetricsResponse)
async def get_job_metrics(
    job_id: str,
    db: AsyncIOMotorDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Get quality metrics for a completed job or document."""
    job, result = await _resolve_result_and_job(job_id, db)
    target_job_id = job_id
    if result and "jobId" in result:
        target_job_id = result["jobId"]

    metrics = await MetricsRepository(db).get_by_job(target_job_id)
    if not metrics and result:
        metrics = await MetricsRepository(db).get_by_job(result.get("jobId", ""))

    if not metrics:
        raise HTTPException(status_code=404, detail="Metrics not found")

    return MetricsResponse(
        id=str(metrics["_id"]),
        jobId=metrics["jobId"],
        documentId=metrics["documentId"],
        modelName=metrics["modelName"],
        groundTruthAvailable=metrics["groundTruthAvailable"],
        accuracy=metrics.get("accuracy"),
        precision=metrics.get("precision"),
        recall=metrics.get("recall"),
        f1Score=metrics.get("f1Score"),
        psnr=metrics.get("psnr"),
        ssim=metrics.get("ssim"),
        createdAt=metrics["createdAt"],
    )


@router.get("/{job_id}/download")
async def download_result(
    job_id: str,
    file_type: str = Query("restored", enum=["original", "preprocessed", "restored", "all"]),
    db: AsyncIOMotorDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Download restoration output files or ZIP archive."""
    job, result = await _resolve_result_and_job(job_id, db)
    if not result:
        raise HTTPException(status_code=404, detail="Result not found")

    target_job_id = job.get("_id") if job else result.get("jobId", job_id)
    metrics = await MetricsRepository(db).get_by_job(str(target_job_id))

    if file_type == "all":
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for ftype, path_key in [
                ("original", "originalPath"),
                ("preprocessed", "preprocessedPath"),
                ("restored", "restoredPath"),
            ]:
                path = result.get(path_key)
                if path and Path(path).exists():
                    ext = Path(path).suffix
                    zf.write(path, f"{ftype}{ext}")

            metrics_export = {
                "jobId": str(target_job_id),
                "documentId": result["documentId"],
                "modelName": result["modelName"],
                "modelVersion": result["modelVersion"],
                "preprocessingConfig": job.get("preprocessingConfig", {}) if job else {},
                "device": job.get("device") if job else None,
                "processingTime": job.get("processingTime") if job else None,
                "completedAt": job.get("completedAt").isoformat() if job and job.get("completedAt") else None,
                "metrics": {
                    "groundTruthAvailable": metrics.get("groundTruthAvailable", False) if metrics else False,
                    "accuracy": metrics.get("accuracy") if metrics else None,
                    "precision": metrics.get("precision") if metrics else None,
                    "recall": metrics.get("recall") if metrics else None,
                    "f1Score": metrics.get("f1Score") if metrics else None,
                    "psnr": metrics.get("psnr") if metrics else None,
                    "ssim": metrics.get("ssim") if metrics else None,
                } if metrics else {"groundTruthAvailable": False},
            }
            zf.writestr("restoration_result.json", json.dumps(metrics_export, indent=2))

        buf.seek(0)
        await AuditLogRepository(db).log(
            user_id=str(current_user["_id"]),
            action="DOWNLOAD",
            resource="results",
            resource_id=str(result["_id"]),
        )
        return StreamingResponse(
            buf,
            media_type="application/zip",
            headers={"Content-Disposition": f"attachment; filename=restoration_{target_job_id}.zip"},
        )

    path_keys = {
        "original": "originalPath",
        "preprocessed": "preprocessedPath",
        "restored": "restoredPath",
        "reconstructed": "reconstructedPath",
    }
    path = result.get(path_keys.get(file_type, "restoredPath"))
    if not path or not Path(path).exists():
        raise HTTPException(status_code=404, detail=f"{file_type} file not found")

    return FileResponse(
        path=path,
        filename=Path(path).name,
        media_type="image/png",
    )


@router.post("/{job_id}/ocr", response_model=OCRResponse)
@router.get("/{job_id}/ocr", response_model=OCRResponse)
async def extract_text_from_restored_job(
    job_id: str,
    lang: str = Query("eng", description="OCR language code"),
    api_key: Optional[str] = Query(None, description="Optional Gemini API key for Vision AI"),
    engine: str = Query("auto", enum=["auto", "vision_ai", "tesseract"]),
    refresh: bool = Query(False, description="Force re-run of transcription"),
    db: AsyncIOMotorDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Extract text from the restored document using Google Vision AI or local Tesseract OCR."""
    from app.ocr.extractor import extract_text_from_document
    from app.ocr.vision_ai import transcribe_with_vision_ai

    job, result = await _resolve_result_and_job(job_id, db)
    if not result:
        raise HTTPException(status_code=404, detail="Restoration result not found")

    # Fast Instant Response if OCR is already cached in database
    if not refresh and result.get("ocrText"):
        cached_text = result.get("ocrText", "")
        lines = [l.strip() for l in cached_text.splitlines() if l.strip()]
        return OCRResponse(
            text=cached_text,
            confidence=float(result.get("ocrConfidence", 95.0)),
            engine=result.get("ocrEngine", "Google Gemini Vision AI"),
            summary=result.get("ocrSummary"),
            detectedLanguage=result.get("ocrLanguage", "English"),
            documentType=result.get("ocrDocumentType"),
            historicalEra=result.get("ocrEra"),
            lines=lines,
            wordCount=len(cached_text.split()),
            characterCount=len(cached_text),
            lineCount=len(lines),
            status="success",
        )

    restored_path = result.get("restoredPath")
    if not restored_path or not Path(restored_path).exists():
        raise HTTPException(status_code=404, detail="Restored image file not found")

    original_path = result.get("originalPath")

    # 1. Try Vision AI if requested or in auto mode with key available
    if engine in ["auto", "vision_ai"]:
        vision_res = transcribe_with_vision_ai(
            image_path=restored_path,
            api_key=api_key,
        )
        if vision_res.get("available") and vision_res.get("status") == "success" and vision_res.get("text"):
            await db.results.update_one(
                {"_id": result["_id"]},
                {"$set": {
                    "ocrText": vision_res.get("text", ""),
                    "ocrEngine": vision_res.get("engine", "Google Gemini Vision AI"),
                    "ocrConfidence": vision_res.get("confidence", 95.0),
                    "ocrSummary": vision_res.get("summary", ""),
                    "ocrLanguage": vision_res.get("detectedLanguage", ""),
                    "ocrDocumentType": vision_res.get("documentType", ""),
                    "ocrEra": vision_res.get("historicalEra", ""),
                }}
            )
            return OCRResponse(**vision_res)

    # 2. Fallback to Local Multi-Pass Tesseract OCR Engine
    try:
        ocr_data = extract_text_from_document(
            image_path=restored_path,
            original_path=original_path,
            lang=lang,
        )
        await db.results.update_one(
            {"_id": result["_id"]},
            {"$set": {
                "ocrText": ocr_data.get("text", ""),
                "ocrEngine": "Tesseract OCR",
                "ocrConfidence": ocr_data.get("confidence", 0.0)
            }}
        )
        return OCRResponse(**ocr_data)
    except Exception as e:
        logger.error(f"OCR extraction failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Text extraction failed: {str(e)}")


@router.get("/{job_id}/ocr/download")
async def download_ocr_text(
    job_id: str,
    format: str = Query("txt", enum=["txt", "json"]),
    db: AsyncIOMotorDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Download the extracted OCR text as TXT or JSON."""
    from app.ocr.extractor import extract_text_from_document

    job, result = await _resolve_result_and_job(job_id, db)
    if not result:
        raise HTTPException(status_code=404, detail="Restoration result not found")

    restored_path = result.get("restoredPath")
    if not restored_path or not Path(restored_path).exists():
        raise HTTPException(status_code=404, detail="Restored image file not found")

    original_path = result.get("originalPath")
    ocr_data = extract_text_from_document(
        image_path=restored_path,
        original_path=original_path,
    )
    filename_base = f"extracted_text_{result.get('modelName', 'restored')}_{job_id[:8]}"

    if format == "json":
        content = json.dumps(ocr_data, indent=2)
        return StreamingResponse(
            io.BytesIO(content.encode("utf-8")),
            media_type="application/json",
            headers={"Content-Disposition": f"attachment; filename={filename_base}.json"}
        )
    else:
        text_content = ocr_data.get("text", "")
        return StreamingResponse(
            io.BytesIO(text_content.encode("utf-8")),
            media_type="text/plain; charset=utf-8",
            headers={"Content-Disposition": f"attachment; filename={filename_base}.txt"}
        )


@router.post("/{job_id}/reconstruct", response_model=ReconstructionResponse)
@router.get("/{job_id}/reconstruct", response_model=ReconstructionResponse)
async def reconstruct_document(
    job_id: str,
    theme: str = Query("parchment", enum=["parchment", "clean_white"]),
    fill_damaged: bool = Query(True, description="Fill damaged text with historical context"),
    custom_text: Optional[str] = None,
    db: AsyncIOMotorDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """
    Re-creates a brand new, pristine historical document image from extracted text.
    Fills in damaged/torn sections using historical context and archival formulas.
    Renders authentic typography, stroke aesthetics, and archival ornamental borders.
    """
    from app.ml.reconstructor import reconstruct_document_image, reconstruct_with_historical_context
    from app.ocr.vision_ai import transcribe_with_vision_ai
    from app.ocr.extractor import extract_text_from_document

    job, result = await _resolve_result_and_job(job_id, db)
    if not result:
        raise HTTPException(status_code=404, detail="Restoration result not found")

    restored_path = result.get("restoredPath")
    text_to_use = custom_text

    # If fill_damaged is requested or text has placeholders, perform historical context reconstruction
    if not text_to_use and fill_damaged and restored_path and Path(restored_path).exists():
        hist_res = reconstruct_with_historical_context(restored_path)
        if hist_res.get("success") and hist_res.get("reconstructedText"):
            text_to_use = hist_res["reconstructedText"]

    # Fallback to existing ocrText or standard Vision AI if not yet set
    if not text_to_use:
        text_to_use = result.get("ocrText")

    if not text_to_use and restored_path and Path(restored_path).exists():
        vision_res = transcribe_with_vision_ai(restored_path)
        if vision_res.get("available") and vision_res.get("text"):
            text_to_use = vision_res["text"]
        else:
            ocr_data = extract_text_from_document(restored_path, result.get("originalPath"))
            text_to_use = ocr_data.get("text", "")

    if not text_to_use or not text_to_use.strip():
        raise HTTPException(
            status_code=400,
            detail="No document text available to reconstruct. Please extract text first.",
        )

    target_job_id = job["_id"] if job else result.get("jobId", str(result["_id"]))
    out_filename = f"{target_job_id}_{theme}_reconstructed.png"
    out_path = f"storage/results/{out_filename}"

    reconstruct_res = reconstruct_document_image(
        text=text_to_use,
        output_path=out_path,
        theme=theme,
    )

    await db.results.update_one(
        {"_id": result["_id"]},
        {"$set": {
            "reconstructedPath": out_path,
            "reconstructedTheme": theme,
            "ocrText": text_to_use,
        }}
    )

    return ReconstructionResponse(
        reconstructedUrl=get_file_url(out_path),
        width=reconstruct_res["width"],
        height=reconstruct_res["height"],
        theme=theme,
        lineCount=len(text_to_use.splitlines()),
        status="success",
    )
