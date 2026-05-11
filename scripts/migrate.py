"""One-shot migration for opa-autopost.

Run from the `backend/` directory:

    cd backend
    source venv/bin/activate    # or venv\\Scripts\\activate on Windows
    python ../scripts/migrate.py

What it does:
1. Creates `post_jobs` table (new; only autopost uses it).
2. Creates `facebook_pages` table IF it doesn't exist (standalone mode only —
   when sharing DB with Design Super Powers the table already exists).
3. Seeds a placeholder brand row with id=`autopost-default` so the shared
   `facebook_pages.brand_id` FK is satisfied. Skipped if `brands` table is
   missing (standalone mode without Design Super Powers).
"""
from __future__ import annotations

import sys
from pathlib import Path

# Ensure backend/ is on sys.path
BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import inspect, text  # noqa: E402

from app.config import settings  # noqa: E402
from app.database import Base, engine  # noqa: E402
from app.models import facebook_page, post_job  # noqa: E402, F401


def main() -> None:
    print(f"Connecting to: {settings.database_url}")

    # 1. Create tables we own
    Base.metadata.create_all(bind=engine)
    print("✓ Tables ensured: post_jobs, facebook_pages")

    # 2. Seed autopost-default brand if `brands` table exists
    inspector = inspect(engine)
    if "brands" in inspector.get_table_names():
        with engine.begin() as conn:
            existing = conn.execute(
                text("SELECT id FROM brands WHERE id = :bid"),
                {"bid": settings.autopost_brand_id},
            ).first()
            if existing:
                print(f"✓ Brand '{settings.autopost_brand_id}' already exists")
            else:
                # Try minimal insert; fall back to a more complete one if NOT NULL fields exist.
                cols = {c["name"] for c in inspector.get_columns("brands")}
                values: dict = {"id": settings.autopost_brand_id}
                if "name" in cols:
                    values["name"] = "Autopost Default"
                if "team_id" in cols:
                    values["team_id"] = "default"
                if "tagline" in cols:
                    values["tagline"] = ""
                if "voice_description" in cols:
                    values["voice_description"] = ""
                placeholders = ", ".join(f":{k}" for k in values)
                col_list = ", ".join(values.keys())
                conn.execute(
                    text(f"INSERT INTO brands ({col_list}) VALUES ({placeholders})"),
                    values,
                )
                print(
                    f"✓ Seeded brand '{settings.autopost_brand_id}' "
                    f"(columns: {list(values.keys())})"
                )
    else:
        print(
            "ℹ `brands` table not found — running standalone. "
            "FB Pages will use brand_id as a string label only."
        )

    print("\nMigration complete.")


if __name__ == "__main__":
    main()
