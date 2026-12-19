"""Experimental U3. May abstain on U2 expense suggestions; never creates one."""
from __future__ import annotations

import re
import unicodedata

from . import universal_intent as u2

v4, LABELS, MAX_CHARS = u2.v4, u2.LABELS, u2.MAX_CHARS
predict_u2, predict_u1, predict_v4 = u2.predict_intent, u2.predict_u1, u2.predict_v4
audit_amount, audit_amount_u1 = u2.audit_amount, u2.audit_amount_u1

def _rx(pattern):
    return re.compile(r"\b(?:" + pattern + r")\b")


# Stage 1: questions, recall and hearsay. Do not presume a spoken question
# will have a question mark. A forgotten amount is not a forgotten payment.
_INTERROGATIVE = _rx(
    r"apa|apaan|apakah|apa(?:kah)?nya|apain|apa iya|apakah benar|apa enggak|apanya|ngapain|kenapa|knp|"
    r"kok bisa|kok ada|^kok aku|mengapa|kapan|kapankah|terakhir kapan|di mana|dimana|kemana|mana ya|"
    r"gimana|gmn|bagaimana|siapa|siapakah|siapanya|siapaan|"
    r"(?:emang|memang|bener|benar|betul|iya|iyakah|yakin|serius|beneran|seriusan) (?:sih|ya|yah|tuh|kah|kan)|"
    r"(?:bener|benar|betul|iya|yakin|serius|tidak|belum|bukan|nggak|ga|gak|kan) (?:sih|si|sii|ya|yah|yaah|kok|tuh|nih)|"
    r"(?:apa|atau|ato|apa masih|apa udah|atau masih) (?:belum|tidak|bukan|enggak|nominal|rp|jadi|sudah)|"
    r"kah|apa nggak|(?:bayar|transfer|lunas|masuk|keluar|kebayar|tercatat|kepotong|dibayar|tebus|beli)kah|"
    r"(?:harusnya |kok |lah |lho |loh |eh )?(?:emang|emangnya|memangnya|bukannya|masa|masak|masak iya|kok malah) "
    r"(?:aku|sudah|waktu|yang|baru|kemarin|itu|ada|bisa|pernah)|"
    r"(?:jadi|lunas|kebayar|keluar|bayar|transfer|didebet|berhasil|sukses|nyampe|tercatat|kecatet|terdebit|diterima) "
    r"(?:belum|tidak|kah|enggak)|"
    r"(?:ya|yah|yak) (?:kan|tidak|sih|waktu itu|kemarin|baru)|"
    r"(?:ada|ketemu|sudah ada) (?:riwayat|catatan|rekam|rekaman|bukti|konfirmasi|mutasi|jejak)"
)
_DUBIOUS = _rx(
    r"(?:se|sepengetahu|menurut|setahu|seingat|seinget|perasaan|perasaanku|seingatan|setau)(?:ku| aku)|"
    r"seingatku|seingetku|seingat|seinget|kayaknya|kayanya|keknya|kayakna|kyknya|kayak e|"
    r"sepertinya|mungkin|barangkali|rasanya|perasaan|kurasa|kukir[ao]|kirain|tak kira|kupikir|"
    r"(?:aku|rasanya aku) (?:pikir|kira|rasa|merasa|ngerasa|ingat|inget|ingatnya|ingetnya)|"
    r"(?:mau|ingin|cuma|sekadar|sekedar|lagi) (?:tanya|nanya|tau|tahu|ngecek|cek|konfirmasi|mastiin|pastikan)|"
    r"(?:cek|cekin|mastiin|pastiin|pastikan|periksa|lihat|cari) (?:ya|deh|dong|dulu|lagi|bukti|mutasi|riwayat|catatan|transaksi)|"
    r"(?:bisa|boleh) (?:dicek|diperiksa|dikonfirmasi|diingatkan|diingetin)|"
    r"(?:ingat|inget|masih inget|masih ingat) (?:aku|tidak|sudah|nggak|belum|kan|kah|baru|kemarin)|"
    r"(?:aku|tolong|bantu|mohon|coba|boleh|bisa|bisa tolong) (?:bantu )?"
    r"(?:inget|ingat|ingatkan|ingetin|konfirmasi|verifikasi|mastiin|periksa|cek|cekkan|cekin|ngecek|cekkin|periksa lagi|pastiin|pastikan|telusuri)|"
    r"^(?:ingat|ingatkan|ingetin|inget|cek|cekin|cekkin|pastiin|pastikan|verifikasi|konfirmasi|periksa|tanya|nanya|mastiin|cariin|bantu cek)|"
    r"katanya|konon|kata orang|salah ingat|salah inget|salah dengar|kira kira|kurang yakin|"
    r"belum jelas|tidak yakin|gatau|ga yakin|lupa (?:pernah|sudah|tadi|kemarin|aku|bener|jadi|sempat|belum)|"
    r"(?:siapa|kapan|apakah) yang|masih (?:dicek|bingung|ragu|lupa)|"
    r"(?:sudah|belum) (?:tercatat|dicatat|terekam|kecatat|kecatet|direkam|masuk riwayat|masuk catatan)"
)
_VALUE_UNKNOWN = _rx(
    r"(?:nominal(?:nya)?|total(?:nya)?|jumlah(?:nya)?|harga(?:nya)?|harga pastinya|bagian(?:ku| aku)|"
    r"angka(?:nya)?|nilai(?:nya)?|porsiku|persisnya|berapa|jumlah tepatnya) "
    r"(?:(?:aku|sudah|malah|sekarang|masih|tidak|belum) ){0,3}(?:ingat|inget|lupa|tau|tahu)|"
    r"(?:lupa|tidak (?:ingat|inget|tahu|tau|hapal|hafal)) (?:nominal\w*|total\w*|jumlah\w*|harga\w*|angka\w*|berapa|porsiku|bagianku)"
)
_RECALL = _rx(r"lupa|kelupaan|tidak (?:ingat|inget|hapal|hafal|tau|tahu)|belum (?:ingat|inget)|"
              r"inget (?:tidak|belum)|ingat (?:tidak|belum)|ingatanku|memoriku|"
              r"jangan jangan|jangan2|seingatku|seingetku")
_PARTICLES = re.compile(
    r"\b(?:blm|belom|blom|belum|enggak|ngga|nggak|gak|ga|gk|ngak|nggaak|tidak|nda|ndak|"
    r"bukan|betul|bener|benar|kah|engga|g|emang|ya kan|kan)"
    r"(?:\s+(?:ya+|yah|yak|yaah|deh|sih+|si+|tuh|dong|nih|lah|dulu|tadi|barusan|kemarin|lho|loh|bro|kak|kok)){0,4}\s*$"
)

# Stage 2: require the actor of the payment, not the addressee/beneficiary.
_ACT = r"(?:bayar|bayarin|beli|beliin|transfer|gesek|lunas|traktir|talangin|nalangin|nombok|tebus|nutup|cover|tanggung|setor)"
_OTHERS = r"(?:"+u2.u1.OTHER_PERSON+r"|beliau|ia|dianya|orang lain|pacar\w*|atasan\w*|kasir\w*|penjual|pembeli|"
_OTHERS += r"bos\w*|perusahaan|kantor|panitia|sponsor\w*|donatur|seseorang|orang sana|teman\w*|sohib\w*|partner\w*|kawan\w*)"
_SOMEONE_ELSE = _rx(
    r"(?:bukan|bukannya) (?:dari |pakai |milik |yang )?(?:aku|uangku|kartuku|rekeningku|dompetku)|"
    r"(?:cuma|hanya) (?:ikut|nebeng|numpang|nemenin|mencatat|catat|dititipi)|"
    r"(?:pakai|dari|lewat|menggunakan) (?:uang|dompet|cash|kartu|rekening|kantong|saldo)(?:nya)? "
    r"(?:(?:milik|punya|pribadi|debit|kredit) ){0,2}"+_OTHERS+r"|"
    r"(?:rekening|saldo|kartu|kantong|uang|dompet)(?:nya)? (?:orang lain|dia|mereka)|"
    +_OTHERS+r" (?:aku )?(?:(?:yang|sendiri|ternyata|sudah|malah|baru|kemarin|juga|duluan|tadi|akhirnya|langsung|pakai|mau|ikut) ){0,5}"+_ACT+r"|"
    r"(?:dibayar|ditanggung|dibayarkan|dilunasi|ditraktir|dibiayai|ditalangin|dibayarin) "
    r"(?:(?:oleh|sama|pakai|dari|rekening|kartu|uang) ){0,3}(?!(?:aku|sendiri|ku|sendirian|sendiri kok|pakai uang aku)\b)"
    r"(?:dia|mereka|orang|rekening orang|pihak lain|orang lain|[a-z]+ (?:untukku|buatku|untuk aku|buat aku))|"
    r"(?:yang|malah) "+_ACT+r" (?:itu |adalah |semuanya |akhirnya )?"+_OTHERS+r"|"
    r"(?:bukan|bukanlah) (?:aku )?yang "+_ACT
)
# Names are never stored or compared with a name list. Recognize sentence
# positions where another noun is the subject of the verb. Ignore time adverbs.
_SUBJECT = re.compile(
    r"(?:^|(?:^| )(?:baru|kemarin|tapi|ternyata|malah|akhirnya|lalu|terus|bareng|sama|yang|oleh|dari) )"
    r"(?P<actor>[a-z]{2,25}) (?:yang |sudah |baru |kemarin |langsung |sendiri |duluan ){0,3}"+_ACT+r"\b"
)
_NOT_ACTOR = set(("aku ku guw gua gw gue saya sy guwe w kami kita ini itu yang tadi baru kemarin habis sudah "
                  "sekarang kemarin kemaren barusan lalu tadi dulu setelah sesudah sebelum waktu siang sore pagi "
                  "malam semalam pas tengah akhirnya jadi langsung berhasil sukses lunas selesai cuma hanya siap "
                  "sendiri pernah sempat juga terpaksa malah tanpa terus lagi beres habisnya bayar harus ternyata batal bukti tercatat tagihan konfirmasi nanti saja aja katanya lo lu kamu kalian "
                  "makan minum uang uangku biaya kartu saldo dana rekening transaksi tagihan invoice sisa total "
                  "pakai untuk lewat setelah waktu segera kios toko nominal rp idr tunai cash qris dari dan tadi "
                  "beneran benar memang pula pas sempat langsung bareng giliran perlu catat catetin catet hari").split())
_OWNER = re.compile(
    r"\b(?:yang (?:benar benar )?"+_ACT+r"|(?:dibayar|dibayarkan|dilunasi|ditalangi|ditransfer) (?:oleh|sama)|"
    r"(?:pakai|dari) (?:rekening|kartu|uang|kantong|saldo)(?:nya)? (?:punya|milik)) "
    r"(?:kartunya |itu |adalah |ternyata )?(?P<actor>[a-z]{2,25})(?:$| (?:kok|loh|bukan|bukanlah|untukku|buatku|bukan aku|aku cuma)\b)"
)
_SELF = _rx(r"aku (?:sudah |baru |sendiri |yang |kemarin |habis ){0,4}"+_ACT+r"|"
            r"(?:rekening|dompet|uang|kartu|saldo|kantong)(?:ku| aku| sendiri| pribadi) (?:sudah |baru )?(?:keluar|kepotong|terdebit)|"
            r"(?:pakai|dari) (?:rekening|uang|kartu|dompet|kantong)(?:ku| aku| sendiri| pribadi)|"
            r"aku (?:sendiri )?yang (?:bayar|transfer|talangin|lunas|traktir)|"
            r"(?:bagianku|porsiku|jatahku|bagian aku)")
_POLICY = {
    "memory_or_status": "Kamu mau mengecek pembayaran sebelumnya, atau sudah yakin membayar sendiri?",
    "payer_not_verified": "Uang siapa yang keluar? Kalau kamu hanya ikut, tidak perlu mencatat pengeluaran.",
}


def _guard(clean):
    # Evaluate only the final statement after an explicit earlier question.
    # The U2 decision has already screened unresolved '?' and negation.
    tail=clean.rsplit("?",1)[-1].strip()
    s=v4.signals.normalized(tail)
    if not s:
        return "memory_or_status"
    doubtful = _DUBIOUS.search(s)
    # A completed after-the-fact balance check is not a request to check.
    if doubtful and re.search(r"\b(?:baru |sudah |tadi )?aku cek$",s) and _rx(
            r"terdebit|terpotong|keluar|berhasil|sukses").search(s):
        doubtful=False
    if (_INTERROGATIVE.search(s) or doubtful or _PARTICLES.search(s)
            or (_RECALL.search(s) and not _VALUE_UNKNOWN.search(s))):
        return "memory_or_status"
    for clause in re.split(r"[;,.!?…:\n]|\b(?:tapi|tetapi|padahal|melainkan|ternyata)\b",tail,flags=re.I):
        normalized = v4.signals.normalized(clause)
        if _SOMEONE_ELSE.search(normalized):
            return "payer_not_verified"
        owner=_OWNER.search(normalized)
        if owner and owner["actor"] not in _NOT_ACTOR and not _SELF.search(normalized):
            return "payer_not_verified"
        if not _SELF.search(normalized):
            for match in _SUBJECT.finditer(normalized):
                if match["actor"] not in _NOT_ACTOR:
                    return "payer_not_verified"
    return "pass"


def predict_intent(text: str) -> dict:
    """U3 only allows one label change: expense → clarify."""
    out=predict_u2(text)
    out.update(u2_intent=out["intent"],u2_reason=out["reason"],u2_effective_policy=out["policy"],
               u3_policy="pass")
    if out["intent"]=="expense" and out["model_ready"]:
        why=_guard(unicodedata.normalize("NFKC",text).strip())
        if why!="pass":
            out.update(intent="clarify",u3_policy=why,policy=why,reason=why,
                       explicit_cues=[],question=_POLICY[why])
    return out
