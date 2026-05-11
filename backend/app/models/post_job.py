"""Autopost job: media + caption + schedule for a single Facebook post.

This table is NEW (only the autopost service uses it). The old Design Super
Powers project has `content_items` — they don't conflict.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, List, Optional

from sqlalchemy import DateTime, Integer, JSON, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class PostJob(Base):
    __tablename__ = "post_jobs"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    facebook_page_id: Mapped[str] = mapped_column(String(36), nullable=False)
    media_type: Mapped[str] = mapped_column(String(20), nullable=False)
    media_paths: Mapped[List[Any]] = mapped_column(JSON, nullable=False)
    caption: Mapped[str] = mapped_column(Text, default="", nullable=False)
    scheduled_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="queued", nullable=False)
    fb_post_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    publish_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    performance_data: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSON, nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), nullable=False
    )

    def __repr__(self) -> str:
        return (
            f"<PostJob id={self.id!r} status={self.status!r} "
            f"media_type={self.media_type!r}>"
        )
