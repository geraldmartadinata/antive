"""Deterministic extraction for IDR text. Never confirms intent or writes a ledger."""
from decimal import Decimal, InvalidOperation
import re
from unicodedata import normalize

MAX_IDR = 10**12
MONEY = re.compile(
    r"(?<!\w)(?<!\d[.,])(?P<rp>rp\.?\s*|idr\s*)?"
    r"(?P<n>\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:[,.]\d+)?)"
    r"(?:\s*(?P<unit>ribu|juta|rb|jt|k|rupiah)\b)?"
    r"(?!\w|[.,]\d)", re.I)
# Exclude dates, quantities, model/serial numbers, lengths and percentages.
NON_CASH = re.compile(
    r"^\s*(?:%|persen\b|(?:kali|bln|bulan|menit|hari|pcs|buah|porsi|jam|mg|kg|gr|cm|g|ml|gb|tb|inci|inch|x)\b"
    r"|[x×]\s*\d|[/\-]\d)", re.I)
REGULAR = re.compile(r"(?:\b(?:dp|uang muka|ongkir|biaya admin|cicilan|angsuran|admin)|per bulan)\s*[:=]?\s*$", re.I)
BODY = re.compile(r"^\s*(?:/\s*[a-z]+|per\s+[a-z]+\b|[×x]\s*\d)", re.I)
EXTRA_COST = re.compile(
    r"(?:\+|\b(?:belum(?: termasuk)?|tanpa|tambah|plus|sama|di\s*luar))\s*"
    r"(?:ongkir|ongkos kirim|(?:biaya )?admin|pajak|biaya layanan)\b", re.I)
UNIT_RATE = re.compile(
    r"^\s*[,;:]?\s*(?:satu(?:an)?(?:nya)?|perbuah|se(?:porsi|gelas|biji|buah|bungkus|paket|kotak|botol|pasang|lembar|orang|cangkir|mangkok|mangkuk|potong|liter|kilo)|masing[- ]masing|each)\b",
    re.I)
START = re.compile(
    r"^(?:(?:aku|gw|gue|gua|w|saya|sy|tadi|td|hari ini|barusan|baru|sekarang|kemaren|kemarin|kmrn|semalam|smalem|semalem|"
    r"besok|besoknya|bsk|bsok|lusa|pagi|siang|malam|sore|malem|ini|udah|udh|sudah|sdh|habis|abis|usai|"
    r"mau|pengen|pgn|ingin|rencana|berencana|niat|lagi|nanti|ntar|tolong|coba|"
    r"catat|catetin|catet|transaksi|simpan|beli|belanja|membeli|bayar|membayar|buat|untuk|"
    r"biaya|minum|makan|jajan|ngemil|pesen|pesan|order|checkout|co|nonton|"
    r"sekitar|total|harga|tunai|cash|pake|pakai|cuma|kalo|kalau|cek|rencananya|"
    r"rencana|ambil|ongkos|catatan|pengeluaran|sebesar|dibayar|sebelum|dulu|tadi)\b[\s,:;.-]*)+", re.I)
END = re.compile(
    r"[,;!?]|\s+(?:barusan|kemarin|kemaren|tadi|td|besok|nanti|ntar|aku|gue|gua|gw|saya|"
    r"beli|dibeli|membeli|sekarang|dibayar|bayar|kebayar|udah|sudah|udh|sdh|habis|"
    r"bisa|gimana|cuman|cuma|doang|aja|enak|banget|pas|dengan|pakai|pake|yang|"
    r"harga|harganya|seharga|senilai|sebesar|tunai|lewat|via|cash|qris|total|totalnya|"
    r"lunas|berhasil|diskon|promo|buat|cicil\w*|angsuran|paylater|paketnya)\b", re.I)


def parse_fields(text: str) -> tuple[str, int | None]:
    clean = " ".join(normalize("NFKC", text).split())
    values = []
    cuts = []
    malformed = bool(EXTRA_COST.search(clean))
    for token in MONEY.finditer(clean):
        before, after = clean[:token.start()], clean[token.end():]
        number, unit = token["n"], (token["unit"] or "").lower()
        marker = bool(unit or token["rp"])
        if NON_CASH.search(after) and not BODY.search(after):
            continue
        if before.endswith(("-", "−")) or re.search(r"\d[/\-]\s*$",before):
            continue
        if not marker and "." not in number and len(number) < 4:
            continue
        if not marker and re.fullmatch(r"(?:19|20)\d{2}", number):
            continue
        if not marker and re.search(r"\b(?:model|tipe|tahun|nomor|kode|rtx|gtx|id|seri)\s*$", before, re.I):
            continue
        if re.search(r",\d{3,}$",number):
            malformed = True  # Rp25,000: ambiguous decimal vs thousands separator.
            continue
        if re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?", number):
            if unit in ("juta","jt","rb","k","ribu"):
                malformed = True  # e.g. "1.500 jt": ambiguous grouping
                continue
            number = number.replace(".", "")
        try:
            value = Decimal(number.replace(",", "."))
            if unit in ("ribu", "rb", "k"):
                value *= 1000
            elif unit in ("juta", "jt"):
                value *= 1_000_000
        except InvalidOperation:
            malformed = True
            continue
        if value != value.to_integral_value() or not (1 <= value <= MAX_IDR):
            malformed = True
            continue
        if not marker and value < 1000:
            continue
        cuts.append((token.start(), token.end()))
        if (REGULAR.search(before) or BODY.search(after) or UNIT_RATE.search(after) or
                re.search(r"\b(?:satu(?:an)?nya|se(?:porsi|gelas|biji|buah|bungkus|paket|kotak|botol|pasang|lembar|orang|cangkir|mangkok|mangkuk|potong|liter|kilo))\s*[:=]?\s*$",before,re.I) or
                re.search(r"(?:@|(?:\bx|×)|\bper\s+[a-z]+|\bsatuan|\bmasing[- ]masing)\s*[:=]?\s*$",before,re.I)):
            # Never present an item subtotal, fee, or ambiguous unit rate as the expense total.
            malformed = True
            continue
        values.append(int(value))
    amount = values[0] if len(values) == 1 and not malformed else None
    # Prefer the portion before the amount; fall back to the portion after it.
    parts = [clean] if not cuts else [clean[:cuts[0][0]], clean[cuts[0][1]:]]
    title = ""
    for part in parts:
        part = START.sub("", part.strip(" :;,.!?-"))
        part = END.split(part, maxsplit=1)[0].strip(" :;,.!?-")
        if part and any(ch.isalpha() for ch in part):
            title = (part[:1].upper() + part[1:])[:100]
            break
    return title, amount


def model_ready():
    try:
        from ml.intent import load
        return load() is not None
    except (ImportError, OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError):
        return False


def interpret(text):
    title, amount = parse_fields(text)
    ready = model_ready()
    label, reason, inferred = "clarify", "unavailable", False
    if ready:
        try:
            from ml.intent import analyze
            decision = analyze(text)
            label = decision["intent"]
            reason = decision.get("reason", "model")
            inferred = bool(decision.get("inferred"))
            if label not in {"purchase", "expense", "clarify"} or reason == "unavailable":
                raise ValueError("Model tidak tersedia.")
        except (ImportError, OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError):
            ready, label, reason, inferred = False, "clarify", "unavailable", False
    money = f"Rp{amount:,}".replace(",", ".") if amount else ""
    if not ready:
        question = "Model tidak tersedia. Pilih jenis transaksi secara manual."
    elif label == "expense":
        question = (f"Kamu yang bayar {money}? Konfirmasi dulu sebelum dicatat." if money
                    else "Kamu yang bayar? Isi jumlah yang benar sebelum mencatat.")
    elif label == "purchase":
        question = ("Cek harga dan nama barang sebelum membandingkan pilihan." if amount
                    else "Berapa harga tunai barang yang ingin kamu beli?")
    else:
        question = "Ini rencana belanja, pengeluaran yang sudah kamu bayar, atau bukan keduanya?"
    return {"title":title,"amount_idr":amount,"intent":label,"question":question,
            "inferred":inferred,"reason":reason,"requires_confirmation":True,
            "transaction_written":False,"model_ready":ready}

