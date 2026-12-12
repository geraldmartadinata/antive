from dataclasses import dataclass
from http.client import HTTPException
import json
import os
import re
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from .guidance import PurchaseSignals, retrieve, template_for

TASKS = {
    "urgent": ("Tanyakan pilihan pengganti yang tersedia sekarang.", r"pengganti|alternatif|ganti"),
    "installment": ("Tanyakan biaya yang perlu dicek sebelum mengambil cicilan.", r"cicilan|angsuran|biaya|denda"),
    "pressure": ("Tanyakan apakah barang masih ingin dibeli setelah promo habis.", r"promo|diskon|penawaran"),
    "over_budget": ("Tanyakan pengeluaran lain yang perlu digeser jika membeli sekarang.", r"pengeluaran|tagihan|anggaran|biaya"),
    "reflection": ("Tanyakan kapan barang akan dipakai.", r"\b(kapan|dipakai|memakai|digunakan|menggunakan|menunggu|ulang)\b"),
}
SYSTEM = (
    "Tulis satu pertanyaan singkat untuk pengguna dalam bahasa Indonesia sehari-hari. "
    "Gunakan kata kamu. Jawab langsung dengan pertanyaan berdasarkan bukti. Hindari angka, tautan, dan pembuka."
)
FACTS = {
    "butuh_segera": "Barang dibutuhkan segera.",
    "tekanan_promo": "Ada tekanan promo.",
    "tagihan_terdampak": "Ada tagihan yang terdampak.",
    "setoran_tabungan_terdampak": "Ada setoran tabungan yang terdampak.",
    "rincian_cicilan_belum_lengkap": "Rincian cicilan belum lengkap.",
}


@dataclass(frozen=True)
class RagSettings:
    endpoint: str
    model: str
    api_key: str = ""
    timeout: float = 5.0

    @classmethod
    def from_environment(cls):
        endpoint = os.getenv("ANTIVE_RAG_ENDPOINT", "").strip().rstrip("/")
        model = os.getenv("ANTIVE_RAG_MODEL", "").strip()
        if endpoint and model:
            try:
                parsed = urlsplit(endpoint)
            except ValueError:
                return None
            allowed = parsed.scheme == "https" or (parsed.scheme == "http" and parsed.hostname in {"127.0.0.1", "localhost", "::1"})
            if allowed and parsed.hostname and not (parsed.username or parsed.query or parsed.fragment):
                return cls(endpoint, model, os.getenv("ANTIVE_RAG_API_KEY", ""))
        return None


def request_question(settings: RagSettings, context: str, evidence: str, facts: dict) -> str:
    task, _ = TASKS[context]
    situation = " ".join(FACTS[key] for key, value in facts.items() if value)
    payload = {
        "model": settings.model,
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": f"{situation}\nBukti: {evidence}\n{task}".strip()},
        ],
        "max_tokens": 38,
        "temperature": 0,
    }
    headers = {"Content-Type": "application/json"}
    if settings.api_key:
        headers["Authorization"] = f"Bearer {settings.api_key}"
    request = Request(f"{settings.endpoint}/v1/chat/completions", json.dumps(payload).encode(), headers, method="POST")
    with urlopen(request, timeout=settings.timeout) as response:
        content = json.loads(response.read(16384))["choices"][0]["message"]["content"]
    return content.strip()


def valid_question(text: str, context: str) -> bool:
    return (
        20 <= len(text) <= 180
        and len(text.split()) <= 24
        and text.endswith("?")
        and text.count("?") == 1
        and not re.search(r"[\r\n\d<>:\[\]`]|\b(rupiah|persen|terjamin|pasti)\b", text, re.IGNORECASE)
        and bool(re.search(TASKS[context][1], text, re.IGNORECASE))
    )


def purchase_guidance(signals: PurchaseSignals, settings: RagSettings | None = None) -> dict:
    baseline = template_for(signals)
    fallback = {**baseline, "mode": "template"}
    if settings is None:
        return {**fallback, "reason": "generation_disabled"}
    context = baseline["context"]
    evidence = retrieve(context)
    facts = {
        "butuh_segera": signals.urgent,
        "tekanan_promo": signals.pressure,
        "tagihan_terdampak": signals.bill_gap,
        "setoran_tabungan_terdampak": signals.goal_gap,
        "rincian_cicilan_belum_lengkap": signals.has_installment and signals.missing_installment,
    }
    try:
        text = request_question(settings, context, evidence["evidence"], facts)
    except (OSError, HTTPException, ValueError, KeyError, IndexError, TypeError, AttributeError):
        return {**fallback, "reason": "provider_error"}
    if not valid_question(text, context):
        return {**fallback, "reason": "invalid_question"}
    return {**baseline, "mode": "rag", "text": text}
