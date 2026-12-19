"""Same-origin launcher for the existing Antive screens, API and local models."""
import os
from pathlib import Path

from fastapi.staticfiles import StaticFiles

from backend.app import create_app
from .web import router

ROOT = Path(__file__).resolve().parents[2]
SCREENS = ROOT / "design" / "antive-v2"
DATABASE = os.getenv("ANTIVE_DB", "data/antive.sqlite3")
if DATABASE != ":memory:":
    path = ROOT / DATABASE
    resolved = path.resolve()
    if not resolved.is_relative_to(ROOT):
        raise RuntimeError("Expected the local database inside the Antive project.")
    DATABASE = str(resolved)
if SCREENS.resolve() != SCREENS:
    raise RuntimeError("Expected the screens inside the Antive project.")

app = create_app(db_path=DATABASE, rag_settings=None)
app.include_router(router)
app.mount("/", StaticFiles(directory=SCREENS, html=True), name="screens")
