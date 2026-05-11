"""APScheduler — periodic publisher for queued post jobs.

Runs every 60s:
- Fetch `PostJob` rows where status="queued" AND (scheduled_at IS NULL OR <= now).
- For each: load media from disk, prepare for FB, call appropriate publisher
  method (single photo / carousel / video feed / reel), update status.

Insights refresh every 6h for items published in the last 7 days.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

_scheduler: AsyncIOScheduler | None = None
MAX_RETRIES = 3


async def publish_due_jobs() -> None:
    """Find and publish jobs that are due."""
    from app.database import SessionLocal
    from app.models.facebook_page import FacebookPage
    from app.models.post_job import PostJob
    from app.services.facebook_publisher import (
        FacebookPublisher,
        prepare_image_for_facebook,
    )
    from app.services.storage import load_upload
    from app.utils.encryption import decrypt_api_key

    db: Session = SessionLocal()
    try:
        now = datetime.utcnow()
        due = (
            db.query(PostJob)
            .filter(
                PostJob.status == "queued",
                ((PostJob.scheduled_at.is_(None)) | (PostJob.scheduled_at <= now)),
                PostJob.retry_count < MAX_RETRIES,
            )
            .order_by(PostJob.scheduled_at.is_(None).desc(), PostJob.scheduled_at)
            .limit(5)
            .all()
        )
        if not due:
            return

        logger.info("Found %d due jobs", len(due))

        for job in due:
            try:
                page = (
                    db.query(FacebookPage)
                    .filter(
                        FacebookPage.id == job.facebook_page_id,
                        FacebookPage.token_status == "active",
                    )
                    .first()
                )
                if not page:
                    job.status = "failed"
                    job.publish_error = "Facebook page not found or token expired"
                    db.commit()
                    continue

                token = decrypt_api_key(page.access_token_encrypted)
                publisher = FacebookPublisher(
                    page_id=page.page_id, access_token=token
                )

                job.status = "publishing"
                db.commit()

                result = await _publish_job(job, publisher, load_upload,
                                            prepare_image_for_facebook)

                if result.get("success"):
                    job.status = "published"
                    job.fb_post_id = result.get("post_id", "")
                    job.publish_error = None
                else:
                    job.retry_count += 1
                    job.publish_error = result.get("error", "Unknown error")
                    job.status = (
                        "failed" if job.retry_count >= MAX_RETRIES else "queued"
                    )
                db.commit()

            except Exception as exc:
                logger.exception("Failed to publish job %s", job.id)
                job.retry_count += 1
                job.publish_error = str(exc)
                job.status = "failed" if job.retry_count >= MAX_RETRIES else "queued"
                db.commit()
    finally:
        db.close()


async def _publish_job(job, publisher, loader, image_prep) -> dict:
    """Dispatch to the correct publisher method based on media_type."""
    paths: list[str] = job.media_paths or []
    if not paths:
        return {"success": False, "error": "No media attached"}

    if job.media_type == "image":
        img = image_prep(loader(paths[0]))
        return await publisher.publish_single_photo(img, job.caption)

    if job.media_type == "carousel":
        imgs = [image_prep(loader(p)) for p in paths]
        return await publisher.publish_multi_photo(imgs, job.caption)

    if job.media_type == "video":
        video = loader(paths[0])
        return await publisher.publish_video_feed(video, job.caption)

    if job.media_type == "reel":
        video = loader(paths[0])
        return await publisher.publish_video_reel(video, job.caption)

    return {"success": False, "error": f"Unknown media_type: {job.media_type}"}


async def fetch_insights() -> None:
    from app.database import SessionLocal
    from app.models.facebook_page import FacebookPage
    from app.models.post_job import PostJob
    from app.services.facebook_publisher import FacebookPublisher
    from app.utils.encryption import decrypt_api_key

    db: Session = SessionLocal()
    try:
        cutoff = datetime.utcnow() - timedelta(days=7)
        items = (
            db.query(PostJob)
            .filter(
                PostJob.status == "published",
                PostJob.fb_post_id.isnot(None),
                PostJob.updated_at >= cutoff,
            )
            .limit(20)
            .all()
        )
        if not items:
            return

        for job in items:
            try:
                page = (
                    db.query(FacebookPage)
                    .filter(FacebookPage.id == job.facebook_page_id)
                    .first()
                )
                if not page:
                    continue
                token = decrypt_api_key(page.access_token_encrypted)
                publisher = FacebookPublisher(
                    page_id=page.page_id, access_token=token
                )
                insights = await publisher.get_post_insights(job.fb_post_id)
                if insights:
                    job.performance_data = insights
                    db.commit()
            except Exception as exc:
                logger.warning("Insights fetch failed for %s: %s", job.id, exc)
    finally:
        db.close()


def start_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        return
    _scheduler = AsyncIOScheduler()
    _scheduler.add_job(
        publish_due_jobs,
        trigger=IntervalTrigger(seconds=60),
        id="publish_due_jobs",
        replace_existing=True,
    )
    _scheduler.add_job(
        fetch_insights,
        trigger=IntervalTrigger(hours=6),
        id="fetch_insights",
        replace_existing=True,
    )
    _scheduler.start()
    logger.info("Autopost scheduler started (publish: 60s, insights: 6h)")


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler:
        _scheduler.shutdown(wait=False)
        _scheduler = None
        logger.info("Autopost scheduler stopped")
