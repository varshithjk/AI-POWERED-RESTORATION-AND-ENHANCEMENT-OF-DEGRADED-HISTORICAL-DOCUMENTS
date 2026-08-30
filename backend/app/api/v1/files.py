"""
Static file serving API route.
Serves files from /storage/ with path validation.
Internal filesystem paths are NEVER exposed — only /api/files/ URLs.
"""
from pathlib import Path
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import FileResponse

from app.api.dependencies import get_current_user
from app.storage.file_manager import get_absolute_path

router = APIRouter(prefix="/api/files", tags=["Files"])


@router.get("/{file_path:path}")
async def serve_file(
    file_path: str,
):
    """
    Serve a stored file. Validates path is within STORAGE_PATH.
    """
    abs_path = get_absolute_path(f"/api/files/{file_path}")
    if not abs_path:
        raise HTTPException(status_code=404, detail="File not found")

    path = Path(abs_path)
    # Determine media type from extension
    suffix = path.suffix.lower()
    media_types = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".tiff": "image/tiff",
        ".tif": "image/tiff",
        ".webp": "image/webp",
        ".json": "application/json",
    }
    media_type = media_types.get(suffix, "application/octet-stream")

    return FileResponse(path=abs_path, media_type=media_type)
