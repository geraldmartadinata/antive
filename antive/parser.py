import re
from datetime import date, timedelta
from decimal import Decimal
from unicodedata import normalize

from .ai.extract import fields_only

AMOUNTS = re.compile(
    r"(?<![\w.])(?P<rp>rp\.?\s*)?"
    r"(?P<number>\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:[,.]\d+)?)"
    r"(?:\s*(?P<unit>ribu|juta|rb|jt|k)\b)?(?![\w]|[,.]\d)",
    re.I,
)
WANTS = re.compile(r"\b(mau|ingin|pengen|pengin|berencana|rencana|cek|boleh|sanggup|akan|worth it)\b", re.I)
PAST = re.compile(r"\b(tadi|kemarin|barusan|sudah|udah)\b", re.I)
GROUPED = re.compile(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?")


def read_amount(number: str, unit: str) -> int | None:
    if GROUPED.fullmatch(number):
        number = number.replace(".", "")
    value = Decimal(number.replace(",", "."))
    if unit in {"rb", "ribu", "k"}:
        value *= 1000
    elif unit in {"jt", "juta"}:
        value *= 1000000
    if value != value.to_integral_value() or not 0 <= value <= 10**12:
        return None
    return int(value)


NEGATION = re.compile(r"\b(?:tidak|bukan|tanpa|nggak|ngga|enggak|gak|ga|tak|bkn|ngak)\s+(?:(?:karena|lagi|ada|kena|kejar|mengejar|ikut|tergiur|terpengaruh|sedang|merasa|suka|sedikit|terlalu|terdesak|pakai)\s+){0,3}$", re.I)
PRESSURE = re.compile(r"\b(?:fomo|flash sale|ikut teman|gengsi|promo)\b", re.I)
URGENCY = re.compile(r"\b(?:mendesak|butuh segera|harus hari ini)\b", re.I)


def _asserted(pattern, text):
    # A denial can span a coordinated list, but not a new clause ("tapi ...").
    previous_end = None
    for cue in pattern.finditer(text):
        shared_denial = (previous_end is not None and
                         re.fullmatch(r"\s*(?:,|atau|maupun|dan)\s*", text[previous_end:cue.start()], re.I))
        if not shared_denial and not NEGATION.search(text[:cue.start()]):
            return True
        previous_end = cue.end()
    return False


def missing_fields(draft):
    """Fields required before choosing payment/using the budget engine; unknown is not zero."""
    needed = [key for key in ("item", "price", "payment_method") if not draft.get(key)]
    if draft.get("payment_method") == "installment":
        terms = draft.get("installment") or {}
        needed += [f"installment.{k}" for k in ("payment","months","first_due","upfront") if terms.get(k) is None]
    return needed


def preview(text: str, today: date, *, slots=None) -> dict:
    text = " ".join(normalize("NFKC", text).split())
    slots = fields_only(text) if slots is None else slots
    def val(key):
        row = slots[key]
        return row["value"] if row["status"] == "known" else None
    method = val("method")
    financing = method == "installment"
    price = val("price_idr")
    payment, months = val("installment_idr"), val("term_months")
    months = months if months and 1 <= months <= 60 else None
    due = val("first_due_date")
    due = due if due and due > today.isoformat() else None
    dp, fee = val("dp_idr"), val("fees_oneoff_idr")
    upfront = dp + fee if dp is not None and fee is not None and dp+fee <= 10**12 else None
    # A quoted combined total is distinct from either a fee or a down payment alone.
    marker = re.compile(r"\b(?:total biaya awal|biaya awal total)\s*[:=]?\s*", re.I)
    totals = []
    for match in marker.finditer(text):
        amount = AMOUNTS.match(text, match.end())
        # Ranges, alternatives, approximate values and incomplete quotes need confirmation.
        if not amount or re.match(
            r"\s*(?:[-–—+/%]|hingga\b|sampai\b|s\s*/\s*d\b|atau\b|ato\b|persen\b)",
            text[amount.end():],
            re.I,
        ):
            totals.append(None)
            continue
        totals.append(read_amount(amount["number"], (amount["unit"] or "").lower()))
    if totals:
        quoted = totals[0] if len(set(totals)) == 1 else None
        upfront = quoted if quoted is not None and upfront in (None, quoted) else None

    wants = bool(WANTS.search(text))
    past = bool(PAST.search(text))
    intent = None if wants and past else "purchase" if wants or financing else "expense"
    item = val("item") or ""
    if not item and intent == "expense" and price:
        first = AMOUNTS.search(text)
        fragment = text[:first.start()].strip(" .,?!") if first else ""
        item = re.sub(r"^(?:(?:tadi|kemarin|barusan|aku|saya|sudah|udah|bayar)\s+)+", "", fragment, flags=re.I)
    item = (item[:1].upper() + item[1:])[:100]
    category = "essential" if re.search(r"\b(kos|listrik|obat|sewa|transport|ongkos)\b", text, re.I) else "flexible"
    return {
        "intent": intent,
        "item": item,
        "price": price,
        "payment_method": method,
        "costs": {"down_payment_idr": dp, "one_off_fees_idr": fee, "recurring_idr": val("recurring_idr") if "recurring_idr" in slots else None},
        "on": today - timedelta(days=1) if re.search(r"\bkemarin\b", text, re.I) else today,
        "bucket": category,
        "urgent": _asserted(URGENCY, text),
        "pressure": _asserted(PRESSURE, text),
        "installment": (
            {"payment": payment, "months": months, "first_due": due, "upfront": upfront}
            if financing else None
        ),
    }
