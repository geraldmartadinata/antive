"""Adapt the local models to editable transaction drafts and independent educational tools."""
from datetime import date
from http.client import HTTPException as ProviderError
import logging
from pathlib import Path
from typing import Annotated
from unicodedata import normalize

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, StrictBool, StringConstraints

from ..parser import preview
from ..rag import RagSettings, request_question, valid_question
from . import extract, risk
from .explain.antive_shap import model
from .explain.contrast import explain_contrast
from .rag import antive_guidance as guide
from .rag.antive_guidance import PurchaseSignals

router = APIRouter(prefix="/api/ai")
logger = logging.getLogger(__name__)
MODEL_ERRORS = (OSError, ValueError, ArithmeticError, KeyError, TypeError, IndexError)


def _explanation(text: str) -> dict | None:
    try:
        report = explain_contrast(text)
    except MODEL_ERRORS:
        logger.warning("SHAP unavailable for this preview.")
        return None
    return {
        "method": report["method"], "groups": report["group_names"], "units": report["units"],
        "contrast": report["contrast"], "decision": report["decision"],
    }


def _installment(slots: dict, original: dict | None, today: date) -> dict | None:
    if not (original or slots.get("method") == "installment" or slots.get("installment_idr")):
        return None
    upfront = original.get("upfront") if original else None
    # The web form combines the down payment and fees. A missing fee is not zero.
    if upfront is None and "dp_idr" in slots and "fees_oneoff_idr" in slots:
        total = slots["dp_idr"] + slots["fees_oneoff_idr"]
        if total <= 10**12:
            upfront = total
    due = slots.get("first_due_date")
    months = slots.get("term_months")
    return {
        "payment": slots.get("installment_idr") or None,
        "months": months if months and months <= 60 else None,
        "first_due": due if due and due > today.isoformat() else None,
        "upfront": upfront,
    }


def _parse(text: str) -> dict | None:
    text = " ".join(normalize("NFKC", text).split())
    if not 0 < len(text) <= 500:
        raise HTTPException(422, "Tulis satu kalimat hingga 500 karakter.")
    if extract.SENSITIVE_INPUT.search(text):
        raise HTTPException(422, "Tulis barang dan harga saja. Hapus PIN, OTP, atau nomor rekening.")
    try:
        model()  # Verify the frozen weights and extractor before suggesting an action.
        return extract.parse(text)
    except MODEL_ERRORS:
        logger.warning("Intent model unavailable. Using manual entry.")
        return None


def predict_intent(text: str) -> str:
    parsed = _parse(text)
    return parsed["intent"] if parsed else "clarify"


def analyze(text: str, today: date) -> dict:
    parsed = _parse(text)

    draft = preview(text, today)
    if not parsed or parsed["intent_reason"] == "model_tidak_tersedia":
        return {**draft, "intent": "clarify", "model": None, "shap": None,
                "question": "Model belum tersedia. Periksa isian secara manual.",
                "requires_confirmation": True, "transaction_written": False}

    slots = {name: field["value"] for name, field in parsed["slots"].items() if field["status"] == "known"}
    label = parsed["intent"]
    reason = parsed["intent_reason"]
    uncertain = reason in {"transaksi_perlu_konfirmasi", "lebih_dari_satu_kejadian",
                           "pascabeli_perlu_konfirmasi", "waktu_atau_status"}
    item = slots.get("item") or draft["item"]
    price = slots.get("price_idr") or None
    terms = _installment(slots, draft["installment"], today)
    if uncertain:
        item, price, terms = "", None, None
    question = None
    if label == "clarify":
        question = ("Pastikan siapa yang membayar dan apakah uangnya sudah keluar."
                    if uncertain else "Ini baru rencana atau sudah kamu bayar?")
    return {
        **draft, "intent": label,
        "item": (item[:1].upper() + item[1:])[:100], "price": price,
        "installment": terms, "question": question, "reason": reason,
        "model": "V4", "shap": _explanation(text),
        "confirm_price": "konfirmasi_harga_setelah_diskon" in parsed["notes"],
        "requires_confirmation": True, "transaction_written": False,
    }


def purchase_guidance(signals: PurchaseSignals, settings: RagSettings | None = None) -> dict:
    tip = {**guide.template_for(signals), "mode": "template", "version": guide.VERSION}
    if settings is None:
        return tip
    facts = {
        "butuh_segera": signals.urgent, "tekanan_promo": signals.pressure,
        "tagihan_terdampak": signals.bill_gap, "setoran_tabungan_terdampak": signals.goal_gap,
        "rincian_cicilan_belum_lengkap": signals.missing_installment,
    }
    try:
        text = request_question(settings, tip["context"], tip["sources"][0]["summary"], facts)
    except (OSError, ProviderError, ValueError, KeyError, IndexError, TypeError, AttributeError):
        return {**tip, "reason": "provider_error"}
    if not valid_question(text, tip["context"]):
        return {**tip, "reason": "invalid_question"}
    return {**tip, "mode": "rag", "text": text}


class SearchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class ScenarioEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid")
    planned: StrictBool | None = None
    urgency: StrictBool | None = None
    social_pressure: StrictBool | None = None
    compared: StrictBool | None = None
    replacement: StrictBool | None = None
    budgeted: StrictBool | None = None


class ScenarioRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    experimental: StrictBool = False
    evidence: ScenarioEvidence


@router.get("/connect.js", include_in_schema=False)
def connector():
    return FileResponse(Path(__file__).with_name("connect.js"), media_type="text/javascript")


@router.get("/topics")
def topics():
    return [{**topic, **guide.topic_card(topic["id"])} for topic in guide.topic_options()]


@router.post("/search")
def search(request: SearchRequest):
    return guide.answer(request.text)


@router.post("/intent-shap")
def intent_shap(request: SearchRequest):
    parsed = _parse(request.text)
    if not parsed or parsed["intent_reason"] == "model_tidak_tersedia":
        raise HTTPException(503, "Model belum tersedia.")
    report = _explanation(request.text)
    if report is None:
        raise HTTPException(503, "Penjelasan untuk teks ini belum tersedia.")
    return {"model": "V4", "intent": parsed["intent"], "reason": parsed["intent_reason"], "shap": report}


@router.post("/scenario")
def scenario(request: ScenarioRequest):
    try:
        return risk.predict(request.evidence.model_dump(), demo=request.experimental)
    except MODEL_ERRORS as exc:
        raise HTTPException(503, "Model simulasi belum tersedia.") from exc
