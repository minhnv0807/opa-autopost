from datetime import datetime

from pydantic import BaseModel, ConfigDict


class FacebookPageConnect(BaseModel):
    page_id: str
    page_name: str
    access_token: str


class FacebookPageResponse(BaseModel):
    id: str
    page_id: str
    page_name: str
    page_avatar_url: str | None = None
    token_status: str
    connected_at: datetime

    model_config = ConfigDict(from_attributes=True)


class FacebookPageTestResult(BaseModel):
    success: bool
    page_name: str | None = None
    page_id: str | None = None
    followers: int | None = None
    error: str | None = None


class DiscoverPagesRequest(BaseModel):
    user_token: str


class PageInfo(BaseModel):
    page_id: str
    page_name: str
    access_token: str
    picture_url: str | None = None


class DiscoverPagesResponse(BaseModel):
    pages: list[PageInfo]


class BulkConnectRequest(BaseModel):
    pages: list[PageInfo]
