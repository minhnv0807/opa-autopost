"""Facebook Page connection: manual token, OAuth flow, page discovery, testing.

All writes use `settings.autopost_brand_id` as the `brand_id` value so the
shared `facebook_pages` table FK stays valid.
"""
from __future__ import annotations

import json
import logging
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models.facebook_page import FacebookPage
from app.schemas.auth import CurrentUser
from app.schemas.facebook import (
    BulkConnectRequest,
    DiscoverPagesRequest,
    DiscoverPagesResponse,
    FacebookPageConnect,
    FacebookPageResponse,
    FacebookPageTestResult,
    PageInfo,
)
from app.services.facebook_publisher import FacebookPublisher, exchange_and_list_pages
from app.utils.auth import get_current_user
from app.utils.encryption import decrypt_api_key, encrypt_api_key

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/facebook", tags=["facebook"])

FB_OAUTH_BASE = "https://www.facebook.com/v19.0/dialog/oauth"
FB_GRAPH_OAUTH = "https://graph.facebook.com/v19.0/oauth/access_token"
FB_GRAPH_ME_ACCOUNTS = "https://graph.facebook.com/v19.0/me/accounts"
FB_OAUTH_SCOPES = (
    "pages_show_list,pages_read_engagement,"
    "pages_manage_posts,pages_read_user_content"
)


@router.get("/app-config")
def get_app_config(_: CurrentUser = Depends(get_current_user)) -> dict:
    return {
        "app_id": settings.fb_app_id,
        "configured": bool(settings.fb_app_id and settings.fb_app_secret),
        "api_version": "v19.0",
    }


@router.get("/pages", response_model=list[FacebookPageResponse])
def list_pages(
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
) -> list[FacebookPageResponse]:
    """List FB Pages connected via autopost (filtered by autopost brand_id)."""
    pages = (
        db.query(FacebookPage)
        .filter(FacebookPage.brand_id == settings.autopost_brand_id)
        .order_by(FacebookPage.connected_at.desc())
        .all()
    )
    return pages  # type: ignore[return-value]


@router.post("/connect", response_model=FacebookPageResponse)
async def connect_page(
    payload: FacebookPageConnect,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
) -> FacebookPageResponse:
    publisher = FacebookPublisher(
        page_id=payload.page_id, access_token=payload.access_token
    )
    test = await publisher.test_connection()
    if not test["success"]:
        raise HTTPException(
            status_code=400,
            detail=f"Token không hợp lệ: {test.get('error', 'Unknown')}",
        )

    existing = (
        db.query(FacebookPage)
        .filter(
            FacebookPage.brand_id == settings.autopost_brand_id,
            FacebookPage.page_id == payload.page_id,
        )
        .first()
    )
    encrypted = encrypt_api_key(payload.access_token)

    if existing:
        existing.access_token_encrypted = encrypted
        existing.page_name = test.get("page_name", payload.page_name)
        existing.page_avatar_url = test.get("avatar_url")
        existing.token_status = "active"
        db.commit()
        db.refresh(existing)
        return existing  # type: ignore[return-value]

    page = FacebookPage(
        brand_id=settings.autopost_brand_id,
        page_id=payload.page_id,
        page_name=test.get("page_name", payload.page_name),
        page_avatar_url=test.get("avatar_url"),
        access_token_encrypted=encrypted,
        token_status="active",
    )
    db.add(page)
    db.commit()
    db.refresh(page)
    return page  # type: ignore[return-value]


@router.post("/test/{page_db_id}", response_model=FacebookPageTestResult)
async def test_connection(
    page_db_id: str,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
) -> FacebookPageTestResult:
    page = db.query(FacebookPage).filter(FacebookPage.id == page_db_id).first()
    if not page:
        raise HTTPException(status_code=404, detail="Facebook Page not found")

    token = decrypt_api_key(page.access_token_encrypted)
    publisher = FacebookPublisher(page_id=page.page_id, access_token=token)
    result = await publisher.test_connection()

    page.token_status = "active" if result["success"] else "expired"
    db.commit()

    return FacebookPageTestResult(
        success=result["success"],
        page_name=result.get("page_name"),
        page_id=result.get("page_id"),
        followers=result.get("followers"),
        error=result.get("error"),
    )


@router.post("/discover-pages", response_model=DiscoverPagesResponse)
async def discover_pages(
    payload: DiscoverPagesRequest,
    _: CurrentUser = Depends(get_current_user),
) -> DiscoverPagesResponse:
    try:
        result = await exchange_and_list_pages(
            user_token=payload.user_token,
            app_id=settings.fb_app_id,
            app_secret=settings.fb_app_secret,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    pages = [PageInfo(**p) for p in result["pages"]]
    return DiscoverPagesResponse(pages=pages)


@router.post("/bulk-connect", response_model=list[FacebookPageResponse])
async def bulk_connect(
    payload: BulkConnectRequest,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
) -> list[FacebookPageResponse]:
    connected: list[FacebookPage] = []
    for info in payload.pages:
        existing = (
            db.query(FacebookPage)
            .filter(
                FacebookPage.brand_id == settings.autopost_brand_id,
                FacebookPage.page_id == info.page_id,
            )
            .first()
        )
        encrypted = encrypt_api_key(info.access_token)
        if existing:
            existing.access_token_encrypted = encrypted
            existing.page_name = info.page_name
            existing.page_avatar_url = info.picture_url
            existing.token_status = "active"
            connected.append(existing)
        else:
            new_page = FacebookPage(
                brand_id=settings.autopost_brand_id,
                page_id=info.page_id,
                page_name=info.page_name,
                page_avatar_url=info.picture_url,
                access_token_encrypted=encrypted,
                token_status="active",
            )
            db.add(new_page)
            connected.append(new_page)
    db.commit()
    for p in connected:
        db.refresh(p)
    return connected  # type: ignore[return-value]


@router.get("/oauth-url")
def get_oauth_url(_: CurrentUser = Depends(get_current_user)) -> dict:
    if not settings.fb_app_id:
        raise HTTPException(status_code=400, detail="FB_APP_ID chưa cấu hình")
    redirect_uri = f"{settings.fb_redirect_base}/api/facebook/oauth-callback"
    params = {
        "client_id": settings.fb_app_id,
        "redirect_uri": redirect_uri,
        "scope": FB_OAUTH_SCOPES,
        "response_type": "code",
        "state": "autopost",
    }
    return {"oauth_url": f"{FB_OAUTH_BASE}?{urlencode(params)}"}


@router.get("/oauth-callback", response_class=HTMLResponse)
async def oauth_callback(
    code: str = Query(""),
    state: str = Query(""),
    error: str = Query(""),
    error_description: str = Query(""),
) -> HTMLResponse:
    def _html(payload_json: str) -> str:
        return f"""<!DOCTYPE html>
<html><head><title>FB OAuth</title></head>
<body>
<p>Đang xử lý...</p>
<script>
  if (window.opener) window.opener.postMessage({payload_json}, "*");
  window.close();
</script>
</body></html>"""

    if error:
        return HTMLResponse(_html(json.dumps({
            "type": "fb-oauth-error",
            "error": error_description or error,
        })))
    if not code:
        return HTMLResponse(_html(json.dumps({
            "type": "fb-oauth-error",
            "error": "Không nhận được code",
        })))

    redirect_uri = f"{settings.fb_redirect_base}/api/facebook/oauth-callback"
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            token_resp = await client.post(
                FB_GRAPH_OAUTH,
                data={
                    "client_id": settings.fb_app_id,
                    "client_secret": settings.fb_app_secret,
                    "redirect_uri": redirect_uri,
                    "code": code,
                },
            )
            if token_resp.status_code != 200:
                err = token_resp.json().get("error", {}).get("message", "Token error")
                return HTMLResponse(_html(json.dumps({
                    "type": "fb-oauth-error", "error": err,
                })))
            short_token = token_resp.json().get("access_token", "")
            if not short_token:
                return HTMLResponse(_html(json.dumps({
                    "type": "fb-oauth-error", "error": "No access token",
                })))

            ll_resp = await client.get(
                FB_GRAPH_OAUTH,
                params={
                    "grant_type": "fb_exchange_token",
                    "client_id": settings.fb_app_id,
                    "client_secret": settings.fb_app_secret,
                    "fb_exchange_token": short_token,
                },
            )
            long_token = (
                ll_resp.json().get("access_token", short_token)
                if ll_resp.status_code == 200
                else short_token
            )

            pages_resp = await client.get(
                FB_GRAPH_ME_ACCOUNTS,
                params={
                    "fields": "id,name,access_token,picture",
                    "access_token": long_token,
                },
            )
            if pages_resp.status_code != 200:
                err = pages_resp.json().get("error", {}).get(
                    "message", "Pages fetch error"
                )
                return HTMLResponse(_html(json.dumps({
                    "type": "fb-oauth-error", "error": err,
                })))

            raw_pages = pages_resp.json().get("data", [])
            pages = [
                {
                    "page_id": p["id"],
                    "page_name": p.get("name", ""),
                    "access_token": p.get("access_token", ""),
                    "picture_url": (
                        p.get("picture", {}).get("data", {}).get("url")
                        if isinstance(p.get("picture"), dict)
                        else None
                    ),
                }
                for p in raw_pages
            ]
            return HTMLResponse(_html(json.dumps({
                "type": "fb-oauth-success",
                "pages": pages,
            })))
    except Exception as exc:
        logger.exception("OAuth callback error")
        return HTMLResponse(_html(json.dumps({
            "type": "fb-oauth-error", "error": str(exc),
        })))


@router.delete("/{page_db_id}")
def disconnect_page(
    page_db_id: str,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
) -> dict:
    page = db.query(FacebookPage).filter(FacebookPage.id == page_db_id).first()
    if not page:
        raise HTTPException(status_code=404, detail="Facebook Page not found")
    db.delete(page)
    db.commit()
    return {"detail": "Disconnected"}
