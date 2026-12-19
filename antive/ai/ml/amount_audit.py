"""IDR diagnostics only. Never prefill, store, or approve a charge from this API."""
from __future__ import annotations

import re
import unicodedata

if __package__:
    from .u1_snapshot import amount_audit as old
else:
    from u1_snapshot import amount_audit as old

audit_amount_u1 = old.audit_amount

# A quoted payment rate is not the cash price, loan principal, or cost of debt.
_DEBT = re.compile(r"\b(?:(?:di|men)?cicil\w*|nyicil\w*|kredit\w*|kpr|kpa|pay\s?later|"
                   r"pinjol|utang|hutang|angsuran\w*|tenor\w*|dp|uang muka|down payment|pelunasan)\b")
_RATE = re.compile(
    r"/\s*(?:bulan|minggu|tahun|hari|bln|month|mo)\b|\b(?:per|tiap|setiap)\s*"
    r"(?:bulan|minggu|tahun|hari|bln|month|mo)\b|\b(?:sebulan|seminggu|bulanan|mingguan|"
    r"setahun|tahunan|sehari|harian|perbulan|perbln|tenor\w*|kali cicil)\b|\d+\s*[x×]\b"
)
_NONMONEY = re.compile(
    r"(?<!\w)\d+(?:[.,]\d+)*\s*(?:(?:ribu|juta)\s*)?(?:kwh|wh|[mk]?w(?:att)?|[km]?v(?:olt)?|"
    r"[mgkt]b(?:ps)?|mah|ah|[km]?hz|ghz|[kmc]?m(?:2|3)?|mili|kg|gram|g|mg|ml|liter|cc|"
    r"px|fps|rpm|dpi|mp|inci|inch|kpa|kva|va|[kmg]?ohm|kelvin|orang|langkah|kalori)\b"
)
_NOTATION = re.compile(
    r"\b(?:rp|idr)\.?\s*\d+(?:[.,]\d+)*(?:\s*(?:k|rb|ribu|jt|juta))?\s*rupiah\b|"
    r"\b(?:rp|idr)\.?\s*(?:rp|idr)\.?\s*\d|"
    r"(?:\d|ribu|juta|rupiah)\s*(?:rp|idr)\.?(?!\w)|"
    r"\d\s*(?:k|rb|ribu|jt|juta|rupiah)\s*(?:k|rb|ribu|jt|juta)\b|"
    r"\d\s*rupiah\s*rupiah\b|(?:\d(?:[.,]\d+)?)\s*[eE][+-]?\d+\b|"
    r"(?<!\w)(?:0x[0-9a-f]+|nan|infinity)\b|"
    r"\b(?:kurs|forex|usd|usdt|aud|sgd|cny|inr|thb|myr|jpy|krw|eur|gbp|hkd|btc|eth|yen|dolar|yen|won|ringgit|baht)\b"
)
_SPECS = re.compile(r"\b(?:tv|monitor|video|resolusi|layar|kamera|uhd|ultra hd|projector|proyektor|rekam|render|"
                    r"lari|maraton|marathon|race|fun run|run|jarak|km|pixel|piksel|resistor|kapasitor|ohm|"
                    r"cahaya|lampu|kelvin|rtx|gtx|ryzen|model|seri|tipe|tahun|sku|nomor seri)\b")
_GROUP = re.compile(old.legacy.GROUP + r"|\b(?:patungan\w*|iuran bersama|rame[- ]rame|"
                    r"total (?:grup|kelompok|bersama)|rombongan|tanggung renteng|berombongan)\b")
_PERSON = r"(?:gue|gua|gw|aku|saya|sy|w|ku)"
_SHARE = re.compile(
    r"\b(?:" + old.legacy.PERSONAL + r"|patungan " + _PERSON + r"|urunan " + _PERSON +
    r"|(?:uang|saldo|rekening)(?:ku| "+ _PERSON + r") (?:udah |sudah )?(?:kepotong|keluar|terdebit)|"
    r"(?:aku|gw|gue|saya|gua|sy|w) (?:sendiri )?(?:sudah |udah |tadi |barusan )?(?:bayar|transfer|tf|keluar)"
    r" (?:sendiri|bagianku|bagian sendiri|porsiku))\s*(?:(?:sebesar|total|cuma|adalah|nanti|sendiri|aja|hanya|"
    r"sudah bayar|udah bayar|bayar|kena|:|=)\s*){0,3}("+old.NUMBER+r")(?!\w|[.,]\d)"
)
_COMPONENT = re.compile(r"\b(?:dp|uang muka|cicilan|angsuran|angsur|tanda jadi|down payment|pelunasan)\b")
_PAYMENT = re.compile(r"\b(?:bayar|kubayar|membayar|lunasin|melunasi|setor|nyetor|transfer|kutransfer|tf|byr|trf|"
                      r"keluar|debit|kepotong|didebet|terdebit)\b")
_REVERSAL = re.compile(r"\b(?:refund\w*|dikembalikan|uang balik|uang kembali|dibalikin|ditolak|pending)\b")
_EXPLICIT = re.compile(r"\b(?:gagal|batal|refund\w*|ditolak|dibayarin|ditanggung|dipinjamin|gak jadi|"
                       r"belum bayar|dikembalikan|pending|tidak jadi|bukan|dibalikin|harga per|masing masing|"
                       r"harga satuan|per porsi|sepotong|per gelas|termasuk biaya lain|dalam kisaran)\b")
_PRICED = re.compile(r"\b(?:rp|idr)\.?\s*\d|\d\s*(?:k|rb|ribu|jt|juta|rupiah)\b")
_SEPARATE = re.compile(r"\b(?:besok|kemudian|terus|lalu|tambah lagi|transfer lagi|bayar lagi|selebihnya|"
                       r"uang kembali|belum termasuk|lupa|tak tahu|kurang tahu|atau|salah|mungkin)\b")


def audit_amount(text: str) -> int | None:
    """Unserved, conservative candidate amount. The caller still checks intent."""
    if not isinstance(text,str) or not 0 < len(text) <= 500 or any(
            unicodedata.category(c) in ("Cc","Cf","Cs","Zl","Zp") and c not in "\n\r\t" for c in text):
        return None
    s = " ".join(unicodedata.normalize("NFKC",text).casefold().split())
    if (not s or len(s)>500 or _NOTATION.search(s) or re.search(r"\d\s+\d{3}\b",s) or
            any(unicodedata.category(c)=="Sc" for c in s) or
            re.search(r"\d[.,]\d{3}[.,]\d{1,2}\s*(?:rb|ribu|jt|juta|k)\b",s)):
        return None
    # An engineering measurement may accompany an actual IDR price. Only
    # remove it if a separate, marked price remains. Never turn 4K into Rp4.000.
    if _NONMONEY.search(s) and not _GROUP.search(s):
        s = _NONMONEY.sub(" ukuran ",s)
        if not _PRICED.search(s):
            return None
    if _SPECS.search(s):
        s = re.sub(r"(?<!\w)(?<!rp )(?<!idr )(?:[12458]|10|21|42|50|100|[1-9]\d{3,4})\s*k\b"," spesifikasi ",s)
        if not _PRICED.search(s):
            return None
    rate_context = re.sub(r"\b(?:gaji(?:ku)?|upah(?:ku)?|uang saku|jatah(?:ku)?|pendapatan|penghasilan) "
                          r"(?:(?:per|setiap|tiap) (?:hari|minggu|bulan|tahun)|mingguan|bulanan|harian|tahunan)\b"," ",s)
    if _RATE.search(rate_context) and (_DEBT.search(s) or not re.search(r"\b(?:langganan|berlangganan)\b",s)):
        return None
    try:
        parsed = old.PHRASE.sub(old._spell,s).lower()
    except ValueError:
        return None
    parsed = re.sub(r"\b(?:rp\.?|idr)\s*(?=rp\d)","",parsed)
    if _GROUP.search(s):
        # Never divide a group total, assume equal shares, or take an
        # explicitly marked group total as the user's own share.
        if (_EXPLICIT.search(s) or _SEPARATE.search(s) or old.BAD_TERMS.search(s)
                or re.search(old.legacy.BAD,s) or _DEBT.search(s) or _RATE.search(s)):
            return None
        shares = _SHARE.findall(parsed)
        if len(shares) != 1 or re.search(r"\b(?:total|jumlah) (?:kelompok|grup|bersama)\b",parsed[parsed.rfind(shares[0])+len(shares[0]):]):
            return None
        return old._one(shares[0])
    # Contextual nouns and date labels are not separate quoted prices.
    if re.search(r"\b(?:bayar|kubayar|pesan|tebus|beli|talangin|tekor|keluar)\b",s):
        s = re.sub(r"\b(?:bulan (?:ini|depan|lalu)|di (?:awal|akhir) bulan|"
                   r"(?:pakai|dari) saldo (?:pribadi|sendiri)|setelah uang muka (?:klien|pelanggan) masuk)\b"," ",s)
    prior = audit_amount_u1(s)
    if prior is not None:
        if _REVERSAL.search(s):
            return None
        return prior
    if (old.BAD_TERMS.search(s) or re.search(old.legacy.BAD,s) or _EXPLICIT.search(s)
            or _RATE.search(s) or re.search(r"[−–-]\s*(?:rp\s*)?\d|\d+,\d{3}\b",s)
            or re.search(r"\b(?:diskon|cashback|bunga|ongkir|plafon|tenor\w*|belum jelas|"
                         r"saldo|limit|admin|denda|kode|ongkos kirim|total utang|pembayaran tertunda)\b",s)):
        return None
    if _DEBT.search(s):
        # A single directed payment (including a DP) is not a rate. Multiple
        # plausible prices stay blank except for a separated, already paid DP
        # explicitly distinguished from the total quote.
        amounts = [(old._one(m[0]),m) for m in old.TOKEN.finditer(parsed) if old._one(m[0]) is not None]
        if len(amounts)==1 and _PAYMENT.search(s) and _COMPONENT.search(s) and not _SEPARATE.search(s):
            if re.search(r"\b(?:bayar|membayar|kubayar|lunasin|tf|transfer|kutransfer|nyetor|setor) "
                         r"(?:(?:sebesar|untuk|buat|sisa|tagihan|biaya) )?(?:cicilan|angsuran|dp|uang muka|tanda jadi|pelunasan)\b", s):
                return amounts[0][0]
        if (len(amounts)==2 and _PAYMENT.search(s) and old.PAID.search(s)
                and not _SEPARATE.search(s) and re.search(r"[,;]\s*total harga\b",s)):
            head = re.split(r"[,;]\s*total harga\b", parsed)[0]
            if re.search(r"\b(?:bayar|kubayar|transfer|kutransfer|tf|nyetor|setor) (?:dp|uang muka)\b",head):
                vals=[old._one(m[0]) for m in old.TOKEN.finditer(head) if old._one(m[0]) is not None]
                if len(vals)==1 and vals[0]<amounts[1][0]:
                    return vals[0]
        return None
    return None
