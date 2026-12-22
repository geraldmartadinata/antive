"""Spot an already-paid purchase without the V4 weights, for the public site.

Reuses the event cues and vetoes that run after V4, and adds a stricter positive cue:
a completed-time word must come before the buying or paying verb, with no plan in the
sentence. A match only changes the message shown. It never records an expense.
"""
import re
from unicodedata import normalize

from .ml.antive_intent.signals import event, gate, normalized
from .ml.guarded import _guard

_VERB = (r"(?:beli|bayar|checkout|jajan|makan|minum|ngopi|sarapan|pesan|tebus|transfer|langganan|"
         r"top up|isi (?:bensin|pulsa)|servis)")
_DONE = re.compile(
    r"\b(?:sudah|baru|tadi|kemarin|habis) (?:(?:aku|aja|saja|sudah|baru|tadi|kemarin|langsung|sempat|juga|"
    r"pagi|siang|sore|malam|ini|itu) ){0,4}" + _VERB + r"\b"
    r"|\b(?:kebeli|terbeli|kebayar|terbayar|lunas)\b"
    r"|\b" + _VERB + r" (?:\w+ ){1,8}(?:kemarin|baru (?:pagi|siang|sore|malam))\b"
)
_PLAN = re.compile(
    r"\b(?:mau|rencana|akan|bakal|calon|kepikiran|incar|ngincer|nabung|tabung\w*|butuh|perlu|besok|nanti|kalau|"
    r"(?:buat|untuk|bisa|boleh|harus|layak|pas) (?:beli|bayar|checkout))\b"
)


def already_paid(text: str) -> bool:
    text = " ".join(normalize("NFKC", text).split())
    # The cue and the verb must share a clause: "sepatu rusak tadi pagi, beli baru" is not a payment.
    done = any(_DONE.search(normalized(part)) for part in re.split(r"[;!?\n]|[,.](?=\s|$)", text))
    return (done and not _PLAN.search(normalized(text))
            and gate("expense", event(text)) == "expense" and _guard(text) == "pass")
