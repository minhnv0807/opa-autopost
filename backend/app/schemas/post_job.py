from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

MediaType = Literal["image", "carousel", "video", "reel"]
JobStatus = Literal["queued", "publishing", "published", "failed", "cancelled"]


class PostJobCreate(BaseModel):
    facebook_page_id: str
    media_type: MediaType
    media_paths: list[str] = Field(..., min_length=1, max_length=10)
    caption: str = ""
    scheduled_at: datetime | None = None  # None = publish immediately


class PostJobUpdate(BaseModel):
    caption: str | None = None
    scheduled_at: datetime | None = None
    media_paths: list[str] | None = None


class PostJobResponse(BaseModel):
    id: str
    facebook_page_id: str
    media_type: str
    media_paths: list[str]
    caption: str
    scheduled_at: datetime | None
    status: str
    fb_post_id: str | None
    publish_error: str | None
    retry_count: int
    performance_data: dict[str, Any] | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class UploadResponse(BaseModel):
    url: str
    media_type: MediaType
    filename: str
    size_bytes: int
