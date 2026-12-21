"""Impulse-buying rules shared by the API and mirrored in the browser demo (design/antive-v2/shell.js).

Antive pauses every want by default. Buying before the pause ends needs a reason that describes a real
need; impulse reasons are named so the app can explain them, but they never unlock a purchase.
After a pause ends, buying needs no reason: the user already waited.

The reflection stored with a decision comes from the Cek page's agreement questions
(design/antive-v2/socratic-context.js) plus a mood check on the result page:
  planned: 0-5 agreement with "I planned this purchase"   band: light | reflect | pause
  mood: calm | happy | bored | stressed | tired | rushed
"""
from __future__ import annotations

VALID_REASONS = {"broken", "needed_soon", "health", "planned"}
# Common impulse reasons. They are shown with a gentle explanation and never unlock buying.
IMPULSE_REASONS = {"promo_ending", "just_want", "others_have", "mood"}
MOODS = {"calm", "happy", "bored", "stressed", "tired", "rushed"}
BANDS = {"light", "reflect", "pause"}
MIN_NOTE = 15


class ReasonError(ValueError):
    """The reason does not unlock buying; the message is shown to the user."""


def check_reason(reason: dict | None, reflection: dict | None) -> None:
    """Raise ReasonError unless the reason may unlock an early purchase."""
    if not reason or not reason.get("code"):
        raise ReasonError("Pilih alasan dulu. Belanja ditunda kecuali ada kebutuhan nyata.")
    code = reason["code"]
    if code in IMPULSE_REASONS:
        raise ReasonError("Alasan ini tanda keinginan sesaat. Tunda dulu; kalau setelahnya masih mau, kamu bisa membelinya.")
    if code not in VALID_REASONS:
        raise ReasonError("Alasan tidak dikenal.")
    note = " ".join(str(reason.get("note") or "").split())
    words = [word for word in note.split(" ") if any(ch.isalpha() for ch in word)]
    if len(note) < MIN_NOTE or len(words) < 3 or len(set(note.replace(" ", "").lower())) < 4:
        raise ReasonError("Jelaskan singkat kebutuhannya, minimal satu kalimat.")
    planned = (reflection or {}).get("planned")
    if code == "planned" and isinstance(planned, int) and planned <= 1:
        raise ReasonError("Tadi kamu menjawab belum merencanakan pembelian ini. Pilih alasan lain atau tunda dulu.")


def clean_reflection(raw: dict | None) -> dict | None:
    """Keep only the reflection fields Antive understands."""
    if not isinstance(raw, dict):
        return None
    out = {}
    if raw.get("mood") in MOODS:
        out["mood"] = raw["mood"]
    if raw.get("band") in BANDS:
        out["band"] = raw["band"]
    if isinstance(raw.get("planned"), int) and not isinstance(raw.get("planned"), bool) and 0 <= raw["planned"] <= 5:
        out["planned"] = raw["planned"]
    return out or None
