import logging
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import models
from ..auth import get_current_user
from ..config import settings

router = APIRouter(prefix="/uploads", tags=["uploads"])
logger = logging.getLogger("cookbook")


def _detect_extension(data: bytes) -> Optional[str]:
    """Identify the image type from its magic bytes (the client's filename is ignored)."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if data.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return ".gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    return None


@router.post("/image", status_code=status.HTTP_201_CREATED)
def upload_image(
    file: UploadFile = File(...),
    current_user: models.User = Depends(get_current_user),
):
    data = file.file.read(settings.max_upload_bytes + 1)
    if len(data) > settings.max_upload_bytes:
        raise HTTPException(
            status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            f"Image is too large (max {settings.max_upload_bytes // (1024 * 1024)} MB)",
        )
    extension = _detect_extension(data)
    if extension is None:
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Only PNG, JPEG, GIF or WebP images are allowed"
        )

    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    name = f"{uuid.uuid4().hex}{extension}"  # never trust the client-supplied filename
    (settings.upload_dir / name).write_bytes(data)
    return {"url": f"/uploads/{name}"}


def delete_upload_if_unused(db: Session, url: Optional[str]) -> None:
    """Remove an uploaded file once no recipe references it any more (best effort)."""
    if not url or not url.startswith("/uploads/"):
        return
    name = url[len("/uploads/"):]
    if not name or "/" in name or "\\" in name or ".." in name:
        return
    still_used = db.scalar(select(func.count(models.Recipe.id)).where(models.Recipe.image_url == url))
    if still_used:
        return
    try:
        (settings.upload_dir / name).unlink(missing_ok=True)
    except OSError:
        logger.warning("Could not delete uploaded file %s", name)
