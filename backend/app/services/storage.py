"""Local filesystem storage for uploaded media.

Files saved under `backend/uploads/` and served at `/uploads/...` by FastAPI.
"""
from __future__ import annotations

import logging
import uuid
from pathlib import Path

logger = logging.getLogger(__name__)

UPLOADS_ROOT = Path(__file__).resolve().parent.parent.parent / "uploads"
UPLOADS_ROOT.mkdir(parents=True, exist_ok=True)


def save_upload(content: bytes, original_filename: str, subdir: str = "media") -> str:
    """Save bytes to disk; return URL path (e.g. `/uploads/media/uuid.jpg`)."""
    safe_dir = UPLOADS_ROOT / subdir
    safe_dir.mkdir(parents=True, exist_ok=True)

    ext = Path(original_filename).suffix.lower() or ".bin"
    filename = f"{uuid.uuid4().hex}{ext}"
    target = safe_dir / filename
    target.write_bytes(content)

    logger.info("Saved upload: %s (%d bytes)", target, len(content))
    return f"/uploads/{subdir}/{filename}"


def load_upload(url_path: str) -> bytes:
    """Load file by URL path (e.g. `/uploads/media/xxx.jpg`)."""
    if url_path.startswith("/uploads/"):
        relative = url_path.replace("/uploads/", "", 1)
    else:
        relative = url_path

    full_path = UPLOADS_ROOT / relative
    if not full_path.exists():
        raise FileNotFoundError(f"Upload not found: {full_path}")
    return full_path.read_bytes()
