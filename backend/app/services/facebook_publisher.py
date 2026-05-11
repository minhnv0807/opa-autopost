"""Facebook Page publisher — photos, carousels, videos, reels.

Ported from Design Super Powers (services/facebook.py) and extended with:
- publish_video_feed (regular video / "thước phim" to /videos)
- publish_video_reel (Reels via resumable upload to /video_reels)
"""
from __future__ import annotations

import io
import logging
from typing import Any

import httpx

logger = logging.getLogger(__name__)

FB_GRAPH_BASE = "https://graph.facebook.com/v25.0"
FB_RUPLOAD_BASE = "https://rupload.facebook.com/video-upload/v25.0"


class FacebookPublisher:
    """Publishes posts to Facebook Pages via Graph API v25.0."""

    def __init__(self, page_id: str, access_token: str) -> None:
        self.page_id = page_id
        self.access_token = access_token

    # ---------------- Connection ----------------

    async def test_connection(self) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(
                f"{FB_GRAPH_BASE}/{self.page_id}",
                params={
                    "fields": "id,name,picture,followers_count,fan_count",
                    "access_token": self.access_token,
                },
            )
            if resp.status_code != 200:
                err = resp.json().get("error", {})
                return {
                    "success": False,
                    "error": err.get("message", f"HTTP {resp.status_code}"),
                }
            data = resp.json()
            return {
                "success": True,
                "page_name": data.get("name"),
                "page_id": data.get("id"),
                "followers": data.get("followers_count") or data.get("fan_count"),
                "avatar_url": data.get("picture", {}).get("data", {}).get("url"),
            }

    # ---------------- Photos ----------------

    async def publish_single_photo(
        self,
        image_data: bytes,
        caption: str,
        scheduled_time: int | None = None,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {"access_token": self.access_token}
        if caption:
            params["caption"] = caption
        if scheduled_time:
            params["published"] = "false"
            params["scheduled_publish_time"] = str(scheduled_time)

        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(
                f"{FB_GRAPH_BASE}/{self.page_id}/photos",
                data=params,
                files={"source": ("image.jpg", image_data, "image/jpeg")},
            )
            if resp.status_code != 200:
                err = resp.json().get("error", {})
                logger.error("Photo upload failed: %s", err)
                return {
                    "success": False,
                    "error": err.get("message", f"HTTP {resp.status_code}"),
                }
            data = resp.json()
            return {
                "success": True,
                "post_id": data.get("post_id", data.get("id")),
                "photo_id": data.get("id"),
            }

    async def publish_multi_photo(
        self,
        images_data: list[bytes],
        caption: str,
        scheduled_time: int | None = None,
    ) -> dict[str, Any]:
        if not images_data:
            return {"success": False, "error": "No images provided"}
        if len(images_data) == 1:
            return await self.publish_single_photo(images_data[0], caption, scheduled_time)

        photo_ids: list[str] = []
        async with httpx.AsyncClient(timeout=60.0) as client:
            for idx, img in enumerate(images_data):
                resp = await client.post(
                    f"{FB_GRAPH_BASE}/{self.page_id}/photos",
                    data={
                        "published": "false",
                        "temporary": "true",
                        "access_token": self.access_token,
                    },
                    files={"source": (f"image_{idx}.jpg", img, "image/jpeg")},
                )
                if resp.status_code != 200:
                    err = resp.json().get("error", {})
                    return {
                        "success": False,
                        "error": f"Photo {idx + 1}: {err.get('message', '')}",
                    }
                pid = resp.json().get("id")
                if not pid:
                    return {"success": False, "error": f"Photo {idx + 1} returned no ID"}
                photo_ids.append(pid)

            feed_params: dict[str, Any] = {
                "message": caption,
                "access_token": self.access_token,
            }
            for idx, pid in enumerate(photo_ids):
                feed_params[f"attached_media[{idx}]"] = f'{{"media_fbid":"{pid}"}}'
            if scheduled_time:
                feed_params["published"] = "false"
                feed_params["scheduled_publish_time"] = str(scheduled_time)

            resp = await client.post(
                f"{FB_GRAPH_BASE}/{self.page_id}/feed", data=feed_params
            )
            if resp.status_code != 200:
                err = resp.json().get("error", {})
                return {
                    "success": False,
                    "error": err.get("message", f"HTTP {resp.status_code}"),
                }
            return {
                "success": True,
                "post_id": resp.json().get("id"),
                "photo_ids": photo_ids,
            }

    # ---------------- Video (regular feed video) ----------------

    async def publish_video_feed(
        self,
        video_data: bytes,
        caption: str,
        scheduled_time: int | None = None,
        title: str | None = None,
    ) -> dict[str, Any]:
        """Publish a regular video to the Page feed via `/{page-id}/videos`.

        Single-request upload (good for videos up to ~1GB). For larger files,
        switch to resumable upload protocol (same as Reels).
        """
        params: dict[str, Any] = {
            "description": caption,
            "access_token": self.access_token,
        }
        if title:
            params["title"] = title
        if scheduled_time:
            params["published"] = "false"
            params["scheduled_publish_time"] = str(scheduled_time)

        async with httpx.AsyncClient(timeout=300.0) as client:
            resp = await client.post(
                f"{FB_GRAPH_BASE}/{self.page_id}/videos",
                data=params,
                files={"source": ("video.mp4", video_data, "video/mp4")},
            )
            if resp.status_code != 200:
                err = resp.json().get("error", {})
                logger.error("Video upload failed: %s", err)
                return {
                    "success": False,
                    "error": err.get("message", f"HTTP {resp.status_code}"),
                }
            data = resp.json()
            return {
                "success": True,
                "post_id": data.get("post_id"),
                "video_id": data.get("id"),
            }

    # ---------------- Reels (resumable upload) ----------------

    async def publish_video_reel(
        self,
        video_data: bytes,
        caption: str,
        scheduled_time: int | None = None,
    ) -> dict[str, Any]:
        """Publish a Reel via 3-phase resumable upload.

        1. start: POST `/{page-id}/video_reels?upload_phase=start` → video_id
        2. upload: POST `https://rupload.facebook.com/video-upload/v25.0/{video_id}`
           with `Authorization: OAuth <token>`, header `offset: 0`, raw video bytes
        3. finish: POST `/{page-id}/video_reels?upload_phase=finish&video_id=...`
           with description, video_state (PUBLISHED / SCHEDULED)
        """
        async with httpx.AsyncClient(timeout=300.0) as client:
            # Phase 1: start
            start_resp = await client.post(
                f"{FB_GRAPH_BASE}/{self.page_id}/video_reels",
                params={
                    "upload_phase": "start",
                    "access_token": self.access_token,
                },
            )
            if start_resp.status_code != 200:
                err = start_resp.json().get("error", {})
                return {
                    "success": False,
                    "error": f"Reel start: {err.get('message', '')}",
                }
            video_id = start_resp.json().get("video_id")
            if not video_id:
                return {"success": False, "error": "Reel start returned no video_id"}

            # Phase 2: upload bytes
            upload_resp = await client.post(
                f"{FB_RUPLOAD_BASE}/{video_id}",
                headers={
                    "Authorization": f"OAuth {self.access_token}",
                    "offset": "0",
                    "file_size": str(len(video_data)),
                },
                content=video_data,
            )
            if upload_resp.status_code != 200:
                logger.error("Reel upload failed (%s): %s",
                             upload_resp.status_code, upload_resp.text[:300])
                return {
                    "success": False,
                    "error": f"Reel upload HTTP {upload_resp.status_code}",
                }

            # Phase 3: finish
            finish_params: dict[str, Any] = {
                "upload_phase": "finish",
                "video_id": video_id,
                "description": caption,
                "access_token": self.access_token,
            }
            if scheduled_time:
                finish_params["video_state"] = "SCHEDULED"
                finish_params["scheduled_publish_time"] = str(scheduled_time)
            else:
                finish_params["video_state"] = "PUBLISHED"

            finish_resp = await client.post(
                f"{FB_GRAPH_BASE}/{self.page_id}/video_reels",
                params=finish_params,
            )
            if finish_resp.status_code != 200:
                err = finish_resp.json().get("error", {})
                return {
                    "success": False,
                    "error": f"Reel finish: {err.get('message', '')}",
                }
            return {
                "success": True,
                "post_id": video_id,
                "video_id": video_id,
            }

    # ---------------- Insights ----------------

    async def get_post_insights(self, fb_post_id: str) -> dict[str, Any]:
        metrics = "post_impressions,post_impressions_unique,post_engaged_users,post_clicks"
        insights: dict[str, Any] = {}
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(
                f"{FB_GRAPH_BASE}/{fb_post_id}/insights",
                params={"metric": metrics, "access_token": self.access_token},
            )
            if resp.status_code == 200:
                for metric in resp.json().get("data", []):
                    name = metric.get("name", "")
                    values = metric.get("values", [])
                    if values:
                        insights[name] = values[0].get("value", 0)

            resp2 = await client.get(
                f"{FB_GRAPH_BASE}/{fb_post_id}",
                params={
                    "fields": "reactions.summary(true),comments.summary(true),shares",
                    "access_token": self.access_token,
                },
            )
            if resp2.status_code == 200:
                data2 = resp2.json()
                insights["reactions_count"] = (
                    data2.get("reactions", {}).get("summary", {}).get("total_count", 0)
                )
                insights["comments_count"] = (
                    data2.get("comments", {}).get("summary", {}).get("total_count", 0)
                )
                insights["shares_count"] = (
                    data2.get("shares", {}).get("count", 0) if data2.get("shares") else 0
                )
            return insights


# ---------------- Page discovery (cookie / user-token flow) ----------------

_GRAPH_API_VERSIONS = [
    "https://graph.facebook.com/v25.0",
    "https://graph.facebook.com/v19.0",
    "https://graph.facebook.com",
]


async def exchange_and_list_pages(
    user_token: str, app_id: str, app_secret: str
) -> dict:
    """Exchange short-lived → long-lived user token, then list manageable pages."""
    user_token = (
        user_token.strip()
        .strip('"').strip("'")
        .replace("\n", "").replace("\r", "")
    )

    async with httpx.AsyncClient(timeout=15.0) as client:
        long_lived_token = user_token
        if app_id and app_secret:
            exc_resp = await client.get(
                f"{FB_GRAPH_BASE}/oauth/access_token",
                params={
                    "grant_type": "fb_exchange_token",
                    "client_id": app_id,
                    "client_secret": app_secret,
                    "fb_exchange_token": user_token,
                },
            )
            if exc_resp.status_code == 200:
                long_lived_token = exc_resp.json().get("access_token", user_token)

        async def _fb_get(url: str, fields: str) -> httpx.Response:
            r = await client.get(
                url, params={"fields": fields, "access_token": long_lived_token}
            )
            if r.status_code == 200:
                return r
            r2 = await client.get(
                url,
                params={"fields": fields},
                headers={"Authorization": f"Bearer {long_lived_token}"},
            )
            return r2 if r2.status_code == 200 else r

        # Validate token
        me_ok = False
        last_err = ""
        for base in _GRAPH_API_VERSIONS:
            me_resp = await _fb_get(f"{base}/me", "id,name")
            if me_resp.status_code == 200:
                me_ok = True
                break
            try:
                last_err = me_resp.json().get("error", {}).get("message", "")
            except Exception:
                last_err = me_resp.text[:200]

        if not me_ok:
            raise ValueError(f"Token không hợp lệ: {last_err}")

        # List pages
        last_err = ""
        for base in _GRAPH_API_VERSIONS:
            pages_resp = await _fb_get(
                f"{base}/me/accounts", "id,name,access_token,picture"
            )
            if pages_resp.status_code == 200:
                try:
                    raw_pages = pages_resp.json().get("data", [])
                except Exception:
                    continue
                if raw_pages:
                    return {
                        "pages": [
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
                    }
                last_err = "Tài khoản không quản lý Page nào."
            else:
                try:
                    last_err = pages_resp.json().get("error", {}).get(
                        "message", f"HTTP {pages_resp.status_code}"
                    )
                except Exception:
                    last_err = pages_resp.text[:200]

        raise ValueError(f"Không lấy được danh sách Page: {last_err}")


# ---------------- Media preparation ----------------

def prepare_image_for_facebook(
    image_data: bytes, max_size_bytes: int = 4_000_000
) -> bytes:
    """Resize image to fit FB's 4MB / 2048px limits. Returns JPEG bytes."""
    from PIL import Image

    img = Image.open(io.BytesIO(image_data))

    max_dim = 2048
    if max(img.width, img.height) > max_dim:
        ratio = max_dim / max(img.width, img.height)
        img = img.resize(
            (int(img.width * ratio), int(img.height * ratio)),
            Image.LANCZOS,
        )

    if img.mode in ("RGBA", "P", "LA"):
        bg = Image.new("RGB", img.size, (255, 255, 255))
        if img.mode == "P":
            img = img.convert("RGBA")
        bg.paste(img, mask=img.split()[-1] if "A" in img.mode else None)
        img = bg
    elif img.mode != "RGB":
        img = img.convert("RGB")

    for q in [95, 90, 85, 80, 70, 60]:
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=q, optimize=True)
        if buf.tell() <= max_size_bytes:
            return buf.getvalue()

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=50, optimize=True)
    return buf.getvalue()
