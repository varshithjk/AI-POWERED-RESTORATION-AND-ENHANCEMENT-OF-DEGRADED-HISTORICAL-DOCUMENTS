"""
Document upload and management API routes.
POST /api/documents/upload
GET  /api/documents
GET  /api/documents/{id}
GET  /api/documents/{id}/analyze
DELETE /api/documents/{id}
"""
import io
import logging
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query, status
from motor.motor_asyncio import AsyncIOMotorDatabase
from PIL import Image


def _detect_image_format(header_bytes: bytes) -> Optional[str]:
    """
    Detect image format from magic bytes.
    Replacement for imghdr (removed in Python 3.13).
    """
    if header_bytes[:3] == b'\xff\xd8\xff':
        return 'jpeg'
    if header_bytes[:8] == b'\x89PNG\r\n\x1a\n':
        return 'png'
    if header_bytes[:4] in (b'MM\x00*', b'II*\x00', b'MM\x00+', b'II+\x00'):
        return 'tiff'
    if header_bytes[:4] == b'RIFF' and header_bytes[8:12] == b'WEBP':
        return 'webp'
    return None

from app.api.dependencies import get_db, get_current_user
from app.repositories.document_repository import DocumentRepository
from app.repositories.result_repository import AuditLogRepository
from app.schemas.api import (
    DocumentResponse,
    DocumentListResponse,
    DegradationAnalysisResponse,
    MessageResponse,
)
from app.storage.file_manager import save_original, get_file_url
from app.models.documents import DocumentStatus
from app.core.config import settings

router = APIRouter(prefix="/api/documents", tags=["Documents"])
logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".tiff", ".tif", ".webp"}
ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/tiff", "image/webp"}


def _doc_to_response(doc: dict) -> DocumentResponse:
    return DocumentResponse(
        id=str(doc["_id"]),
        userId=doc["userId"],
        filename=doc["filename"],
        mimeType=doc["mimeType"],
        fileSize=doc["fileSize"],
        width=doc.get("width"),
        height=doc.get("height"),
        channels=doc.get("channels"),
        status=doc["status"],
        createdAt=doc["createdAt"],
        updatedAt=doc["updatedAt"],
    )


@router.post("/upload", response_model=DocumentResponse, status_code=201)
async def upload_document(
    file: UploadFile = File(...),
    db: AsyncIOMotorDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """
    Upload and validate a historical document image.

    Validates:
    - File size
    - File extension
    - MIME type (from content, not just filename)
    - Image integrity (can Pillow open it?)
    - Image dimensions
    - Channel count

    Stores original unchanged in /storage/originals/.
    Records metadata in MongoDB.
    """
    # 1. File size check
    content = await file.read()
    if len(content) > settings.MAX_UPLOAD_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum: {settings.MAX_UPLOAD_SIZE // 1024 // 1024}MB",
        )

    # 2. Extension check
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported file extension: {ext}. Allowed: {sorted(ALLOWED_EXTENSIONS)}",
        )

    # 3. MIME type from content (don't trust filename)
    detected_format = _detect_image_format(content[:16])
    if detected_format not in {"jpeg", "png", "tiff", "webp"}:
        raise HTTPException(
            status_code=415,
            detail="File content does not match a supported image format",
        )

    # 4. Image integrity validation via Pillow
    try:
        pil_img = Image.open(io.BytesIO(content))
        pil_img.verify()  # Checks for corruption
        pil_img = Image.open(io.BytesIO(content))  # Re-open after verify
        width, height = pil_img.size
        channels = len(pil_img.getbands())
    except Exception as e:
        raise HTTPException(
            status_code=422,
            detail=f"Corrupted or invalid image: {str(e)}",
        )

    # 5. Dimension check
    if width < 32 or height < 32:
        raise HTTPException(
            status_code=422,
            detail=f"Image too small: {width}x{height}. Minimum 32x32.",
        )

    # 6. Save original (never modify content)
    original_path = save_original(content, file.filename or "upload")
    mime_type = file.content_type or f"image/{detected_format}"

    # 7. Create MongoDB document record
    doc_repo = DocumentRepository(db)
    doc = await doc_repo.create(
        user_id=str(current_user["_id"]),
        filename=file.filename or "upload",
        original_path=original_path,
        mime_type=mime_type,
        file_size=len(content),
        width=width,
        height=height,
        channels=channels,
    )

    # Update status to VALIDATED
    await doc_repo.update_status(str(doc["_id"]), DocumentStatus.VALIDATED)

    # Audit log
    await AuditLogRepository(db).log(
        user_id=str(current_user["_id"]),
        action="UPLOAD",
        resource="documents",
        resource_id=str(doc["_id"]),
        metadata={"filename": file.filename, "fileSize": len(content)},
    )

    logger.info(f"Document uploaded: {file.filename} by user {current_user['email']}")

    return _doc_to_response(await doc_repo.get_by_id(str(doc["_id"])))


@router.get("", response_model=DocumentListResponse)
async def list_documents(
    page: int = Query(1, ge=1),
    pageSize: int = Query(20, ge=1, le=100),
    status: Optional[str] = None,
    db: AsyncIOMotorDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """List documents for the current user."""
    doc_repo = DocumentRepository(db)
    skip = (page - 1) * pageSize
    docs = await doc_repo.get_by_user(
        str(current_user["_id"]), skip=skip, limit=pageSize, status=status
    )
    total = await doc_repo.count_by_user(str(current_user["_id"]))

    return DocumentListResponse(
        documents=[_doc_to_response(d) for d in docs],
        total=total,
        page=page,
        pageSize=pageSize,
    )


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: str,
    db: AsyncIOMotorDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Get a specific document by ID."""
    doc_repo = DocumentRepository(db)
    doc = await doc_repo.get_by_id(document_id, user_id=str(current_user["_id"]))
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return _doc_to_response(doc)


@router.get("/{document_id}/analyze", response_model=DegradationAnalysisResponse)
async def analyze_document(
    document_id: str,
    db: AsyncIOMotorDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """
    Analyze the degradation characteristics of a historical document.
    Returns real computed metrics (brightness, contrast, noise, blur, etc.).
    """
    from app.preprocessing.degradation_analyzer import analyze_degradation

    doc_repo = DocumentRepository(db)
    doc = await doc_repo.get_by_id(document_id, user_id=str(current_user["_id"]))
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    try:
        analysis = analyze_degradation(doc["originalPath"])
        return DegradationAnalysisResponse(**analysis)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@router.delete("/{document_id}", response_model=MessageResponse)
async def delete_document(
    document_id: str,
    db: AsyncIOMotorDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Delete a document (original is preserved in storage, DB record removed)."""
    doc_repo = DocumentRepository(db)
    deleted = await doc_repo.delete(document_id, str(current_user["_id"]))
    if not deleted:
        raise HTTPException(status_code=404, detail="Document not found")

    await AuditLogRepository(db).log(
        user_id=str(current_user["_id"]),
        action="DELETE",
        resource="documents",
        resource_id=document_id,
    )
    return MessageResponse(message="Document deleted")
