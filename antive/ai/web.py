"""Adapt the local models to editable transaction drafts and independent educational tools."""
from datetime import date
from http.client import HTTPException as ProviderError
import logging
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, StrictBool, StringConstraints

from ..rag import RagSettings, request_question, valid_question
from . import drafts, risk
from .explain.antive_shap import model
from .explain.contrast import explain_contrast
from .rag import antive_guidance as guide
from .rag.antive_guidance import PurchaseSignals

router = APIRouter(prefix="/api/ai")
logger = logging.getLogger(__name__)
MODEL_ERRORS = drafts.MODEL_ERRORS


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


def _parse(text: str) -> dict | None:
    try:
        return drafts.checked_parse(text, model)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


def predict_intent(text: str) -> str:
    parsed = _parse(text)
    return parsed["intent"] if parsed else "clarify"


def analyze(text: str, today: date) -> dict:
    try:
        return drafts.analyze(text, today, parse_fn=_parse, explain_fn=_explanation)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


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
    # Use the same full draft adapter as /api/parse, including FX and
    # language routing. Do not explain a model that the app bypassed.
    draft = analyze(request.text, date.today())
    if draft["model"] != "V4" or draft["shap"] is None:
        raise HTTPException(503, "Penjelasan untuk teks ini belum tersedia.")
    report = draft["shap"]
    if report["decision"]["final_intent"] != draft["intent"]:
        raise HTTPException(503, "Jejak penjelasan belum sesuai dengan draf.")
    return {"model": draft["model"], "intent": draft["intent"], "reason": draft["reason"], "shap": report}


@router.post("/scenario")
def scenario(request: ScenarioRequest):
    try:
        return risk.predict(request.evidence.model_dump(), demo=request.experimental)
    except MODEL_ERRORS as exc:
        raise HTTPException(503, "Model simulasi belum tersedia.") from exc
