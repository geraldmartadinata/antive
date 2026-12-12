from collections import Counter
from dataclasses import dataclass
from datetime import date
from functools import lru_cache
import json
from math import exp, isfinite, sqrt
from pathlib import Path
import re
from unicodedata import normalize

from .parser import preview

LABELS = ("clarify", "expense", "purchase")
MODEL_PATH = Path(__file__).with_name("intent-model.json")
NUMBERS = re.compile(r"\d+(?:[.,]\d+)*")
DIRECT_PURCHASE = re.compile(
    r"^(?:(?:aku|saya|gue|gw)\s+)?(?:mau|ingin|pengen|pengin|berencana)\s+(?:beli|pesan|ambil|checkout)\b"
)


def normalized_text(text: str) -> str:
    text = NUMBERS.sub("0", normalize("NFKC", text).casefold())
    return " ".join(text.split())


def character_counts(text: str) -> Counter:
    text = f" {normalized_text(text)} "
    return Counter(text[index:index + width] for width in (2, 3, 4, 5) for index in range(len(text) - width + 1))


@dataclass(frozen=True)
class IntentModel:
    threshold: float
    intercept: list[float]
    features: dict[str, list[float]]

    @classmethod
    def from_data(cls, data: dict):
        if data["schema"] != 1 or tuple(data["labels"]) != LABELS:
            raise ValueError("Unsupported intent model format")
        threshold, intercept, features = data["threshold"], data["intercept"], data["features"]
        if not 0 <= threshold <= 1 or len(intercept) != len(LABELS) or not features:
            raise ValueError("Invalid intent model settings")
        if not all(isfinite(value) for value in intercept) or any(
            len(weights) != 1 + len(LABELS) or not all(isfinite(value) for value in weights)
            for weights in features.values()
        ):
            raise ValueError("Invalid intent model weights")
        return cls(threshold, intercept, features)

    def probabilities(self, text: str) -> tuple[float, ...] | None:
        matched = [(count, self.features[key]) for key, count in character_counts(text).items() if key in self.features]
        norm = sqrt(sum((count * weights[0]) ** 2 for count, weights in matched))
        if not norm:
            return None
        scores = [
            bias + sum(count * weights[0] * weights[index + 1] for count, weights in matched) / norm
            for index, bias in enumerate(self.intercept)
        ]
        biggest = max(scores)
        exponents = [exp(score - biggest) for score in scores]
        total = sum(exponents)
        return tuple(value / total for value in exponents)

    def predict(self, text: str, rule_intent: str | None) -> str:
        if rule_intent is None:
            return "clarify"
        if rule_intent == "purchase" and DIRECT_PURCHASE.match(normalized_text(text)):
            return "purchase"
        probabilities = self.probabilities(text)
        if probabilities is None:
            return "clarify"
        best = max(range(len(LABELS)), key=probabilities.__getitem__)
        return LABELS[best] if probabilities[best] >= self.threshold else "clarify"


@lru_cache(maxsize=1)
def load_model() -> IntentModel | None:
    try:
        return IntentModel.from_data(json.loads(MODEL_PATH.read_text(encoding="utf-8")))
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return None


def predict_intent(text: str) -> str:
    text = text.strip()
    if not text or len(text) > 500:
        return "clarify"
    rule_intent = preview(text, date.today())["intent"]
    model = load_model()
    return model.predict(text, rule_intent) if model else (rule_intent or "clarify")
