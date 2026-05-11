"""PostJob CRUD: create (queued or schedule), list, update, delete, publish-now.

The actual publishing work is done by the scheduler. `publish-now` runs the
same logic synchronously for an immediate push.
"""
from __future__ import annotations

import asyncio
import logging
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.facebook_page import FacebookPage
from app.models.post_job import PostJob
from app.schemas.auth import CurrentUser
from app.schemas.post_job import PostJobCreate, PostJobResponse, PostJobUpdate
from app.services.facebook_publisher import (
    FacebookPublisher,
    prepare_image_for_facebook,
)
from app.services.storage import load_upload
from app.utils.auth import get_current_user
from app.utils.encryption import decrypt_api_key

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/jobs", tags=["jobs"])

JobStatusFilter = Literal["queued", "publishing", "published", "failed", "cancelled"]


@router.get("", response_model=list[PostJobResponse])
def list_jobs(
    status: JobStatusFilter | None = Query(None),
    facebook_page_id: str | None = Query(None),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
) -> list[PostJobResponse]:
    q = db.query(PostJob)
    if status:
        q = q.filter(PostJob.status == status)
    if facebook_page_id:
        q = q.filter(PostJob.facebook_page_id == facebook_page_id)
    jobs = q.order_by(PostJob.created_at.desc()).limit(limit).all()
    return jobs  # type: ignore[return-value]


@router.post("", response_model=PostJobResponse)
def create_job(
    payload: PostJobCreate,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
) -> PostJobResponse:
    page = (
        db.query(FacebookPage)
        .filter(FacebookPage.id == payload.facebook_page_id)
        .first()
    )
    if not page:
        raise HTTPException(status_code=404, detail="Facebook Page not found")
    if page.token_status != "active":
        raise HTTPException(
            status_code=400, detail="Facebook Page token expired/revoked"
        )

    if payload.media_type == "carousel" and len(payload.media_paths) < 2:
        raise HTTPException(
            status_code=400, detail="Carousel needs at least 2 images"
        )
    if payload.media_type in ("video", "reel") and len(payload.media_paths) != 1:
        raise HTTPException(
            status_code=400, detail="Video/reel needs exactly 1 file"
        )

    job = PostJob(
        facebook_page_id=payload.facebook_page_id,
        media_type=payload.media_type,
        media_paths=payload.media_paths,
        caption=payload.caption,
        scheduled_at=payload.scheduled_at,
        status="queued",
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    logger.info("Created job %s (status=queued)", job.id)
    return job  # type: ignore[return-value]


@router.get("/{job_id}", response_model=PostJobResponse)
def get_job(
    job_id: str,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
) -> PostJobResponse:
    job = db.query(PostJob).filter(PostJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job  # type: ignore[return-value]


@router.patch("/{job_id}", response_model=PostJobResponse)
def update_job(
    job_id: str,
    payload: PostJobUpdate,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
) -> PostJobResponse:
    job = db.query(PostJob).filter(PostJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job.status not in ("queued", "failed"):
        raise HTTPException(
            status_code=400,
            detail=f"Cannot edit job in status '{job.status}'",
        )

    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(job, k, v)

    if job.status == "failed":
        job.status = "queued"
        job.retry_count = 0
        job.publish_error = None

    db.commit()
    db.refresh(job)
    return job  # type: ignore[return-value]


@router.delete("/{job_id}")
def delete_job(
    job_id: str,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
) -> dict:
    job = db.query(PostJob).filter(PostJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job.status == "publishing":
        raise HTTPException(
            status_code=400, detail="Job is publishing — cannot delete"
        )
    db.delete(job)
    db.commit()
    return {"detail": "Job deleted"}


@router.post("/{job_id}/publish-now", response_model=PostJobResponse)
async def publish_now(
    job_id: str,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
) -> PostJobResponse:
    job = db.query(PostJob).filter(PostJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job.status not in ("queued", "failed"):
        raise HTTPException(
            status_code=400,
            detail=f"Cannot publish job in status '{job.status}'",
        )

    page = (
        db.query(FacebookPage)
        .filter(FacebookPage.id == job.facebook_page_id)
        .first()
    )
    if not page or page.token_status != "active":
        raise HTTPException(
            status_code=400, detail="Facebook Page unavailable"
        )

    token = decrypt_api_key(page.access_token_encrypted)
    publisher = FacebookPublisher(page_id=page.page_id, access_token=token)

    job.status = "publishing"
    db.commit()

    try:
        result = await _dispatch_publish(job, publisher)
        if result.get("success"):
            job.status = "published"
            job.fb_post_id = result.get("post_id", "")
            job.publish_error = None
        else:
            job.status = "failed"
            job.publish_error = result.get("error", "Unknown")
            job.retry_count += 1
        db.commit()
        db.refresh(job)
        return job  # type: ignore[return-value]
    except Exception as exc:
        logger.exception("publish_now failed for %s", job_id)
        job.status = "failed"
        job.publish_error = str(exc)
        job.retry_count += 1
        db.commit()
        raise HTTPException(status_code=502, detail=str(exc))


async def _dispatch_publish(job: PostJob, publisher: FacebookPublisher) -> dict:
    paths: list[str] = job.media_paths or []
    if not paths:
        return {"success": False, "error": "No media"}

    if job.media_type == "image":
        img = prepare_image_for_facebook(load_upload(paths[0]))
        return await publisher.publish_single_photo(img, job.caption)

    if job.media_type == "carousel":
        imgs = [prepare_image_for_facebook(load_upload(p)) for p in paths]
        return await publisher.publish_multi_photo(imgs, job.caption)

    if job.media_type == "video":
        return await publisher.publish_video_feed(load_upload(paths[0]), job.caption)

    if job.media_type == "reel":
        return await publisher.publish_video_reel(load_upload(paths[0]), job.caption)

    return {"success": False, "error": f"Unknown media_type: {job.media_type}"}
