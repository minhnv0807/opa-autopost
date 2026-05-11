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
from datetime import datetime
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
    print("[ok] Tables ensured: post_jobs, facebook_pages")

    # 2. Seed autopost-default brand if `brands` table exists
    inspector = inspect(engine)
    if "brands" in inspector.get_table_names():
        with engine.begin() as conn:
            existing = conn.execute(
                text("SELECT id FROM brands WHERE id = :bid"),
                {"bid": settings.autopost_brand_id},
            ).first()
            if existing:
                print(f"[ok] Brand '{settings.autopost_brand_id}' already exists")
            else:
                # Build INSERT with values for every NOT NULL column lacking a default.
                now = datetime.utcnow()
                cols_info = inspector.get_columns("brands")
                values: dict = {"id": settings.autopost_brand_id}
                for col in cols_info:
                    name = col["name"]
                    if name == "id" or col["nullable"] or col.get("default") is not None:
                        continue
                    type_str = str(col["type"]).upper()
                    if name == "name":
                        values[name] = "Autopost Default"
                    elif name == "team_id":
                        values[name] = "default"
                    elif "DATETIME" in type_str or "TIMESTAMP" in type_str:
                        values[name] = now
                    elif "INT" in type_str:
                        values[name] = 0
                    elif "BOOL" in type_str:
                        values[name] = False
                    else:
                        values[name] = ""
                placeholders = ", ".join(f":{k}" for k in values)
                col_list = ", ".join(values.keys())
                conn.execute(
                    text(f"INSERT INTO brands ({col_list}) VALUES ({placeholders})"),
                    values,
                )
                print(
                    f"[ok] Seeded brand '{settings.autopost_brand_id}' "
                    f"(columns: {list(values.keys())})"
                )
    else:
        print(
            "[info] `brands` table not found - running standalone. "
            "FB Pages will use brand_id as a string label only."
        )

    print("\nMigration complete.")


if __name__ == "__main__":
    main()
