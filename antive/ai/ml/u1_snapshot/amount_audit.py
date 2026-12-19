"""Offline amount diagnostic. NEVER a UI prefill or write authorization."""
from __future__ import annotations
import re
from unicodedata import normalize
if __package__:
    from .antive_intent import money as legacy
else:
    from antive_intent import money as legacy

DIGITS = {w:i for i,w in enumerate("satu dua tiga empat lima enam tujuh delapan sembilan".split(),1)}
WORDS = dict(DIGITS, sepuluh=10, sebelas=11, seratus=100)
WORD = "(?:" + "|".join((*WORDS,"puluh","belas","ratus","ribu","juta","miliar","seribu","sejuta","semiliar")) + ")"
PHRASE = re.compile(r"\b"+WORD+r"(?:\s+"+WORD+r")*\b")
SCALES = dict(miliar=10**9, juta=10**6, ribu=1000)
UNIT = r"(?:ribu|juta|rb|jt|k|rupiah)"
NUMBER = r"(?:rp\.?\s*|idr\s*)?(?:\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:[,.]\d+)?)(?:\s*"+UNIT+r")?"
TOKEN = re.compile(r"(?<![\w.,])"+NUMBER+r"(?!\w|[.,]\d)")
PAID = re.compile(r"\b(?:aku|saya|sy|gue|gua|gw|w|ku)?\s*(?:udah|sdh|sudah|barusan|baru|tadi|td|habis|abis|kemarin)\b")
FINAL = re.compile(
    r"\b(?:bayar (?:semua )?(?:total|akhir|akhirnya)|total(?:nya)? (?:yang )?(?:aku |gue |saya )?(?:bayar|keluar)|"
    r"(?:saldo(?:ku)?|uang(?:ku)?|rekening(?:ku)?) (?:gue |aku |saya |gw |sudah |udah )*(?:kepotong|terpotong|keluar|terdebit)|"
    r"(?:bagianku|porsiku|bagian (?:aku|gue|saya|gw)|shareku))\s*[:=]?\s*("+NUMBER+r")(?!\w|[.,]\d)"
)
BAD_TERMS = re.compile(
    r"\b(?:belum termasuk|tanpa ongkir|plus ongkir|tambah(?:an)? ongkir|ditambah|biaya layanan|belum dihitung|"
    r"belum tau|belum tahu|lupa|gak hafal|ga hafal|ada biaya|sekitar|kisaran|kira kira|per orang|satunya|"
    r"satuannya|promo cashback|masing-masing|per item|seperempat|setengah|separuh|lebih|kurang lebih|refund\w*|"
    r"tunai atau|antara|dollar|usd|kode|rekening nomor|otp|invoice|nomor|negatif|minus)\b|[$€¥£@~≈%+×]|(?:\d\s*[-–]\s*\d)"
)


def _small(parts: list[str]) -> int:
    parts = parts[:]
    n = 0
    if not parts:
        raise ValueError()
    if parts[0] == "seratus":
        n, parts = 100, parts[1:]
    elif len(parts) >= 2 and parts[0] in DIGITS and parts[1] == "ratus":
        n, parts = DIGITS[parts[0]]*100, parts[2:]
    if not parts:
        return n
    if len(parts) == 1 and parts[0] in WORDS and WORDS[parts[0]] < 100:
        return n + WORDS[parts[0]]
    if len(parts) == 2 and parts[0] in DIGITS and parts[1] == "belas":
        return n + 10 + DIGITS[parts[0]]
    if len(parts) in (2,3) and parts[0] in DIGITS and parts[1] == "puluh":
        if len(parts) == 3 and parts[2] not in DIGITS:
            raise ValueError()
        return n+10*DIGITS[parts[0]]+(DIGITS[parts[2]] if len(parts)==3 else 0)
    raise ValueError()


def _spell(m: re.Match) -> str:
    tokens = m[0].split()
    if not any(w in SCALES or (w.startswith("se") and w[2:] in SCALES) for w in tokens):
        return m[0]
    if tokens[0] in SCALES:
        if len(tokens) == 1: return m[0]
        raise ValueError()
    total, cap, chunk = 0, 10**12, []
    for word in tokens:
        if word.startswith("se") and word[2:] in SCALES:
            if chunk: raise ValueError()
            word, chunk = word[2:], ["satu"]
        if word not in SCALES:
            chunk.append(word)
            continue
        factor = SCALES[word]
        if factor >= cap: raise ValueError()
        total += _small(chunk)*factor
        chunk, cap = [], factor
    if chunk:
        # "dua juta lima ratus" can mean 2,000,500 or 2,500,000.
        # Only accept a trailing hundreds component after explicit 'ribu'.
        tail = _small(chunk)
        if cap != 1000 or tail < 100: raise ValueError()
        total += tail
    return "Rp"+f"{total:,}".replace(",",".")


def _one(token: str) -> int | None:
    t=token.strip()
    if not re.search(r"(?:rp|idr|"+UNIT+r")|\d{1,3}(?:\.\d{3})+(?!\d)|^(?!19\d\d$|20\d\d$)\d{4,7}$",t): return None
    return legacy.extract(t)


def audit_amount(text: str) -> int | None:
    """Diagnostics for amount only, not intent/authorization; never infer group share."""
    if not isinstance(text,str) or not 0 < len(text) <= 500: return None
    s=" ".join(normalize("NFKC",text).lower().split())
    if not s or len(s)>500 or BAD_TERMS.search(s) or re.search(legacy.BAD,s): return None
    if re.search(r"\b(?:bukan|tak jadi|batal|ditolak|gagal|belum bayar|dibayarin|direfund)\b",s) and not re.search(r"\b(?:batal|gagal)[^.!?]{0,65}(?:coba lagi|ulang)[^.!?]{0,30}(?:sukses|berhasil)\b",s): return None
    if re.search(r"(?<!\w)[–−-]\s*(?:rp\s*)?\d|\b\d+\s*(?:k|jt|rb|ribu|juta)\s+(?:\d+|"+WORD+r")\b|\b(?:ribu|juta)\s+\d+|[\d.,]+\s*[,]\d{3}\b",s): return None
    try:
        s=PHRASE.sub(_spell,s).lower()
    except ValueError:
        return None
    s=re.sub(r"\b(?:rp\.?|idr)\s*(?=rp\d)","",s)
    if re.search(r"\d{2,}\s*(?:orang|porsi|pcs|buah|paket|unit)\b|(?:\d+|dua|tiga|empat)\s+(?:porsi|gelas|cup|bungkus|paket|buah|unit|pcs)\b",s) and not re.search(r"\btotal(?:nya)?\b",s):
        return None
    finals=FINAL.findall(s)
    if len(finals)==1 and not re.search(r"\b(?:lalu|terus|kemudian|besok|transfer lagi|bayar lagi|tambah lagi)\b",s):
        return _one(finals[0])
    if finals: return None
    if re.search(legacy.GROUP,s) and not re.search(r"\b"+legacy.PERSONAL+r"\b",s): return None
    amounts=[]
    for token in TOKEN.finditer(s):
        val=_one(token[0])
        if val is not None:
            amounts.append((val,token))
    if len(amounts)>1: return None
    if "/bulan" in s or re.search(r"\b(?:dp|uang muka|cicilan|angsuran|cicil|nyicil|per bulan|sebulan|tiap bulan|/bulan|paylater|pinjol|tenor|kredit|sisanya)\b",s):
        if len(amounts)!=1: return None
        v,token=amounts[0]
        if re.search(r"\b(?:plafon|bunga|pinjol|biaya admin|total utang|harga cash|saldo|limit|diskon|per tahun)\b",s): return None
        if PAID.search(s) and re.search(r"(?:setor|nyetor|transfer|tf|bayar|lunas|keluar)",s) and re.search(r"\b(?:dp|uang muka|angsuran|cicilan)\b",s): return v
        if re.match(r"\s*(?:per bulan|tiap bulan|sebulan|/bulan)\b",s[token.end():]) and re.search(r"\b(?:rencana\w*|berencana|mau|pengen|pingin|ingin|niat\w*|kalo|kalau)\b",s): return v
        return None
    if re.search(r"\b(?:ongkir|diskon|cashback|admin|biaya kirim|harga per|satuannya)\b",s): return None
    # Strip non-amount contextual clauses only when no other plausible price
    # occurs. A standalone salary, balance, or budget is never a purchase amount.
    if len(amounts)==1 and re.search(r"\b(?:beli|bayar|pengen|pesen|mau|langganan|sewa|keluar|ambil|cek harga)\b",s):
        s=re.sub(r"\b(?:dari|pakai|pake)\s+(?:uang saku|gaji(?:ku)?|tabungan)(?:\s+(?:pertama|saya|gue|aku))?\b"," ",s)
        s=re.sub(r"\b(?:hitung|cek|itung|berapa|brp)\s+sisa(?:nya)?\s*(?:gaji(?:ku)?|uang(?:ku)?|jajan)?\b|\bsisa\s+(?:brp|berapa|jajan)\b"," ",s)
        s=re.sub(r"\bbulan ini\b"," ",s)
        s=re.sub(r"\b(?:cek|hitung|itung)\s+(?:dulu\s+)?sisa(?:nya)?(?:\s+(?:gaji(?:ku)?|uang(?:ku)?|jajan))?\b"," ",s)
    return legacy.extract(s)
