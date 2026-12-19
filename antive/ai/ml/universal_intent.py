"""Antive U2: text-only, read-only routing after the frozen U1/V4 pipeline."""
from __future__ import annotations

import re
import unicodedata

if __package__:
    from .u1_snapshot import universal_intent as u1
    from .amount_audit import audit_amount, audit_amount_u1
else:
    from u1_snapshot import universal_intent as u1
    from amount_audit import audit_amount, audit_amount_u1

v4, LABELS, MAX_CHARS = u1.v4, u1.LABELS, u1.MAX_CHARS
predict_v4, predict_u1 = u1.predict_v4, u1.predict_intent


def _rx(pattern):
    return re.compile(r"\b(?:" + pattern + r")\b")


# Input is normalized by the same frozen V4 map as the underlying classifier.
_CHECK = _rx(
    r"(?:tidak|belum|bukan) (?:ya|yah|sih|sii|tuh|kan|deh|nih)|"
    r"^(?:bener|benar|betul|serius) (?:aku|baru|sudah|kemarin|tadi)|"
    r"apa iya|apa iyah|benerkah|betulkah|benarkah|seriuskah|sudah belum|sudah apa belum|"
    r"(?:benar|bener|betul|yakin|serius) (?:tidak|ngga|nggak|gak|ya|kah|sih|nih)|"
    r"(?:tidak|belum|bukan) (?:ya|yah|sih|sii|tuh|kan|nggak|deh|nih)$|"
    r"(?:benar|bener|betul|serius|iya|yakin) (?:aku|baru|kemarin|sudah|itu|barusan) "
    r"(?:\w+ ){0,25}(?:tidak|bukan|ya|kan|apa|belum)$|"
    r"(?:atau|apa) (?:tidak|belum|bukan)|masa(?:k|knya)? (?:iya|aku|baru|sudah)|"
    r"(?:aku|baru|sudah|kemarin|transaksi|pembayaran) (?:\w+ ){0,25}"
    r"(?:benar|bener|betul|kan|belum|tidak|ngga|kah)(?: ya| sih| nih)?$|"
    r"(?:cek|periksa|mastiin|memastikan|konfirmasi|pastikan|cari tahu) "
    r"(?:dulu |lagi |dong |nih )?(?:bener|benar|apa|apakah|sudah|pembayaran|transaksi|riwayat|bukti)|"
    r"masih (?:ragu|bingung)|kok (?:ada |bisa )?(?:transaksi|tagihan|debit)"
)
_REPORT = _rx(
    r"(?:pembeli|pelanggan|orang lain|orang|konsumen|klien|nasabah|pemesan|dia|mereka) "
    r"(?:(?:sudah|akan|kemarin|lagi|mau|ingin|baru|nanti|yang|harus|kalau|aku) ){0,4}"
    r"(?:bayar|beli|transfer|lunas|setor|nyicil|checkout|cicil|pesan)|"
    r"(?:bayar|transfer|setor|kirim) (?:\w+ ){0,4}(?:ke|kepada) (?:aku|rekeningku|rekening aku)|"
    r"(?:ada|seseorang|entah siapa|orang lain) yang (?:baru |kemarin |sudah )?(?:bayar|transfer|beli|lunas)|"
    r"(?:bukti|notifikasi|notif|pesan|struk|nota) (?:ini |itu |nya |transaksi )?(?:bilang|tertulis|berkata|tertera|katanya|isinya)|"
    r"(?:chat|pesan|sms|kata|katanya|cerita|tulisan|ucapan) (?:dari|dia|pembeli|pelanggan|klien|teman)|"
    r"(?:pesan|chat|sms|nota|struk|tulisan) (?:nya )?(?:ini|berbunyi|tertulis|bilang|isinya)"
)
_NONPERSONAL = _rx(
    u1.OTHER_PERSON + r" (?:aku )?(?:(?:baru|kemarin|lagi|yang|sedang|masih|juga|tadinya|sudah) ){0,4}"
    r"(?:nimbang|menimbang|menimbang nimbang|mikirin|mempertimbangkan|pertimbangkan|"
    r"pertimbangin|mikir|kepikiran|berminat|mau|bayar|transfer|beli|lunas|talangin)|"
    r"(?:dibayar|dilunasi|ditransfer|ditalangi|dibayarin|dibiayai|ditanggung) (?:sama |oleh )?"
    + u1.OTHER_PERSON + r"|(?:pakai|dari) (?:rekening|tabungan|kartu|dompet|uang) (?:milik |punya )?"
    + u1.OTHER_PERSON
)
_PLAN = _rx(
    r"(?:nimbang|nimbang nimbang|menimbang|menimbang nimbang|mikirin|mikir mikir|"
    r"memikirkan|mempertimbangkan|pertimbangin|mempertimbangin|kepikiran|terpikir|pikir pikir|"
    r"berencana|berminat|tertarik|kepengen|pengen|mau|rencana) "
    r"(?:(?:untuk|buat|mau|akan|juga|ikut|jadi|coba|bisa|bakal|ambil|kembali|tetap|langsung|lagi) ){0,3}"
    r"(?:" + u1.PLAN_ACTION + r"|pembelian|membelikan|patungan|urunan|memborong|beliin)"
)
_BLOCK = _rx(
    r"contoh\w*|cuma (?:lihat|tanya|cek)|hanya (?:lihat|tanya|cek)|pernah|bukan|"
    r"tidak (?:lagi |akan |mau |pernah |jadi |ikut )?(?:aku |mau |rencana )?"
    r"(?:akan|lagi|perlu|bayar|beli|transfer|jadi|mau|ambil|nimbang|menimbang|rencana|jadi|kepikiran)|"
    r"belum (?:jadi|bayar|aku bayar|beli|aku beli|transfer|deal|checkout|lunas)|"
    r"akhirnya (?:tidak|skip)|kemarin sempat|sebelumnya|tadinya|terlanjur|tapi (?:batal|urung|tidak jadi)|"
    r"refund\w*|gagal|batal|dibalikin|pending|dibayarin|ditraktir|ditanggung|dibayar oleh|katanya|dia|mereka|"
    r"jangan (?:di)?catat|skip|belum ada charge|hampir|cuma (?:niat|baca)|asal contoh"
)
_OWN_PAID = _rx(
    r"(?:aku (?:sudah|baru|kemarin|habis)|(?:sudah|baru|kemarin|habis) aku|"
    r"aku (?:kemarin|baru) sudah|(?:baru|kemarin) aku sudah) "
    r"(?:langsung |sendiri )?(?:bayar|lunas|transfer|setor|nyetor|bayarin|tebus|talangin)"
)
_FORGOT_VALUE = _rx(
    r"(?:lupa|tidak (?:ingat|hapal|hafal|tau|tahu)) (?:persis |jumlah |berapa )?"
    r"(?:nominal(?:nya)?|angka(?:nya)?|jumlah(?:nya)?|harga(?:nya)?|total(?:nya)?|"
    r"berapa|bagianku|bagian aku|persisnya|porsiku)"
)
_SETTLED_GUARD = _rx(
    r"siapa|kenapa|gimana|mengapa|apakah|mungkin|kayaknya|mau|kalau|andaikan|jika|"
    r"nanti|besok|katanya|ditunda|belum|ragu|entah|yakin|takut|salah|menunggu|dicek|"
    r"tidak (?:jadi|pernah|keluar|berhasil|yakin|ada|mau)|status|gatau|rencana|akan|kapan|terima|"
    r"bisa (?:bayar|transfer)|kemungkinan|harus|semestinya|mesti|manakala|dianggap|janji"
)
_GROUP = _rx(r"patungan|urunan|share bill|split(?: bill)?|total (?:grup|kelompok|bersama)|bagi rata")
_MY_SHARE = _rx(r"bagianku|porsiku|jatahku|shareku|(?:bagian|porsi|jatah|share) aku|"
                r"aku (?:sudah |baru |yang )*(?:talangin|lunas|traktir|bayarin semua)|"
                r"dari (?:rekeningku|uangku|dompetku|kantongku)|bayar sendiri")
_TRACE_QUESTIONS = {
    "do_not_record": "Tidak ada transaksi yang dicatat.",
    "future_not_settled": "Ini pembayaran yang akan datang atau sudah kamu bayar sendiri?",
    "scheduled_action": "Berapa yang rencananya kamu bayar? Pisahkan tagihan berikutnya dari uang yang sudah keluar.",
    "status_not_settlement": "Kamu sedang mengecek riwayat atau sudah yakin uangmu keluar?",
    "reported_not_personal": "Ini rencana atau uang keluar milikmu sendiri, atau cerita tentang orang lain?",
    "group_share_unconfirmed": "Berapa bagian yang sudah kamu bayar sendiri, bukan total kelompok?",
    "considered_action": "Berapa harga tunainya? Kalau dicicil, pisahkan uang muka, tenor dan total biaya.",
    "settled_missing_value": "Berapa yang benar-benar keluar dari uangmu? Cek bukti dulu kalau belum ingat.",
    "settled_own_payment": "Berapa yang benar-benar kamu bayar sendiri saat itu?",
    "contradictory_plan": "Ini masih rencana, sudah dibatalkan, atau sudah kamu bayar sendiri?",
    "untrusted_format": "Tulis ulang tanpa karakter kontrol atau pemformatan tersembunyi.",
}


def _gate_trace(raw, f):
    """Name first effective V4 branch. It never supplies the product decision."""
    if raw == "clarify":
        return raw, "raw_clarify"
    for k in ("unrelated", "mixed", "denial"):
        if f[k]:
            return "clarify", k
    if f["reference"] and not (raw == "purchase" and f["plan_exception"] and not f["uncertain"]):
        return "clarify", "reference"
    if raw == "expense":
        if f["planned_action"] and not (f["recovery"] or f["partial"]):
            ok = f["plan_exception"] and not any(f[k] for k in ("agency","canceled","waiting","inward","rejection"))
            return ("purchase" if ok else "clarify"), "planned_action"
        if f["group"]:
            return "clarify", "group"
        if f["blocker"] or f["own_move"] or (f["canceled"] and not f["recovery"]):
            return "clarify", ("blocker" if f["blocker"] else "own_move" if f["own_move"] else "canceled")
        if (f["gift"] or f["inward"] or f["agency"]) and not f["recovery"]:
            return "clarify", next(k for k in ("gift","inward","agency") if f[k])
        if f["waiting"] and not (f["partial"] or f["fulfilled"] or f["recovery"]):
            return "clarify", "waiting"
        if f["intended"] and not (f["out"] or f["settled"]):
            return "clarify", "intended"
        if not (f["completed"] or f["out"] or (f["direct"] and f["payment"]) or
                (f["consumption"] and f["money"] and (f["past"] or f["settled"]))):
            return "clarify", "no_settlement"
        if f["consumption"] and not (f["money"] or f["payment"] or f["out"]):
            return "clarify", "consumption_only"
    elif f["nonpersonal"] and not (f["direct"] or f["protected_beneficiary"]) and not f["plan_exception"]:
        return "clarify", "nonpersonal"
    elif (f["agency"] or f["waiting"] or f["canceled"] or f["inward"]) and not f["plan_exception"]:
        return "clarify", next(k for k in ("agency","waiting","canceled","inward") if f[k])
    return raw, "pass"


def _apply(text, before, f):
    s = v4.signals.normalized(text)
    last = v4.signals.normalized(text.rsplit("?",1)[-1])
    settled_later = "?" in text and _OWN_PAID.search(last) and not (
        _CHECK.search(last) or u1.QUESTION.search(last) or _BLOCK.search(last))
    quoted = bool(re.search(r"""["“”‘’]|(?<!\w)'[^']+'""", text))
    verification = _CHECK.search(s) or u1.QUESTION.search(s)
    reported = (_REPORT.search(s) or any(_NONPERSONAL.search(v4.signals.normalized(c))
                for c in re.split(r"[;,.!?…\n:]",text)))
    if _rx(r"(?:jangan|tidak (?:perlu|usah)) (?:di)?(?:catat|simpan|masukkan)\w*").search(s):
        return "clarify", "do_not_record"
    if (verification or "?" in text) and not settled_later and (
            before == "expense" or (not f["planned_action"] and verification and f["payment"])):
        return "clarify", "status_not_settlement"
    # Mentioning someone else as the recipient is not proof they paid.
    # A later personal intention may coexist with a prior family purchase.
    personal_plan = _rx(r"aku (?:juga |lagi |masih |sendiri |sedang )?(?:mau|rencana|nimbang|menimbang|mempertimbangkan) "
                         r"(?:ikut |langsung |coba )?" + u1.PLAN_ACTION).search(s)
    if before == "purchase" and not _REPORT.search(s) and not _rx(
            r"(?:dia|katanya|bukan aku|yang bayar|ditanggung|dibayar oleh|yang beli)|"
            +u1.OTHER_PERSON+r" aku (?:juga |lagi |masih |sendiri |sedang )?(?:mau|rencana|nimbang|menimbang|mempertimbangkan) "+u1.PLAN_ACTION
    ).search(s) and (personal_plan or _rx(r"(?:untuk|buat) "+u1.OTHER_PERSON+r" mau aku "+u1.PLAN_ACTION).search(s)):
        reported = False
    if reported and not f["recovery"]:
        return "clarify", "reported_not_personal"
    if (before == "expense" and not (f["out"] or f["settled"] or f["completed"] or _OWN_PAID.search(s))
            and (_rx(r"(?:setiap|tiap|per) (?:tahun|minggu|bulan|hari|bln)|sebulan|bulanan|mingguan|setahun|harian").search(s)
                 or re.search(r"/\s*(?:bulan|bln|minggu|tahun)\b",text,re.I))):
        return "clarify", "future_not_settled"
    if before == "expense" and _GROUP.search(s) and not _MY_SHARE.search(s):
        return "clarify", "group_share_unconfirmed"
    if before == "expense" and _rx(
            r"(?:minggu|bulan|tahun|pekan) (?:depan|mendatang)|besok|lusa|nanti (?:malam|pagi|siang|sore)|"
            r"(?:bulan|minggu|pekan|tahun) yang akan datang").search(s) and not (
            f["completed"] or f["settled"] or _OWN_PAID.search(s) or f["partial"]):
        if _rx(r"aku (?:akan |mau |rencana )?(?:bayar|beli|transfer|lunas)").search(s) and not (
                f["inward"] or f["gift"] or f["uncertain"] or f["agency"] or _BLOCK.search(s)):
            return "purchase", "scheduled_action"
        return "clarify", "future_not_settled"
    considered = _PLAN.search(s)
    if considered and not f["out"] and _rx(
            r"(?:tidak|tak|bukan|belum) (?:lagi |sedang )?(?:nimbang|menimbang|kepikiran|mikirin|mau(?! jual)|tertarik)|"
            r"tapi (?:urung|batal|tidak jadi|tidak mau|sekarang tidak$)|(?:akhirnya|malah) (?:batal|urung|tidak jadi)").search(s):
        return "clarify", "contradictory_plan"
    if before != "clarify" or quoted or _BLOCK.search(s) or any(f[k] for k in (
            "unrelated","mixed","denial","rejection","canceled","recovery","own_move")):
        return before, "pass"
    if considered and not f["out"] and not _OWN_PAID.search(s) and not _rx(
            r"(?:sudah|kemarin|baru) (?:aku )?(?:bayar|transfer|beli|pesan|lunas|checkout)|"
            r"yang mau|mau jual|masih diproses|riwayat|checkout gagal|titip|dibelikan|sudah punya|"
            r"pernah|belum bayar|simulasi soal|seandainya dulu|ingin tahu|disuruh").search(s):
        if not (f["gift"] or f["agency"] or f["inward"]) or (
                _rx(r"aku mau (?:ikut )?(?:patungan|urunan)").search(s) and not f["inward"]):
            return "purchase", "considered_action"
    # Recovery never infers the payer from consumption or a price. Forgetting
    # the value is distinct from not knowing whether the payment occurred.
    if (not _OWN_PAID.search(s) or verification or "?" in text or _SETTLED_GUARD.search(s)
            or f["agency"] or f["gift"] or f["group"] or f["nonpersonal"]):
        return before, "pass"
    if f["inward"] and not (_rx(r"(?:honor|gaji|bonus|upah) (?:pertama |aku )?(?:turun|cair) aku (?:sudah|baru) bayar").search(s)
                             and not _rx(r"ke aku|ditransfer|menerima|balik|kembali|diterima").search(s)):
        return before, "pass"
    if _FORGOT_VALUE.search(s) and not _rx(
            r"lupa (?:apa|apakah|siapa|sudah|belum|kapan|bayar)|masih (?:pending|proses)|belum (?:ada|keluar)|"
            r"tidak (?:ingat|tahu|tau) (?:sudah|siapa|apa|apakah|bayar)|minta|disuruh").search(s):
        return "expense", "settled_missing_value"
    if not f["uncertain"] and not f["waiting"] and f["out"] and f["money"] and f["direct"]:
        return "expense", "settled_own_payment"
    return before, "pass"


def predict_intent(text: str) -> dict:
    """Only public inference entry point. No amount, identity, logging or storage."""
    unsafe = isinstance(text,str) and len(text)<=MAX_CHARS and any(
        unicodedata.category(c) in ("Cc","Cf","Cs","Zl","Zp") and c not in "\r\n\t" for c in text)
    result = predict_u1("" if unsafe else text)
    before = result["intent"]
    result.update(u1_intent=before, u1_policy=result["policy"], u1_reason=result["reason"],
                  v4_gate="not_scored", u2_policy="pass")
    if not result["model_ready"]:
        if unsafe:
            result.update(policy="untrusted_format", reason="untrusted_format", u2_policy="untrusted_format",
                          question=_TRACE_QUESTIONS["untrusted_format"])
        return result
    clean = unicodedata.normalize("NFKC",text).strip()
    flags = v4.event(clean)
    expected, gate = _gate_trace(result["threshold_intent"], flags)
    if expected != result["prior_intent"]:
        raise ArithmeticError("Frozen V4 gate and trace disagree")
    label, why = _apply(clean, before, flags)
    result.update(v4_gate=gate, u2_policy=why)
    if why != "pass":
        result.update(intent=label, policy=why, reason=why, question=_TRACE_QUESTIONS[why],
                      explicit_cues=u1._cue(clean,label))
    return result
