from collections import Counter
from dataclasses import dataclass
import re

SOURCES = (
    {
        "id": "alternatives",
        "title": "Opportunity Cost Neglect",
        "url": "https://doi.org/10.1086/599764",
        "tags": "tagihan anggaran selisih alternatif kebutuhan pengganti harga",
        "evidence": "Eksperimen Frederick dan rekan menunjukkan bahwa mengingat pilihan lain yang dapat dibiayai memengaruhi keputusan pembelian.",
        "prompt": "Kalau barang ini dibeli, pengeluaran mana yang perlu kamu geser?",
    },
    {
        "id": "pressure",
        "title": "Dark patterns in online shopping",
        "url": "https://doi.org/10.1017/bpp.2022.11",
        "tags": "promo tekanan fomo diskon terburu flash sale",
        "evidence": "Sin dan rekan menguji refleksi dan penundaan dalam simulasi belanja dengan tekanan promosi. Hasil bergantung pada bentuk tekanannya.",
        "prompt": "Kalau promonya selesai, apakah barang ini masih ingin kamu beli?",
    },
    {
        "id": "reflection",
        "title": "Impulse Buying: Design Practices and Consumer Needs",
        "url": "https://doi.org/10.1145/3290605.3300472",
        "tags": "refleksi jeda tunggu tujuan belanja penting rencana",
        "evidence": "Dalam survei Moser dan rekan, sebagian peserta menyebut refleksi, batas belanja, dan penundaan sebagai cara mengendalikan pembelian spontan.",
        "prompt": "Kapan kamu akan memakai barang ini? Simpan rencananya jika kamu ingin mengecek lagi setelah pemasukan berikutnya.",
    },
    {
        "id": "installment_terms",
        "title": "Edukasi Konsumen OJK, Triwulan IV 2023",
        "url": "https://www.ojk.go.id/id/Publikasi/E-Magazine/Documents/"
               "Majalah%20Edukasi%20Konsumen%20Triwulan%20IV%202023.pdf#page=17",
        "tags": "cicilan angsuran tenor biaya denda keterlambatan syarat paylater jatuh tempo",
        "evidence": "Panduan OJK mengajak konsumen memeriksa besaran cicilan, aturan keterlambatan, serta hak dan kewajiban sebelum memakai paylater.",
        "prompt": "Sudah tahu besaran cicilan dan biaya yang berlaku? Cek rincian penawarannya sebelum memilih cara bayar.",
    },
)

QUERIES = {
    "urgent": "kebutuhan pengganti harga alternatif",
    "pressure": "promo tekanan fomo diskon",
    "over_budget": "anggaran selisih tagihan alternatif",
    "reflection": "refleksi jeda tunggu rencana",
    "installment": "cicilan syarat biaya jatuh tempo",
}


def search_evidence(query: str, limit: int = 3) -> list[dict]:
    terms = Counter(re.findall(r"[^\W_]+", query.casefold()))
    scored = [(sum((terms & Counter(source["tags"].split())).values()), source) for source in SOURCES]
    return [source for score, source in sorted(scored, key=lambda pair: -pair[0]) if score][:limit]


def retrieve(context: str) -> dict:
    return search_evidence(QUERIES[context], limit=1)[0]


@dataclass(frozen=True)
class PurchaseSignals:
    urgent: bool = False
    pressure: bool = False
    has_installment: bool = False
    missing_installment: bool = False
    purchase_gap: bool = False
    bill_gap: bool = False
    goal_gap: bool = False


def template_for(signals: PurchaseSignals) -> dict:
    context = (
        "urgent" if signals.urgent
        else "installment" if signals.has_installment
        else "pressure" if signals.pressure
        else "over_budget" if signals.purchase_gap or signals.bill_gap
        else "reflection"
    )
    source = retrieve(context)
    message = source["prompt"]
    if context == "urgent":
        message = "Kalau barangnya dibutuhkan segera, coba bandingkan harga pengganti dan lihat tagihan yang akan terdampak."
    return {"text": message, "context": context, "source": {key: source[key] for key in ("id", "title", "url")}}


def explanation(offer, comparison: dict) -> dict:
    cash = comparison["options"][0]
    return template_for(PurchaseSignals(
        urgent=offer.urgent,
        pressure=offer.pressure,
        has_installment=getattr(offer, "installment", None) is not None,
        purchase_gap=bool(cash.get("purchase_gap")),
        bill_gap=bool(cash.get("bill_gap")),
    ))
