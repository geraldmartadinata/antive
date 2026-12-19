"""Neutral, read-only intent adapter. The fixed V4 core is never a spending authority."""
from __future__ import annotations

import re
import unicodedata

if __package__:
    from . import antive_intent as v4
    from .amount_audit import audit_amount
else:
    import antive_intent as v4
    from amount_audit import audit_amount

predict_v4 = v4.predict_intent       # offline baseline only
MAX_CHARS = v4.base.MAX_CHARS
LABELS = v4.base.LABELS
OTHER_PERSON = (
    r"(?:suami|istri|ibu|bapak|ayah|adik|adek|kakak|anak|nenek|kakek|mama|papa|"
    r"orang tua|ortu|saudara|tim|bos|teman|rekan|klien|pelanggan|pasangan|"
    r"sepupu|mertua|tetangga|dia|mereka|ponakan|tante|om|mbak|mas|pak|bu)(?:ku|nya)?"
)
ACTION = r"(?:bayar|bayarin|beli|beliin|transfer|lunas|setor|nyetor|checkout|talangin|tebus|ambil)"
PLAN_ACTION = (
    r"(?:beli|beliin|belikan|checkout|pesan|ambil|ngambil|cicil|nyicil|"
    r"kredit|kpr|kreditin|mencicil|berlangganan|langganan|upgrade|ganti|"
    r"memesan|menyewa|sewa|tebus|kontrak|ngontrak|bayar)"
)
PREF = r"(?:mau|rencana|berminat|kepikiran|pengin|mikir|mempertimbangkan|pertimbangkan|pertimbangin)"
OTHER_ACTOR = re.compile(
    rf"\b{OTHER_PERSON} (?:aku )?(?:(?:yang|baru|kemarin|sudah|malah|duluan|tadi|mau|lagi|sendiri|belum|ternyata|baru saja) ){{0,5}}{ACTION}\b"
)
QUESTION = re.compile(
    r"\b(?:apakah|apa benar|apa betul|sudahkah|benarkah|apa (?:aku |tadi )?sudah|"
    r"berapa (?:yang |harus |sih |aku )*(?:bayar|keluar|lunas|uang|tagihan)|"
    r"(?:bayar|keluar|tagihan|transfer|lunas) (?:nya |itu )?(?:berapa|brp)|"
    r"apa (?:sudah|belum)|(?:atau|apa) belum|(?:sudah|bayar|transfer) (?:tidak|belum) ya|"
    r"(?:cek|lihat|cari|buka|periksa|baca|cekkan) (?:lagi |di )?(?:riwayat\w*|histori\w*|mutasi\w*|status\w*)|"
    r"kok (?:uang|saldo|rekening|pembayaran|aku harus|aku bayar)|benar tidak|bener tidak|"
    r"siapa (?:yang )?(?:bayar|beli)|(?:coba |tolong )?(?:pastikan|ingatkan) (?:apakah|sudah)|"
    r"udah atau belum|kah tadi|pernah tidak|masuk belum|berhasil belum|sukses belum)\b"
)
POLICY_DENIAL = re.compile(
    r"\b(?:tidak jadi|batal|urung|gagal|refund|ditolak|dihapus|dibalikin|belum tentu|"
    r"belum pasti|ditunda|tidak (?:pernah |bakal |akan |aku )?(?:mau|beli|bayar|pesan|jadi|transfer)|"
    r"tidak (?:keluar|kepotong)|bukan (?:aku|pengeluaran)|(?:di)?batalkan|tidak ada (?:transaksi|pembayaran)|"
    r"tidak usah (?:dicatat|catat)|jangan (?:di)?catat|sekadar contoh|hanya contoh|cuma contoh)\b"
)


def _decision(text: str, prior: str) -> tuple[str, str]:
    """Only conservative text policies beyond V4. Returns final label and intervention."""
    s = v4.signals.normalized(text)
    f = v4.event(text)
    match = lambda p: bool(re.search(r"\b(?:" + p + r")\b", s))
    # Distinguish a dependent beneficiary from the person paying. A question
    # about a past debit or someone's history is not itself a new expense.
    # Do not merge actors across a punctuation boundary ("untuk anak, saya mau...").
    clauses = [v4.signals.normalized(c) for c in re.split(r"[;,.!?…\n:]", text)]
    actor_clause = any(OTHER_ACTOR.search(c) for c in clauses)
    reported_plan = any(re.search(r"\b"+OTHER_PERSON+r" (?:aku )?(?:sendiri |lagi |katanya |yang )*"+PREF+r" (?:sekali |banget |coba |langsung )*"+PLAN_ACTION+r"\b", c) for c in clauses)
    if reported_plan:
        return "clarify", "other_person_plan"
    if prior == "expense":
        # Only a later complete first-person settlement may resolve a prior question.
        followup = v4.signals.normalized(re.split(r"[?？]", text)[-1])
        resolved = (re.search(r"[?？]", text) and re.search(r"\b(?:aku (?:sudah|baru)|sudah aku) "+ACTION+r"\b", followup)
                    and not QUESTION.search(followup))
        if not resolved and (QUESTION.search(s) or re.search(r"[?？]",text)):
            return "clarify", "verify_transaction_first"
        if match(r"salah (?:tagih|debet|debit)|ditolak|transaksi asing|belum (?:ada |terjadi )?(?:debit|pembayaran|keluar)|tidak mengenali|tanpa persetujuan"):
            return "clarify", "disputed_or_unsettled"
        if match(r"(?:kami|kita) (?:yang |sudah |baru |kemarin )*"+ACTION) and not match(r"bagianku|porsiku|bagian aku|aku yang bayar|uangku|rekeningku"):
            return "clarify", "collective_payer"
        if (actor_clause or match(r"(?:dibayar|ditanggung|bayarannya|dibayarkan) (?:oleh |sama |pakai uang )?"+OTHER_PERSON+r"|yang (?:bayar|bayarin|transfer) (?:itu )?"+OTHER_PERSON)) and not f["recovery"]:
            return "clarify", "other_actor"
        if match(r"(?:minta|harus|wajib|diminta|mesti|perlu) (?:aku )?(?:bayar|transfer|setor|melunasi|lunas)") and not match(r"(?:sudah|kemarin|baru) (?:aku )?(?:bayar|transfer|setor|lunas)") and not f["recovery"]:
            return "clarify", "obligation_not_payment"
    if prior == "purchase" and match(r"(?:jam|pukul) berapa|di mana kelas|cara (?:daftar|pesan|cicil|mengajukan)|berapa (?:bunga|denda|harganya)|berapa persen") and not match(PREF+r" (?:aku )?"+PLAN_ACTION):
        return "clarify", "information_not_action"

    # If context is contradictory, leave all recoveries disabled. Any positive
    # recovery below needs an explicit action, not an item name, salary or brand.
    if prior != "clarify" or f["unrelated"] or f["denial"] or f["mixed"] or f["rejection"] or f["canceled"] or f["recovery"] or f["own_move"] or f["gift"] or POLICY_DENIAL.search(s):
        return prior, "pass"
    if actor_clause or match(r"katanya|cerita|kata teman|dia mau|mereka mau|contoh\w*|sekadar (?:cek|tanya)|cuma (?:lihat|tanya|cek)|bukan mau|tanpa beli|hanya (?:tanya|lihat|cek)|skip|belum ada charge|pernah|sudah punya|belum pilih|salah input|sudah pesan|pending|belum bayar|dibayar oleh|belum masuk keranjang"):
        return prior, "pass"
    if any(c in text for c in "\"“”‘’"):
        return prior, "pass"
    # Recover only explicit active first-person outgoing events; no bare
    # nominal, credit limit, future installment, price quote or group total.
    deposit = match(r"dp|uang muka|tanda jadi|biaya admin|cicilan (?:pertama|ke)|angsuran pertama")
    if ("?" not in text and "？" not in text and not QUESTION.search(s)
            and not any(f[k] for k in ("uncertain","group","inward","planned_action"))
            and (not f["value_other"] or deposit)):
        settled = match(
            r"(?:aku (?:sudah|baru|kemarin|habis)|(?:sudah|kemarin|baru) aku) (?:langsung |selesai )?"
            r"(?:nyetor|setor|transfer|bayar|lunas|bayarin|talangin|tebus|membayar|gesek|membayarkan|beresin)"
            r"|aku (?:duluan )?(?:talangin|nalangin) (?:\w+ ){0,8}(?:pakai|dari) (?:uang|dompet|rekening) (?:pribadi|sendiri|aku)"
        )
        partial = deposit
        if settled and (not f["waiting"] or partial) and not match(r"belum|tidak|mau|kalau|bisa (?:bayar|transfer|beli)|cek (?:status|riwayat)|tarik tunai|untuk (?:tabungan|nabung)|rencana|akan|berniat|hampir|ragu|pinjam|terima|ditransfer|pembayaran tertunda|cuma berniat|mungkin|dikembalikan|belum ada"):
            return "expense", "explicit_settlement"
    # A household may explicitly contemplate a purchase even where the
    # source of income is uncertain or has not been received yet.
    planned = match(PREF+r" (?:aku |kami |kita |coba |langsung |banget |ikut |berencana |buat |untuk |pakai |memakai |ambil |pikir |nanti |mulai |bisa |jadi |beneran ){0,3}"+PLAN_ACTION+
                    r"|(?:kalau|layak|bagusnya|sebaiknya|mending|aman|worth it|simulasi|coba hitung) (?:tidak |aku |kami |kita |untuk |buat |dulu |sekarang |ambil |biaya ){0,4}"+PLAN_ACTION+
                    r"|mau dicicil|(?:haruskah|baiknya) (?:aku |kami |kita )?(?:beli|pesan|ambil|checkout)|"
                    r"(?:cek|hitung|itung|simulasi) (?:dari |dampak |biaya |rencana |kalau |aku |rencana )*(?:cicilan|angsuran|kredit|kpr|pembelian)")
    if planned and not match(r"aku sudah (?:bayar|transfer|keluar|beli)|sudah (?:aku )?(?:bayar|beli|transfer|keluar|lunas)|terlanjur|jatuh tempo|punya utang|sudah dicicil|rencana orang|mau jual|berandai|menjual|cerita|gimana cara|bagaimana cara|belum tentu|belum jadi|belum (?:aku )?(?:bayar|checkout)|(?:pembayaran|tagihan) (?:masih |sudah )?(?:diproses|pending)|mau bayar berapa|mesti bayar|statusnya|sudah masuk|sudah diterima") and not f["out"]:
        return "purchase", "explicit_plan"
    return prior, "pass"


def _cue(text: str, label: str) -> list[dict]:
    # Evidence of explicit language only. Ambiguous quotes and third-party
    # attribution never support suggesting an optional social reflection.
    if label != "purchase":
        return []
    s = v4.signals.normalized(text)
    if re.search(r"\b(?:bukan|tanpa|tidak|anti|menolak|dikira|dibilang|bilang|menurut|dia|mereka|katanya|disebut|jangan|tak|kata)\b", s):
        return []
    if re.search(rf"\b{OTHER_PERSON} (?:aku )?(?:(?:yang|juga|baru|sedang|lagi|malah) )*(?:fomo|gengsi|ikut tren|mau)\b", s):
        return []
    return v4.explicit_cues(text)


def predict_intent(text: str) -> dict:
    """One API, no demographic metadata. Never exposes even a candidate amount."""
    ok = isinstance(text, str) and 0 < len(text) <= MAX_CHARS and bool(text.strip())
    if ok:
        text = unicodedata.normalize("NFKC",text).strip()
        ok = (0 < len(text) <= MAX_CHARS and not any(0xD800 <= ord(c) <= 0xDFFF for c in text))
    result = predict_v4(text if ok else "")
    prior, raw, threshold = result["intent"], None, None
    if not ok or not result["model_ready"]:
        label, policy = "clarify", ("invalid_input" if not ok else "model_unavailable")
    else:
        model = v4.load_model()
        scores = v4.scores(text, model)
        raw = LABELS[max(range(len(scores)), key=scores.__getitem__)]
        threshold = v4.base.decide(scores,model["thresholds"])
        label, policy = _decision(text,prior)
    question = {
        "clarify":"Ini baru rencana, sudah kamu bayar sendiri, atau bukan keduanya?",
        "expense":"Kamu sendiri yang sudah membayar? Jika ya, isi jumlah yang benar-benar keluar.",
        "purchase":"Berapa harga tunainya? Kalau dicicil, cantumkan uang muka dan total biaya secara terpisah.",
    }[label]
    if policy == "model_unavailable":
        question = "Model belum tersedia. Gunakan isian manual."
    elif policy == "verify_transaction_first":
        question = "Pembayaran ini benar sudah keluar dari uangmu, atau kamu hanya ingin mengecek status?"
    return dict(intent=label, raw_intent=raw, threshold_intent=threshold, prior_intent=prior,
                policy=policy, reason=policy if policy!="pass" else result["reason"],
                model_ready=result["model_ready"] if ok else False,
                title="", amount_idr=None, amount_mode="manual",
                requires_confirmation=True, transaction_written=False,
                explicit_cues=_cue(text, label) if ok else [], question=question)
