import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database import Base, engine
from app.routers import auth, facebook, post, upload
from app.services.scheduler import start_scheduler, stop_scheduler

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s — %(message)s",
)
logger = logging.getLogger(__name__)

UPLOADS_DIR = Path(__file__).resolve().parent.parent / "uploads"
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Import models so SQLAlchemy registers them before create_all
    from app.models import facebook_page, post_job  # noqa: F401

    Base.metadata.create_all(bind=engine)
    start_scheduler()
    logger.info("OPA Autopost ready")
    yield
    stop_scheduler()


app = FastAPI(title="OPA Autopost", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/uploads", StaticFiles(directory=str(UPLOADS_DIR)), name="uploads")

app.include_router(auth.router)
app.include_router(facebook.router)
app.include_router(upload.router)
app.include_router(post.router)


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "service": "opa-autopost"}
