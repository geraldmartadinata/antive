"""Same-origin launcher for the existing Antive screens, API and local models."""
import os
from pathlib import Path

from fastapi import HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.app import create_app, protect_local_ledger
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

# This server is for this computer only; phones and tunnels use the read-only app:app.
protect_local_ledger(app)


@app.get("/api/ocr/samples/{number}", include_in_schema=False)
def receipt_sample(number: int):
    path = ROOT / "data" / "ocr-samples" / f"sampel-{number}.jpg"
    if number not in (1, 2) or path.resolve() != path or not path.is_file():
        raise HTTPException(404, "Sampel lokal belum tersedia.")
    return FileResponse(path, media_type="image/jpeg", headers={"Cache-Control": "no-store"})


app.mount("/", StaticFiles(directory=SCREENS, html=True), name="screens")
