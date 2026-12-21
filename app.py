"""Vercel entrypoint: serve the existing screens against fictional, read-only profiles.

Local development with a writable ledger still uses antive.ai.local:app.
"""
from pathlib import Path
import re

from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from antive.ai.web import router as ai_router
from backend.app import create_app

app = create_app(db_path=":memory:", rag_settings=None)
# Seed the two fictional templates first, then make the connection read-only.
app.state.store.db.execute("PRAGMA query_only = ON")
app.state.profile_mode = "browser_demo"
app.include_router(ai_router)

# POST also carries stateless calculations. Allow only those handlers, not ledger
# edits: SQLite memory is per function instance, not per visitor or durable.
_STATELESS = {
    "/guidance", "/api/ai/search", "/api/ai/intent-shap", "/api/ai/scenario", "/api/ocr/parse",
}
_PROFILE_CALCULATION = re.compile(r"/profiles/(mahasiswa|pekerja)/(parse|checks/evaluate)")


@app.middleware("http")
async def read_only_preview(request, call_next):
    path = request.url.path.rstrip("/")
    if request.method not in {"GET", "HEAD", "OPTIONS"} and not (
        request.method == "POST" and (path in _STATELESS or _PROFILE_CALCULATION.fullmatch(path))
    ):
        return JSONResponse(
            {"code": "read_only_demo", "detail": "Preview hanya memakai profil contoh; perubahan tidak disimpan."},
            status_code=403,
        )
    return await call_next(request)


screens = Path(__file__).resolve().parent / "design" / "antive-v2"
app.mount("/", StaticFiles(directory=screens, html=True), name="screens")
