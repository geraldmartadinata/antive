import asyncio
import logging
from threading import BoundedSemaphore

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.concurrency import run_in_threadpool

from antive.ocr import IMAGE_TYPES, MAX_BYTES, UnreadableImage, read_receipt

router = APIRouter(prefix="/api/ocr")
logger = logging.getLogger(__name__)
# One photo is read at a time. Without a cap, waiting uploads would take every worker thread from the other routes.
_places = BoundedSemaphore(4)


def _read_when_free(data: bytes) -> dict | None:
    if not _places.acquire(blocking=False):
        return None
    try:
        return read_receipt(data)
    finally:
        _places.release()


@router.post("/parse")
async def parse_image(request: Request, response: Response):
    if request.headers.get("x-antive-ocr-consent") != "1":
        raise HTTPException(403, "Setujui pengiriman foto sebelum Antive membacanya.")
    if request.headers.get("content-type", "").split(";", 1)[0] not in IMAGE_TYPES:
        raise HTTPException(415, "Pilih gambar JPG, PNG, atau WebP.")
    body = bytearray()
    try:
        async with asyncio.timeout(60):  # The page gives up after a minute too; a slower upload only holds memory.
            async for chunk in request.stream():
                if len(body) + len(chunk) > MAX_BYTES:
                    raise HTTPException(413, "Ukuran unggahan maksimal 4 MB.")
                body.extend(chunk)
    except TimeoutError as error:
        raise HTTPException(408, "Unggahan terlalu lama. Coba lagi atau isi manual.") from error
    try:
        report = await run_in_threadpool(_read_when_free, bytes(body))
    except UnreadableImage as error:
        raise HTTPException(422, str(error)) from error
    except Exception as error:
        logger.warning("Receipt OCR failed: %s", type(error).__name__)
        raise HTTPException(503, "Pembaca nota belum tersedia. Coba lagi atau isi manual.") from error
    if report is None:
        raise HTTPException(429, "Pembaca nota sedang ramai. Coba lagi sebentar atau isi manual.", {"Retry-After": "10"})
    response.headers["Cache-Control"] = "no-store"
    return report
