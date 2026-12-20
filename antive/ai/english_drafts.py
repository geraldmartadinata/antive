"""Bounded English purchase drafts. Suggestions only; no English model or writes."""

from datetime import date, timedelta
from decimal import Decimal
import re


_FLAGS = re.I
_FIRST = r"i(?:['’](?:m|ve|ll|d))?"
_PAST_ACTION = r"(?:bought|purchased|ordered|paid|spent|got|picked up)"
_PLAN_ACTION = r"(?:buy(?:ing)?|purchas(?:e|ing)|order(?:ing)?|get(?:ting)?|replac(?:e|ing)|checkout|check out)"
_PLAN_PREFIX = (
    rf"(?:(?:{_FIRST}\s+)?(?:(?:want|need|plan|intend|hope|would like|(?:am\s+)?(?:going|planning))\s+to|wanna|gonna|"
    r"(?:(?:am|was|been)\s+)?(?:thinking (?:about|of)|looking at|considering)|(?:am\s+)?thinking (?:about|of)\s+getting)|"
    r"i\s+(?:will|might|may|could)|i['’]ll|i['’]d\s+like\s+to)"
)
_HEAD_DATE = r"(?:(?:yesterday|earlier today|this morning|last night|today|tomorrow|next week)\s*,?\s+)?"
_DONE = re.compile(
    rf"^{_HEAD_DATE}(?:(?:i(?:['’]ve| have)?\s+)?(?:just\s+|already\s+|finally\s+)*)"
    rf"(?P<action>{_PAST_ACTION})\b\s+(?!(?:paid|my salary)\b)", _FLAGS,
)
_PLAN = re.compile(
    rf"^{_HEAD_DATE}(?P<head>{_PLAN_PREFIX})(?:\s+(?P<action>{_PLAN_ACTION})\b)?\s+", _FLAGS,
)
_PLAN_HEAD_OPTIONAL = re.compile(r"\b(?:thinking (?:about|of)|looking at|considering)\b", _FLAGS)
_AFFORD = re.compile(rf"^(?:can|could|should|would)\s+i\s+(?:afford(?:\s+to\s+{_PLAN_ACTION})?|{_PLAN_ACTION})\s+", _FLAGS)
_BARE = re.compile(
    r"^(?!(?:i|we|you|he|she|they|is|can|should|what|how|where|when|why)\b)(?P<item>(?:an?\s+|the\s+)?[a-z][\w .()'’\-]{0,45}?)\s+(?:for|costs?|priced at)\s+(?=(?:rp\.?|idr|\$|€|£|¥)?\s*\d)", _FLAGS,
)
_EN = re.compile(
    r"\b(?:i\s+(?:just|already|did|do|want|need|plan|intend|am|will|would|might|haven.t|bought|paid|ordered|purchased|spent|got|have|earned|was|hope)"
    r"|i['’](?:ve|m|d|ll)|yesterday|tomorrow|after payday|on sale|a replacement|a used|my \w+ broke"
    r"|(?:in|on)\s+(?:\w+\s+){0,2}instal+ments?)\b", _FLAGS,
)
_ID_HEAD = re.compile(
    r"^(?:(?:aku|saya|gue|gua|gw|besok|lusa|tadi|kemarin|barusan|udah|sudah|mau|pengen|ingin|rencana|boleh|mending)\b|"
    r"\w+\s+(?:rusak|diskon)\b)", _FLAGS,
)
_HOLD = re.compile(
    r"\b(?:don['’]?t|didn['’]?t|won['’]?t|haven['’]?t|couldn['’]?t|cannot|can['’]?t|never|"
    r"cancel\w*|refund\w*|return(?:ed|ing|ing it)?|pending|unpaid|failed|instead of|unless|not sure whether)\b|"
    r"\bnot\s+(?:buy(?:ing)?|get(?:ting)?|purchas(?:e|ing)|order(?:ing)?|paid|planning|going|intend\w*|"
    r"willing|interested|yet|final|really)\b", _FLAGS,
)
_UNKNOWN_EVENT = re.compile(
    r"^\s*(?:if|imagine|suppose|what if|(?:did|have)\s+i|someone|somebody|he|she|they|"
    r"my\s+(?:friend|partner|family|brother|sister|parent))\b|"
    r"\b(?:changed my mind|not mine|gift from|got it for free|was going to buy)\b", _FLAGS,
)
_ALT = re.compile(r"\b(?:or|versus|vs\.?)\b", _FLAGS)
_OTHER_TX = re.compile(
    rf"(?:[,;.]|\band\b|\bbut\b|\bthen\b|\bhowever\b)\s+"
    rf"(?:(?:i|we|they|she|he|also|just|already|finally|yesterday|today|will|might|want to)\s+)*"
    rf"(?:{_PAST_ACTION}|{_PLAN_ACTION})\b", _FLAGS,
)
_MONEY = re.compile(
    r"(?<![\w.])(?:(?P<prefix>Rp\.?|IDR)\s*)?"
    r"(?P<number>\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d{1,3}(?:\.\d{3}){2,}|\d+(?:\.\d+)?)"
    r"\s*(?P<scale>million|thousand|m|k)?\s*(?P<suffix>IDR|rupiah)?"
    r"(?![\w]|[,.]\d)", _FLAGS,
)
_SMALL = dict(zip("one two three four five six seven eight nine ten eleven twelve".split(), range(1, 13)))
_COUNT = r"(?:\d{1,2}|" + "|".join(_SMALL) + r")"
_TIME = re.compile(rf"\b(?:for|over|across|in|with)\s+({_COUNT}|a)\s*(months?|years?)\b", _FLAGS)
_DIRECT_TIME = re.compile(rf"\b({_COUNT})[- ]months?\s+(?:of\s+)?(?:instal+ments?|financ(?:e|ing)|payment plan)\b", _FLAGS)
_PAID_OVER = re.compile(rf"\b(?:pay(?:ing)?|spread(?:ing)?)(?:\s+(?:it|payments?))?\s+over\s+{_COUNT}\s*(?:months?|years?)\b", _FLAGS)
_INST = re.compile(r"\b(?:instal+ments?|pay\s+monthly|monthly payments?|paylater|financ(?:e|ed|ing)|payment plan)\b", _FLAGS)
_CASH = re.compile(r"\b(?:in cash|cash only|pay(?:ing)? cash|paid cash|up front in full|upfront in full|in full)\b", _FLAGS)
_CASH_DENIED = re.compile(r"\b(?:not|no|rather than|instead of)\s+(?:in\s+)?cash\b", _FLAGS)
_INST_DENIED = re.compile(r"\b(?:no|not|without|rather than)\s+(?:in\s+)?(?:instal+ments?|financing)\b", _FLAGS)
_DP = r"(?:down payment|deposit)"
_FEES = r"(?:admin(?:istrative)? fees?|service fees?|shipping(?: fees?)?|delivery(?: fees?)?|(?:total|all) (?:mandatory |one[- ]off |upfront )?fees?|one[- ]off fees?|fees?)"
_RECURRING = r"(?:subscription(?: fees?)?|recurring fees?|monthly fees?)"
_COMPANY_COST = r"(?:savings|income|salary|budget|balance|discount|cashback|voucher|shipping paid by|old bill|rent|emergency fund)"
_LINK = r"(?:(?:of|is|was|at|are|equals|costs?)\s*)?(?:[:=]\s*)?$"
_BUDGET_AMOUNT = re.compile(
    rf"\b(?:{_COMPANY_COST}\s*{_LINK}|(?:earn(?:ing)?|have|saved|save|receive|got paid|can spend)"
    r"\s*(?:(?:about|around|just|only)\s*)?)$", _FLAGS,
)
_ROLE_CUES = (
    ("dp", re.compile(rf"\b{_DP}\s*{_LINK}", _FLAGS)),
    ("recurring", re.compile(rf"\b{_RECURRING}\s*{_LINK}", _FLAGS)),
    ("fees", re.compile(rf"\b{_FEES}\s*{_LINK}", _FLAGS)),
    ("upfront", re.compile(rf"\b(?:total upfront|upfront total|total up front)(?: cost| payment)?\s*{_LINK}", _FLAGS)),
)
_APPROX = re.compile(r"\b(?:about|around|roughly|up to|at most|no more than|between|from|under|less than)\s*$", _FLAGS)
_CROSSING = re.compile(r"\s*(?:to|[-–—])\s*(?:Rp|IDR|\d)", _FLAGS)
_MONEY_POST_ROLE = (
    ("dp", re.compile(rf"\s*(?:(?:as|for)\s+(?:a|the)\s+)?{_DP}\b", _FLAGS)),
    ("recurring", re.compile(rf"\s*(?:(?:as|for)\s+(?:a|the)\s+)?{_RECURRING}\b", _FLAGS)),
    ("fees", re.compile(rf"\s*(?:for\s+)?{_FEES}\b", _FLAGS)),
)
_PAYMENT_PRE = re.compile(r"\b(?:(?:monthly )?payments?|instal+ments?)\s+(?:of|are|is|at)\s*$", _FLAGS)
_PAYMENT_POST = re.compile(r"\s*(?:per month|a month|every month|monthly|each|instal+ments?)\b", _FLAGS)
_ITEM_STOP = re.compile(
    r"[\s,]+(?:for|costing|costs?|priced at|at|after|before|next|today|yesterday|tomorrow|last night|"
    r"this morning|on sale|in cash|in full|in instal+ments?|with|using|my (?:budget|salary|balance|savings)|already|pay over|paying over|"
    r"cash only|pay cash|price)\b|[;?!]", _FLAGS,
)
_INVALID_ITEM = re.compile(
    r"\b(?:home|advice|help|shop|something|nothing|anything|around|roughly|no more than|"
    r"about|budget|balance|savings|salary|not|know|whether|money|refund|discount|cashback|price|fee)\b",
    _FLAGS,
)
_DATE_TOKEN = r"(\d{4}-\d{2}-\d{2}|today|tomorrow)"
_DUE = re.compile(rf"\b(?:first (?:instal+ment|payment)(?: is)?(?: due)?|first due|payments? start(?:s|ing)?|instal+ments? start(?:s|ing)?)(?: on)?\s+{_DATE_TOKEN}\b", _FLAGS)
_STATED_TOTAL_FEES = re.compile(r"\b(?:total (?:mandatory |one[- ]off |upfront )?fees|all (?:mandatory |one[- ]off |upfront )?fees)\b", _FLAGS)
_SAFE_ZERO_FEES = re.compile(r"\b(?:no|without)\s+(?:any\s+)?(?:upfront |one[- ]off |mandatory )?fees?\b", _FLAGS)
_NO_OTHER_FEES = re.compile(r"\b(?:no|without)\s+(?:any\s+)?(?:other|extra|additional)\s+(?:upfront |one[- ]off |mandatory )?fees?\b", _FLAGS)
_NO_DP = re.compile(rf"\b(?:no|zero|without(?: a)?)\s+{_DP}\b", _FLAGS)


def is_english(text):
    # Preserve common code-switched Indonesian leads, including loan words
    # such as "mau beli sebentar, flash sale / on sale".
    if _ID_HEAD.search(text):
        return False
    return bool(_EN.search(text) or _PLAN.match(text) or _DONE.match(text) or _AFFORD.match(text) or _BARE.match(text))


def _count(value):
    return int(value) if value.isdecimal() else 1 if value.lower() == "a" else _SMALL[value.lower()]


def _amount(match):
    numeral = match["number"].replace(",", "")
    scale = (match["scale"] or "").lower()
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+", numeral):
        if scale:
            return None  # A grouping mark plus shorthand unit is ambiguous.
        numeral = numeral.replace(".", "")
    elif re.fullmatch(r"\d{1,3},\d{3}", match["number"]) and scale:
        return None  # Also don't assume whether Rp1,500m is shorthand/grouping.
    value = Decimal(numeral) * (1_000_000 if scale in ("m", "million") else 1_000 if scale else 1)
    return int(value) if value == value.to_integral_value() and 0 <= value <= 10**12 else None


def _amount_rows(text):
    rows = []
    for match in _MONEY.finditer(text):
        if not (match["prefix"] or match["suffix"]):
            continue
        before, after = text[:match.start()], text[match.end():]
        if _BUDGET_AMOUNT.search(before):
            continue
        role = next((key for key, pattern in _ROLE_CUES if pattern.search(before)), None)
        if role is None:
            role = next((key for key, pattern in _MONEY_POST_ROLE if pattern.match(after)), None)
        if role is None and (_PAYMENT_PRE.search(before) or _PAYMENT_POST.match(after)):
            role = "payment"
        if role is None and re.search(r"\b(?:discount|off|cashback)\b", after[:16], _FLAGS):
            continue
        if _APPROX.search(before) or _CROSSING.match(after) or re.search(r"[-−]\s*$",before):
            val = None
        else:
            val = _amount(match)
        rows.append((match, role or "price", val))
    return rows


def _item_phrase(fragment):
    name = _ITEM_STOP.split(fragment.strip(" .,!?"), maxsplit=1)[0].strip(" .,!?")
    name = re.sub(r"^(?:for|on)\s+", "", name, flags=_FLAGS)
    name = re.sub(r"^(?:a pair of|pair of|a|an|the|some|my|buy|purchase|order|get)\s+", "", name, flags=_FLAGS)
    if (not name or name.lower() in {"it", "this", "that", "them", "these", "those"} or len(name) > 52 or _INVALID_ITEM.search(name) or
            not re.fullmatch(r"[A-Za-z][\w .()'’\-]*", name)):
        return ""
    return name[:1].upper() + name[1:]


def _item(text, rows, lead=None, bare=None):
    if bare:
        return _item_phrase(bare["item"])
    if not lead:
        return ""
    prices = [match for match, role, _ in rows if role=="price" and match.start() >= lead.end()]
    if not prices:
        # A foreign or untagged amount still delimits the item, but is not a price suggestion.
        return _item_phrase(text[lead.end():])
    match = prices[0]
    prefix = text[lead.end():match.start()].strip()
    if prefix.lower() in {"", "for", "a", "an", "the", "some"}:
        # "I paid Rp275,000 for shoes", "spent Rp275,000 on shoes", or
        # "I bought a Rp275,000 pair of shoes". Do not mine the other way around.
        suffix = text[match.end():].lstrip()
        role = re.match(r"^(?:for|on)\s+", suffix, _FLAGS)
        if role:
            return _item_phrase(suffix[role.end():])
        if (lead.groupdict().get("action") or "").lower() in {"paid", "spent"}:
            return ""
        return _item_phrase(suffix)
    return _item_phrase(prefix)


def _due_date(text, today):
    possible = set()
    for match in _DUE.finditer(text):
        symbol = match[1].lower()
        if symbol == "today":
            possible.add(today)
        elif symbol == "tomorrow":
            possible.add(today + timedelta(days=1))
        else:
            try:
                possible.add(date.fromisoformat(symbol))
            except ValueError:
                return None
    if len(possible) != 1:
        return None
    due = next(iter(possible))
    return due.isoformat() if due > today else None  # public budget engine requires a future date


def _affirmed(text, signals):
    for match in re.finditer(r"\b(?:" + signals + r")\b", text, _FLAGS):
        if not re.search(r"\b(?:not|no|without|never|isn['’]t|wasn['’]t)\s+(?:(?:really|actually|a|an|because of|due to|on)\s+){0,4}$",
                         text[:match.start()], _FLAGS):
            return True
    return False


def analyze_english(text, today, *, unsafe_fx=False):
    paid, planned, afford, bare = _DONE.match(text), _PLAN.match(text), _AFFORD.match(text), _BARE.match(text)
    if planned and not planned["action"] and not _PLAN_HEAD_OPTIONAL.search(planned["head"]):
        planned = None
    multi = bool(_OTHER_TX.search(text) or _ALT.search(text) or re.search(r"\b(?:another|plus another)\b",text,_FLAGS))
    hold = bool(_HOLD.search(text) or _UNKNOWN_EVENT.search(text)) or multi or (bool(paid) and "?" in text)
    rows = [] if unsafe_fx else _amount_rows(text)

    def candidate(role, zero=False):
        values = [value for _, field, value in rows if field == role]
        if role == "price" and len(values) != 1:
            return None
        if zero:
            values.append(0)
        return values[0] if values and values[0] is not None and len(set(values)) == 1 else None

    lead = paid or planned or afford
    name = _item(text, rows, lead, bare if not lead else None) if not hold else ""
    if paid and paid["action"].lower() == "got" and (not name or not candidate("price")):
        paid = None   # "got" alone is not evidence of a completed purchase.
    if paid and re.search(r"\b(?:deposit|down payment|part payment|partial payment)\b",
                           text[paid.end():],_FLAGS) and not re.search(r"\bpaid in full\b",text,_FLAGS):
        if re.search(r"^\s*(?:a|the|my)?\s*(?:deposit|down payment|part payment|partial payment)\b",
                     text[paid.end():],_FLAGS):
            paid = None  # A deposit is not a completed purchase.
            name = ""
    label = "expense" if paid and name and not hold else "purchase" if (planned or afford) and not hold else "clarify"
    price = candidate("price") if not hold and (name or label != "clarify") else None
    payment = candidate("payment") if not hold else None
    installment = bool(_INST.search(text) or _PAID_OVER.search(text) or
                       (_TIME.search(text) and payment is not None)) and not _INST_DENIED.search(text)
    cash = bool(_CASH.search(text) or re.search(r"\d[\d,.]*(?:\s*(?:[mk]|million|thousand))?[,;]?\s+cash[ .!?]*$", text, _FLAGS)) and not _CASH_DENIED.search(text)
    method = ("installment" if installment else "cash") if installment != cash and not hold else None
    terms = None
    dp = candidate("dp", bool(_NO_DP.search(text))) if not hold else None
    fees = candidate("fees", bool(_SAFE_ZERO_FEES.search(text))) if not hold else None
    recurring = candidate("recurring") if not hold else None
    if method == "installment":
        matches = {_count(m[1]) * (12 if m[2].lower().startswith("year") else 1) for m in _TIME.finditer(text)}
        matches.update(_count(m[1]) for m in _DIRECT_TIME.finditer(text))
        matches.update(_count(m[1]) for m in re.finditer(
            rf"\bin\s+({_COUNT})\s+(?:.{{0,35}}?\s+)?\b(?:instal+ments?|monthly payments?)\b",text,_FLAGS))
        months = next(iter(matches)) if len(matches) == 1 else None
        if not months or not 1 <= months <= 60:
            months = None
        upfront = candidate("upfront")
        if dp is not None and fees is not None and dp + fees <= 10**12 and (
                _STATED_TOTAL_FEES.search(text) or _SAFE_ZERO_FEES.search(text) or _NO_OTHER_FEES.search(text)):
            upfront = dp + fees if upfront in (None, dp + fees) else None
        terms = {"payment": payment or None, "months": months, "first_due": _due_date(text, today), "upfront": upfront}

    question = "Is this a purchase plan or have you already paid?" if label == "clarify" else None
    if multi and _ALT.search(text):
        question = "Choose one item and one price before continuing."
    if unsafe_fx:
        question = "Confirm one purchase amount in rupiah before continuing."
    yesterday = label == "expense" and re.search(r"\b(?:yesterday|last night)\b", text, _FLAGS)
    return {
        "intent": label, "item": name, "price": price or None, "payment_method": method,
        "on": today - timedelta(days=1) if yesterday else today, "bucket": "flexible",
        "urgent": _affirmed(text, r"urgent|need it today"),
        "pressure": _affirmed(text, r"flash sale|limited time|fomo|on sale"),
        "installment": terms, "costs": {"down_payment_idr": dp, "one_off_fees_idr": fees, "recurring_idr": recurring},
        "question": question, "reason": "english_explicit_status" if label != "clarify" else "english_needs_confirmation",
        "language": "en", "intent_source": "EN rules", "field_source": "rules", "model": None, "shap": None,
        "confirm_price": bool(price and re.search(r"\b(?:discount|cashback|voucher)\b", text, _FLAGS)),
        "requires_confirmation": True, "transaction_written": False,
    }
