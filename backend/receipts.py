import logging

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.concurrency import run_in_threadpool

from antive.ocr import IMAGE_TYPES, MAX_BYTES, UnreadableImage, read_receipt

router = APIRouter(prefix="/api/ocr")
logger = logging.getLogger(__name__)


@router.post("/parse")
async def parse_image(request: Request, response: Response):
    if request.headers.get("x-antive-ocr-consent") != "1":
        raise HTTPException(403, "Setujui pengiriman foto sebelum Antive membacanya.")
    if request.headers.get("content-type", "").split(";", 1)[0] not in IMAGE_TYPES:
        raise HTTPException(415, "Pilih gambar JPG, PNG, atau WebP.")
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > MAX_BYTES:
            raise HTTPException(413, "Ukuran unggahan maksimal 4 MB.")
        body.extend(chunk)
    try:
        report = await run_in_threadpool(read_receipt, bytes(body))
        response.headers["Cache-Control"] = "no-store"
        return report
    except UnreadableImage as error:
        raise HTTPException(422, str(error)) from error
    except Exception as error:
        logger.warning("Receipt OCR failed: %s", type(error).__name__)
        raise HTTPException(503, "Pembaca nota belum tersedia. Coba lagi atau isi manual.") from error
