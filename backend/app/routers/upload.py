"""Media upload endpoint for autopost — accepts images and videos.

Validates content-type + size, saves to local uploads dir, returns URL path
for the frontend to attach to a PostJob.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from app.schemas.auth import CurrentUser
from app.schemas.post_job import UploadResponse
from app.services.storage import save_upload
from app.utils.auth import get_current_user

router = APIRouter(prefix="/api/upload", tags=["upload"])

IMAGE_TYPES = {"image/jpeg", "image/jpg", "image/png", "image/webp"}
VIDEO_TYPES = {"video/mp4", "video/quicktime", "video/x-m4v"}

MAX_IMAGE_BYTES = 10 * 1024 * 1024  # 10MB before resize
MAX_VIDEO_BYTES = 1024 * 1024 * 1024  # 1GB FB hard limit


@router.post("", response_model=UploadResponse)
async def upload_media(
    file: UploadFile = File(...),
    _: CurrentUser = Depends(get_current_user),
) -> UploadResponse:
    ctype = (file.content_type or "").lower()
    filename = file.filename or "upload.bin"

    if ctype in IMAGE_TYPES:
        media_type = "image"
        max_bytes = MAX_IMAGE_BYTES
        subdir = "images"
    elif ctype in VIDEO_TYPES:
        media_type = "video"
        max_bytes = MAX_VIDEO_BYTES
        subdir = "videos"
    else:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {ctype}. "
            f"Allowed: {sorted(IMAGE_TYPES | VIDEO_TYPES)}",
        )

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Empty file")
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File too large ({len(content)} bytes); max {max_bytes}",
        )

    url = save_upload(content, filename, subdir=subdir)
    return UploadResponse(
        url=url,
        media_type=media_type,  # type: ignore[arg-type]
        filename=filename,
        size_bytes=len(content),
    )
