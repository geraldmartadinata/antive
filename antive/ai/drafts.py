"""Pure-Python draft runtime shared by the HTTP service and offline browser evaluation."""
import logging
from datetime import date
from unicodedata import normalize

from ..parser import preview
from . import extract
from .currency_fx import inspect_fx, foreign_amount_start
from .english_drafts import analyze_english, is_english
from .explain.antive_shap import model, background
from .explain.contrast import explain_contrast
from .paid_rules import already_paid

logger = logging.getLogger("antive.ai.web")
MODEL_ERRORS = (OSError, ValueError, ArithmeticError, KeyError, TypeError, IndexError)


def capabilities():
    """No guessing from package names. SHAP requires the exact matching frozen weights+reference."""
    try:
        model()
    except MODEL_ERRORS:
        return {"intent_v4": False, "intent_shap": False, "experimental_risk_default": False}
    try:
        background()
        ready = True
    except MODEL_ERRORS:
        ready = False
    return {"intent_v4": True, "intent_shap": ready, "experimental_risk_default": False}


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


def checked_parse(text: str, verify) -> dict | None:
    if not isinstance(text, str) or len(text) > 500:
        raise ValueError("Tulis satu kalimat hingga 500 karakter.")
    text = " ".join(normalize("NFKC", text).split())
    if not 0 < len(text) <= 500:
        raise ValueError("Tulis satu kalimat hingga 500 karakter.")
    if extract.SENSITIVE_INPUT.search(text):
        raise ValueError("Tulis barang dan harga saja. Hapus PIN, OTP, atau nomor rekening.")
    try:
        verify()  # Verify the frozen weights and extractor before suggesting an action.
        return extract.parse(text)
    except MODEL_ERRORS:
        logger.warning("Intent model unavailable. Using manual entry.")
        return None


def _parse(text: str):
    return checked_parse(text, model)


def analyze(text: str, today: date, *, parse_fn=None, explain_fn=None) -> dict:
    if not isinstance(text, str) or len(text) > 500:
        raise ValueError("Tulis satu kalimat hingga 500 karakter.")
    original = " ".join(normalize("NFKC", text).split())
    if not 0 < len(original) <= 500:
        raise ValueError("Tulis satu kalimat hingga 500 karakter.")
    if extract.SENSITIVE_INPUT.search(original):
        raise ValueError("Tulis barang dan harga saja. Hapus PIN, OTP, atau nomor rekening.")
    fx = inspect_fx(original)
    en = is_english(original)
    metadata = {"language": "en" if en else "id", "fx_quote": fx["quote"],
                "fx_status": fx["status"], "fx_reason": fx["reason"]}
    if fx["status"] == "clarify":
        if en:
            return {**analyze_english(original, today, unsafe_fx=True), **metadata}
        item = extract.item_before_foreign_amount(original, foreign_amount_start(original))
        return {"intent": "clarify", "item": (item[:1].upper()+item[1:])[:100], "price": None, "payment_method": None, "on": today,
                "bucket": "flexible", "urgent": False, "pressure": False, "installment": None,
                "costs": {"down_payment_idr": None, "one_off_fees_idr": None, "recurring_idr": None},
                "question": "Konfirmasi satu nominal pembelian dalam rupiah sebelum melanjutkan.",
                "reason": "fx_perlu_konfirmasi", "intent_source": "manual", "field_source": "rules",
                "model": None, "shap": None, "confirm_price": False,
                "requires_confirmation": True, "transaction_written": False, **metadata}

    text = original
    if fx["status"] == "ok":
        text = original[:fx["start"]] + f'Rp{fx["quote"]["idr"]}' + original[fx["end"]:]
    if en:
        draft = analyze_english(text, today)
        if fx["quote"] and draft["price"] != fx["quote"]["idr"]:
            metadata["fx_quote"] = None
        return {**draft, **metadata}

    parsed = (parse_fn or _parse)(text)
    draft = preview(text, today, slots=parsed["slots"] if parsed else None)
    if not parsed or parsed["intent_reason"] == "model_tidak_tersedia":
        if fx["quote"] and draft["price"] != fx["quote"]["idr"]:
            metadata["fx_quote"] = None
        # Without V4, clear wording such as "tadi udah beli" still gets the already-paid notice.
        paid = already_paid(text)
        return {**draft, **metadata, "intent": "expense" if paid else "clarify", "model": None, "shap": None,
                "question": None if paid else "Konfirmasi dulu: ini rencana pembelian atau sudah dibayar?",
                "intent_source": "rules" if paid else "manual", "field_source": "rules",
                "requires_confirmation": True, "transaction_written": False}

    slots = {name: field["value"] for name, field in parsed["slots"].items() if field["status"] == "known"}
    label = parsed["intent"]
    reason = parsed["intent_reason"]
    uncertain = reason in {"transaksi_perlu_konfirmasi", "lebih_dari_satu_kejadian",
                           "pascabeli_perlu_konfirmasi", "waktu_atau_status"}
    item = slots.get("item") or ("" if extract.item_prefix_has_no_fallback(text) else draft["item"])
    price = slots.get("price_idr") or None
    terms = draft["installment"]
    if uncertain:
        item, price, terms = "", None, None
    if fx["quote"] and price != fx["quote"]["idr"]:
        metadata["fx_quote"] = None
    question = None
    if label == "clarify":
        question = ("Pastikan siapa yang membayar dan apakah uangnya sudah keluar."
                    if uncertain else "Ini baru rencana atau sudah kamu bayar?")
        if reason == "pilihan_barang":
            question = "Pilih satu barang dan satu harga untuk dihitung dulu."
    return {
        **draft, **metadata, "intent": label,
        "item": (item[:1].upper() + item[1:])[:100], "price": price,
        "installment": terms, "payment_method": None if uncertain else draft["payment_method"],
        "question": question, "reason": reason, "intent_source": "V4+guards", "field_source": "rules",
        "model": "V4", "shap": (explain_fn or _explanation)(text),
        "confirm_price": "konfirmasi_harga_setelah_diskon" in parsed["notes"],
        "requires_confirmation": True, "transaction_written": False,
    }
