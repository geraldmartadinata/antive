"""Vercel entrypoint: the screens plus stateless reading and guidance. Budgets never reach this server.

Local development with a writable ledger still uses antive.ai.local:app.
"""
import base64
import json
import os
from pathlib import Path
import re

from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from antive.ai.web import router as ai_router
from backend.app import create_app

app = create_app(db_path=":memory:", rag_settings=None)
# The two fictional templates only serve the API tests. Seed them first, then make the connection read-only.
app.state.store.db.execute("PRAGMA query_only = ON")
app.state.profile_mode = "browser_demo"
app.include_router(ai_router)

# POST also carries stateless calculations. Allow only those handlers, not ledger
# edits: SQLite memory is per function instance, not per visitor or durable.
_STATELESS = {
    "/api/parse", "/guidance", "/api/ai/search", "/api/ai/intent-shap", "/api/ai/scenario", "/api/ocr/parse",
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


def cloud_config(environ=os.environ) -> dict:
    """Public connection details for online saving, or {"enabled": False} when not set up.

    The publishable key is meant for browsers; Row Level Security protects the rows. A secret key
    would bypass that, so one pasted by mistake is refused instead of being sent to every visitor.
    """
    url = environ.get("SUPABASE_URL", "").strip().rstrip("/")
    key = environ.get("SUPABASE_PUBLISHABLE_KEY", "").strip()
    local = re.fullmatch(r"http://(127\.0\.0\.1|localhost):\d+", url)
    if not (re.fullmatch(r"https://[a-z0-9.-]+", url) or local):
        return {"enabled": False}
    if not re.fullmatch(r"sb_publishable_[A-Za-z0-9_-]+", key) and _legacy_role(key) != "anon":
        return {"enabled": False}
    return {"enabled": True, "url": url, "key": key}


def _legacy_role(key: str) -> str | None:
    """Role inside an older JWT-style key (eyJ...). Only "anon" is safe to publish."""
    try:
        payload = key.split(".")[1]
        return json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4))).get("role")
    except (IndexError, ValueError, AttributeError):
        return None


@app.get("/api/cloud/config", include_in_schema=False)
def read_cloud_config():
    return JSONResponse(cloud_config(), headers={"Cache-Control": "no-store"})


screens = Path(__file__).resolve().parent / "design" / "antive-v2"
app.mount("/", StaticFiles(directory=screens, html=True), name="screens")
