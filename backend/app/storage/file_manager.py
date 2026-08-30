"""
File storage management.
Development: local filesystem
Production: S3-compatible object storage (via boto3)

MongoDB stores file paths/keys, not the files themselves.
Internal filesystem paths are NEVER exposed to the browser.
"""
import os
import uuid
import shutil
import logging
from pathlib import Path
from typing import Optional

from app.core.config import settings

logger = logging.getLogger(__name__)


def _ensure_dirs():
    """Create storage directories if they don't exist."""
    for subdir in ["originals", "processed", "results"]:
        Path(settings.STORAGE_PATH, subdir).mkdir(parents=True, exist_ok=True)


def save_original(file_data: bytes, original_filename: str) -> str:
    """
    Save the original uploaded file to storage/originals/.
    Returns the storage path (relative to STORAGE_PATH).
    NEVER modifies the content — saves as-is.
    """
    _ensure_dirs()
    ext = Path(original_filename).suffix.lower()
    unique_name = f"{uuid.uuid4().hex}{ext}"
    dest = Path(settings.STORAGE_PATH, "originals", unique_name)
    dest.write_bytes(file_data)
    return str(dest)


def save_preprocessed(image_array, original_filename: str) -> str:
    """Save the preprocessed (grayscale + enhanced) image."""
    import cv2
    _ensure_dirs()
    stem = Path(original_filename).stem
    name = f"{uuid.uuid4().hex}_{stem}_preprocessed.png"
    dest = Path(settings.STORAGE_PATH, "processed", name)
    cv2.imwrite(str(dest), image_array)
    return str(dest)


def save_restored(image_array, model_name: str, job_id: str) -> str:
    """Save the restored image output from the AI model."""
    import cv2
    _ensure_dirs()
    name = f"{job_id}_{model_name}_restored.png"
    dest = Path(settings.STORAGE_PATH, "results", name)
    cv2.imwrite(str(dest), image_array)
    return str(dest)


def delete_file_safely(file_path: str):
    """Delete a file. Never deletes from originals/ directory."""
    if not file_path:
        return
    path = Path(file_path)
    # Safety: never delete from originals
    if "originals" in path.parts:
        logger.warning(f"Refusing to delete original file: {file_path}")
        return
    if path.exists():
        path.unlink()
        logger.info(f"Deleted temporary file: {file_path}")


def get_file_url(file_path: str) -> str:
    """
    Convert a filesystem path to a URL-safe API path.
    Internal filesystem paths are NEVER exposed to browser.
    Returns a relative API URL like /api/files/results/abc.png
    """
    path = Path(file_path)
    storage_root = Path(settings.STORAGE_PATH).resolve()

    # Try resolving relative to STORAGE_PATH
    try:
        rel = path.resolve().relative_to(storage_root)
        return f"/api/files/{rel.as_posix()}"
    except (ValueError, RuntimeError):
        pass

    try:
        rel = path.relative_to(Path(settings.STORAGE_PATH))
        return f"/api/files/{rel.as_posix()}"
    except (ValueError, RuntimeError):
        pass

    # If path contains one of the known subdirectories
    parts = list(path.parts)
    for subdir in ["originals", "processed", "results"]:
        if subdir in parts:
            idx = parts.index(subdir)
            rel_str = "/".join(parts[idx:])
            return f"/api/files/{rel_str}"

    return f"/api/files/{path.name}"


def get_absolute_path(api_path: str) -> Optional[str]:
    """
    Convert an API file URL back to an absolute filesystem path.
    Validates the path is within STORAGE_PATH for security.
    """
    # Strip /api/files/ prefix
    rel = api_path.lstrip("/").removeprefix("api/files/").lstrip("/")
    storage_root = Path(settings.STORAGE_PATH).resolve()

    # Direct resolution
    abs_path = (storage_root / rel).resolve()
    if str(abs_path).startswith(str(storage_root)) and abs_path.is_file():
        return str(abs_path)

    # Search in subdirectories if rel is just a filename
    filename = Path(rel).name
    for subdir in ["originals", "processed", "results"]:
        candidate = (storage_root / subdir / filename).resolve()
        if str(candidate).startswith(str(storage_root)) and candidate.is_file():
            return str(candidate)

    return None
