"""Mirror of Design Super Powers `facebook_pages` table — shared via the same DB.

The ForeignKey to `brands.id` is intentionally dropped from the SQLAlchemy model
because the autopost service does not own the `brands` table. The FK constraint
still exists at the database level when sharing the original DB; in standalone
mode `brand_id` accepts any string (default to `settings.autopost_brand_id`).
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class FacebookPage(Base):
    __tablename__ = "facebook_pages"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    brand_id: Mapped[str] = mapped_column(String(36), nullable=False)
    page_id: Mapped[str] = mapped_column(String(100), nullable=False)
    page_name: Mapped[str] = mapped_column(String(255), nullable=False)
    page_avatar_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    access_token_encrypted: Mapped[str] = mapped_column(Text, nullable=False)
    token_status: Mapped[str] = mapped_column(
        String(20), default="active", nullable=False
    )
    connected_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), nullable=False
    )

    def __repr__(self) -> str:
        return (
            f"<FacebookPage id={self.id!r} page_id={self.page_id!r} "
            f"name={self.page_name!r}>"
        )
