"""Antive | local, non-writing conversion of one Indonesian offer into draft fields.

U3 (trained V4 intent + U3 guards) is unchanged. Deterministic normalization of
currency/time is explicitly separate. A known field is a *candidate*, never a
transaction; missing costs do not become zero. No access to accounts or network.
"""
from __future__ import annotations

from collections import defaultdict
import datetime as dt
from decimal import Decimal, InvalidOperation
import re
import unicodedata

from .ml.guarded import predict_intent

FIELDS = (
    "item", "price_idr", "method", "dp_idr", "term_months", "installment_idr",
    "interest_pct", "interest_kind", "fees_oneoff_idr", "recurring_idr",
    "first_due_date", "first_in_upfront", "recurring_first_date"
)
ID_LABELS = dict(zip(FIELDS, (
    "nama barang", "harga total barang", "metode bayar (tunai/cicilan)",
    "uang muka (DP)", "tenor dalam bulan", "nominal angsuran",
    "bunga atau nominal angsuran", "jenis dan periode bunga", "biaya sekali bayar",
    "biaya rutin tambahan", "tanggal angsuran pertama", "apakah angsuran pertama sudah masuk pembayaran awal",
    "tanggal biaya rutin pertama"
), strict=True))
_MAX_IDR = 999_999_999_999
_CASH = r"(?:tunai|cash|kes|lunas kontan|kontan|sekali bayar|bayar penuh|bayar langsung|langsung lunas|noncicilan)"
_INST = r"(?:angsuran|angsur|nyicil|nyicilan|dicicil|diangsur|dinyicil|cicil|cicilan|kredit|mencicil|tenor|angs[.]*|(?:shopee|s|go)?pay[\s-]?later|bnpl|kpr|kreditin|cicilannya|angsurannya)"
_DP = r"(?:dp|d\.p\.?|uang muka|down payment|panjar|tanda jadi)"
_FEE = r"(?:admin(?:istrasi)?|ongkir|ongkos kirim|biaya(?: tambahan| layanan| administrasi| awal| lain(?:nya)?| sekali(?: bayar)?| admin| transaksi| proses| aplikasi| platform| provisi| pasang| jasa| kirim| di muka| penanganan)?|provisi|asuransi(?: awal)?|fee|pajak|ongkos|biaya lain-lain)"
_RECUR = r"(?:langganan|iuran (?:rutin|bulanan)|berlangganan|icloud\+?|icloud plus|subscription|biaya (?:rutin|berulang|per bulan|bulanan)|admin bulanan|asuransi bulanan|perawatan|paket data|kos bulanan|biaya langganan)"
_MONTH = r"(?:bulan|bulanan|bln|month|mo)"
_PERMO = rf"(?:(?:/|per|tiap|setiap)\s*{_MONTH}|bulanan|sebulan)"
_TERM = rf"(?:{_MONTH}|tahun|thn|th|kali|x|×)"
_NOT = r"(?:tanpa|tidak ada|gak ada|nggak ada|ga ada|enggak ada|bebas|gratis|nol|nihil|no|free|zero)"
_MODAL = r"(?:mau|pingin|pengen|ingin|pengin|rencana(?:nya)?|berencana|bakal|akan|pgn|kepingin|kepengen|naksir|berminat|kepikiran|(?:mem)?pertimbangkan|nimbang|niat|tertarik|mikirin|ngincer|berniat)"
_ACTION = rf"(?:beli(?:in)?|membeli|bayar(?:in)?|membayar|mau beli|checkout|check out|co|pesan|ambil|upgrade|ganti|{_INST})"
_DONE = r"(?:tadi|barusan|udah|sudah|dah|sudahku|kemarin|kemaren|lunas|terbayar|dibayar|baru saja|baru aja|abis|habis|baru beli|sempat beli|pernah beli|telah|kelar|semalam|sdh|udh|selesai|terdebit|berhasil)"
_DEC = r"[0-9]+(?:[,.][0-9]+)*"
_UNIT = r"(?:(?:miliar|milyar|miliar|milyard|juta|jtaan|juta-an|jt|jta|j|ribu|rb|rban|k|kilo|rupiah|idr))"
_MONEY = re.compile(
    rf"(?<![\w.,])(?P<cur>rp\.?\s*|idr\s*)?(?P<num>{_DEC})(?:\s*(?P<unit>{_UNIT}))?(?![\w]|[,.][0-9])"
)
_DATE = re.compile(
    r"(?<!\d)(?:(?P<y1>\d{4})-(?P<m1>\d{1,2})-(?P<d1>\d{1,2})|"
    r"(?P<d2>\d{1,2})(?P<sep>[-/])(?P<m2>\d{1,2})(?P=sep)(?P<y2>\d{4})|"
    r"(?P<d3>\d{1,2})\s+(?P<m3>jan(?:uari)?|feb(?:ruari)?|mar(?:et)?|apr(?:il)?|mei|jun(?:i)?|jul(?:i)?|agu(?:stus)?|ags|sep(?:tember)?|okt(?:ober)?|nov(?:ember)?|des(?:ember)?)\.?\s+(?P<y3>\d{4}))(?!\d)"
)
_MONTHS = ("jan", "feb", "mar", "apr", "mei", "jun", "jul", "agu", "sep", "okt", "nov", "des")


def _money(num, unit, cur):
    """ID grouping is '.', fraction is ','. Also accept 1.5jt and Rp1,000,000."""
    unit = unit or ""
    if len(num)>30 or unit in {"jtaan","rban","juta-an"}:
        return None
    scaled = unit not in {"","idr","rupiah"}
    mult = 10**9 if unit.startswith("mi") else 10**6 if unit.startswith("j") else 1000 if scaled else 1
    if not scaled and re.fullmatch(r"[0-9]{1,3}(?:\.[0-9]{3})+(?:,00)?",num):
        num = num.split(",")[0].replace(".","")
    elif not scaled and re.fullmatch(r"[0-9]{1,3}(?:,[0-9]{3}){2,}",num):
        num = num.replace(",","")
    elif scaled and re.fullmatch(r"[0-9]+(?:[,.][0-9]{1,2})?", num):
        num=num.replace(",", ".")
    elif not scaled and cur and re.fullmatch(r"\d+,00",num):
        num = num[:-3]
    elif not num.isdigit():
        return None
    try:
        val = Decimal(num) * mult
    except InvalidOperation:
        return None
    return int(val) if val==int(val) and 0<=val<=_MAX_IDR else None


class _Draft:
    def __init__(self):
        self.candidates = defaultdict(list)
        self.blocks = {}
        self.notes = []
        self.spans = []
    def add(self,field,value):
        if value is None:
            self.block(field,"format_tidak_pasti")
        else:
            self.candidates[field].append(value)
    def block(self,field,why):
        self.blocks[field] = why
    def note(self,why):
        if why not in self.notes:
            self.notes.append(why)
    def val(self,key):
        values=self.candidates[key]
        if key in self.blocks or len(set(values))!=1:
            return None
        return values[0]
    def export(self):
        result={}
        for key in FIELDS:
            val=self.val(key)
            state="known" if val is not None else "ambiguous" if key in self.blocks or self.candidates[key] else "missing"
            result[key]={"status":state, "value":val}
            if state=="ambiguous":
                result[key]["reason"]=self.blocks.get(key,"nilai_berbeda")
        return result


def _dates(s,d):
    for m in _DATE.finditer(s):
        d.spans.append(m.span())
        before=s[:m.start()]
        role = "first_due_date"
        if re.search(rf"\b{_RECUR}\b[^,;]{{0,38}}$",before) and not re.search(r"\b(?:cicil\w*|angsuran\w*)\b[^,;]{0,18}$",before):
            role="recurring_first_date"
        elif not re.search(r"\b(?:tempo|jt tempo|cicilan pertama|angsuran pertama|mulai|bayar pertama|jatuh|debit pertama|tagihan pertama|angsuran ke-?1|cicilan ke-?1|due(?: date)?)\b[^,;]{0,28}$",before):
            continue
        try:
            if m["y1"]:
                date=dt.date(int(m["y1"]),int(m["m1"]),int(m["d1"]))
            elif m["y2"]:
                date=dt.date(int(m["y2"]),int(m["m2"]),int(m["d2"]))
            else:
                name=m["m3"][:3]
                date=dt.date(int(m["y3"]),_MONTHS.index("agu" if name=="ags" else name)+1,int(m["d3"]))
            d.add(role,date.isoformat())
        except ValueError:
            d.block(role,"tanggal_tidak_valid")
    if re.search(r"\b(?:addm|(?:angsuran|cicilan) (?:pertama |ke-?1 )?(?:sudah |ikut |dibayar )?(?:di muka|dimuka|di awal|di depan|termasuk|masuk|terhitung))\b",s):
        d.add("first_in_upfront",True)
    if re.search(r"\b(?:addb|(?:angsuran|cicilan) (?:pertama |ke-?1 )?(?:dibayar )?(?:di akhir|di belakang|bulan depan|belum termasuk|tidak termasuk|terpisah))\b",s):
        d.add("first_in_upfront",False)


def _terms(s,d):
    one_year=r"(?:setahun|satu\s+tahun)"
    finance_term=rf"(?:{_INST}|termin|tenornya|angsurnya)"
    for m in re.finditer(rf"\b{finance_term}\s*(?:selama\s+)?[:=]?\s*({one_year})\b",s):
        d.add("term_months",12)
        d.spans.append(m.span(1))
    if re.search(rf"\b(?:{one_year}\s*(?:atau|ato|sampai|[-–])\s*\d+\s*{_TERM}|\d+\s*{_TERM}\s*(?:atau|ato|sampai|[-–])\s*{one_year})\b",s):
        d.block("term_months","rentang_tenor")
    # Two distinct amounts and explicitly marked repeated payments, not an
    # unlabeled quantity x unit price. The count itself is not a price.
    repeat=rf"\bbayar(?:nya)?\s+(?:rp\.?\s*|idr\s*)?{_DEC}\s*(?:{_UNIT})?\s*(?:[x×]\s*(?P<a>\d{{1,3}})|(?P<b>\d{{1,3}})\s*[x×])\b"
    for m in re.finditer(repeat,s):
        if not any((n["cur"] or n["unit"]) for n in _MONEY.finditer(s[:m.start()])):
            continue
        key="a" if m["a"] is not None else "b"
        d.add("term_months",int(m[key]) or None)
        d.spans.append(m.span(key))
    for m in re.finditer(rf"(?<![\w.,])([0-9]{{1,3}})\s*({_TERM})(?![a-z])",s):
        unit=m.group(2)
        if unit.startswith("x") or unit in ("×","kali"):
            if not re.search(rf"\b(?:{_INST}|{_DP}|bunga)\b",s) and not re.search(r"(?:jt|juta|ribu|rb|rp|k|\d{4,})[,; ]*$",s[:m.start()]):
                continue
        elif re.search(r"\b(?:umur|usia|garansi|pengalaman|sudah|baru|selama ini|yang lalu|tunda|menabung|menabung selama|nabung|langganan|trial|gratis|masa pakai|warranty)\s*$",s[:m.start()]):
            continue
        elif not re.search(rf"\b(?:{_INST}|{_DP}|bunga|termin|tenornya|angsuran|angsurnya)\b",s):
            continue
        d.add("term_months", int(m.group(1))*(12 if unit.startswith("t") else 1) or None)
        d.spans.append(m.span())
    for m in re.finditer(rf"\b(?:tenor(?:nya)?\s*(?:=|:)?\s*|(?:jt|rb|k|juta|ribu|\d)\s*[x×]\s*)([0-9]{{1,3}})(?!\s*(?:{_UNIT}|{_TERM}|%))\b",s):
        if not re.match(r"[.,][0-9]",s[m.end():]):
            d.add("term_months",int(m[1]) or None)
            d.spans.append(m.span(1))
    for m in re.finditer(rf"({_DEC})\s*({_UNIT})\s*[x×]\s*(\d{{1,3}})\b",s):
        if re.search(rf"\b{_INST}\b",s):
            d.add("term_months",int(m[3]) or None)
            d.spans.append(m.span(3))
    if re.search(rf"\b\d+\s*(?:sampai|s/d|s\.d\.|[-–]|atau|ato|/)\s*\d+\s*{_TERM}\b",s):
        d.block("term_months","rentang_tenor")


def _rate(s,d):
    for m in re.finditer(rf"(?<![\w.,])({_DEC})\s*(?:%|persen\b)",s):
        d.spans.append(m.span())
        pre=s[:m.start()]
        post=s[m.end():]
        ctx=pre[-38:]
        nearby=context_label(ctx)
        if nearby in {"dp_idr","fees_oneoff_idr","recurring_idr"} and re.fullmatch(r"0+(?:[,.]0+)?", m[1]):
            d.add(nearby,0)
            continue
        if nearby=="dp_idr" or re.search(rf"\b{_DP}\s*(?:nya)?\s*[:=]?\s*$",pre):
            d.block("dp_idr","dp_persen_perlu_nominal")
            continue
        if nearby in ("fees_oneoff_idr","recurring_idr"):
            d.block(nearby,"biaya_persen_perlu_nominal")
            continue
        if re.search(r"\b(?:diskon|potongan|voucher|cashback|ppn|promosi|pajak|naik|turun)\s*$",pre):
            d.note("konfirmasi_harga_setelah_diskon")
            continue
        if not (re.search(r"\b(?:bunga(?:nya)?|interest|rate|flat|efektif|anuitas|pa|p\.a\.|per bulan|suku bunga)\s*(?:per\s+(?:bulan|tahun))?\s*[:=]?\s*$",ctx) or re.match(r"\s*(?:bunga|flat|efektif|anuitas|p\.a\.|per bulan|per tahun)",post) or re.search(rf"\b{_INST}\b",s)):
            continue
        n=m[1].replace(",",".")
        if n.count(".")>1 or len(n)>8 or re.search(r"(?:-|minus)\s*$",ctx):
            d.block("interest_pct","bunga_tidak_valid")
            continue
        d.add("interest_pct",float(n))
        around=re.split(r"[,;]",ctx[-26:])[-1]+" "+re.split(r"[,;]|\b(?:biaya|admin|angsuran|cicilan|icloud|langganan|dp)\b",post[:32])[0]
        kind=None
        if re.search(r"\bflat\b",around):
            kind="flat"
        elif re.search(r"\b(?:anuitas|annuity)\b",around):
            kind="annuity"
        periods=set()
        if re.search(r"(?:\bper\s*|\bsetiap\s*|/\s*|\btiap\s*)(?:thn|th|tahun|year)\b|\bp\.?a\.?\b|\b(?:setahun|tahunan)\b",around):
            periods.add("year")
        if re.search(_PERMO,around):
            periods.add("month")
        if kind and len(periods)==1:
            d.add("interest_kind",kind+"_"+next(iter(periods)))
        elif float(n) and (kind or periods or re.search(r"\befektif\b",around)):
            d.block("interest_kind","konfirmasi_jenis_dan_periode")
    if re.search(rf"\b(?:{_NOT}\s+bunga|bunga\s+(?:nol|gratis|nihil|bebas|0(?![.,]\d)))\b",s):
        d.add("interest_pct",0)


def context_label(pre):
    if re.search(r"\b(?:total biaya awal|biaya awal total)\s*[:=]?\s*(?:(?:sekitar|kisaran|kira[- ]kira|antara|kurang lebih|maksimal)\s+)?$", pre):
        return "skip"  # Combined upfront is not a fee or item price.

    # Nearest label directly adjacent to a sum, not a broad bag of words.
    for field, label in [
        ("recurring_idr",_RECUR), ("dp_idr",_DP), ("fees_oneoff_idr",_FEE),
        ("price_idr",r"(?:harga(?:nya)?(?: tunai| cash)?|seharga|senilai|total(?: harga| barang)?|nilai barang|harganya jadi|harga akhir|total belanja|harga barang|harga normal|harga produk)"),
        ("installment_idr",r"(?:cicilan|angsuran|diangsur|cicil|angsuran bulanan|cicilan bulanan|angsuran tetap|per bulan|per bln|sebulan|tagihan bulanan|nyicil|cicil per bulan|cicilan per bulan|angsuran per bulan|per cicilan|tiap bulan|bulanannya)"),
        ("skip",r"(?:saldo|penghasilan|gaji|budget|tabungan|pendapatan|uang saku|uang(?:nya)? sisa|uang (?:saya|aku|gue|gw)|sisa|bujet|limit|pemasukan|kupon|diskon|voucher|cashback|pengeluaran|dana darurat|uang kos|kembalian|ongkos bulanan|gajian|angsuran lama|cicilan lama|cicilan lain|utang lama|total cicilan|total kredit|bunga)"),
    ]:
        if re.search(rf"\b{label}(?:nya|ku)?\s*(?:saya|gue|aku|gw|awal|sebesar|sejumlah|aja|itu|total|tambahan|yang|sekitar|cuma|tetap)?\s*[:=]?\s*$",pre):
            return field
    return None

_RANGE_GLUE = re.compile(r"\s*(?:[-–—]|hingga|sampai|s\s*/\s*d|atau|ato)\s*")
_BETWEEN = re.compile(r"\bantara\s*$")


def _ambiguous_money_ranges(s, d):
    # A shared currency/unit can appear only on the right ("2,4 hingga 2,8 jt").
    # Look for the relationship before ignoring a short/untagged left endpoint.
    matches = list(_MONEY.finditer(s))
    for left, right in zip(matches, matches[1:]):
        pre = s[:left.start()]
        bridge = s[left.end():right.start()]
        between = _BETWEEN.search(pre)
        if not (_RANGE_GLUE.fullmatch(bridge) or between and re.fullmatch(r"\s*dan\s*", bridge)):
            continue
        if any(a < right.end() and b > left.start() for a, b in d.spans):
            continue  # Includes dates, rates, and recognized financing durations.
        end = s[right.end():]
        if re.match(r"\s*(?:%|persen|pcs|unit|gb|tb|buah|kali|hari|minggu|bulan|bln|thn|tahun)\b", end):
            continue
        if not (left["cur"] or left["unit"] or right["cur"] or right["unit"] or
                all(len(m["num"]) >= 4 for m in (left, right))):
            continue
        label_prefix = pre[:between.start()] if between else pre
        role = context_label(label_prefix[-65:]) or "price_idr"
        if role != "skip":
            d.block(role, "rentang_nominal")
        d.spans.append((left.start(), right.end()))


def _prices(s,d):
    _ambiguous_money_ranges(s, d)
    candidates=[]
    for m in _MONEY.finditer(s):
        if any(a<m.end() and b>m.start() for a,b in d.spans):
            continue
        pre=s[:m.start()]
        post=s[m.end():]
        n=m["num"]
        label=context_label(pre[-65:])
        tagged=m["cur"] or m["unit"]
        if re.search(r"\b(?:beli|membeli|isi|top[ -]?up|beliin)\s+saldo(?:\s+\w+){0,2}\s*$",pre):
            label="price_idr"
        if not tagged and re.search(r"\b(?:tanggal|tgl|pas|jam|hari|tipe|model|seri|ke|plus|maksimal|umur|ukuran|dari|versi|iphone|galaxy|pukul|pembayaran ke|ipad|macbook|redmi|grade|tahun)\s*$",pre):
            continue
        if not tagged and (re.match(r"\s*(?:%|persen|pcs|unit|gb|tb|inch|inci|buah|barang|lusin|set|kali|x\s|hari|minggu|bulan|bln|thn|tahun|orang|gelas|pasang|bungkus|lembar)\b",post) or re.fullmatch(r"(?:19|20)\d{2}",n)):
            continue
        if not tagged and len(n)<4 and not (n=="0" and label):
            continue
        d.spans.append(m.span())
        if label=="skip":
            continue
        if re.match(r"\s*(?:an\b|[-–]\s*(?:rp|[0-9])|sampai\b|s/d\b|atau\s+(?:rp|[0-9]))",post) or re.search(r"(?:\d+\s*[-–/]\s*|minus\s*|-\s*|sekitar\s*|kira[ -]?kira\s*|kurang lebih\s*|kisaran\s*|hampir\s*|maksimal\s*|antara\s*)$",pre):
            d.block(label or "price_idr","nominal_tidak_pasti")
            continue
        if label is None and re.search(r"\b(?:pin|otp|rekening|kartu|kode|nomor|telepon|nomor hp|nik|jumlah poin|poin|telp)\s*(?:saya|aku|ku)?\s*[:=]?\s*$",pre):
            continue
        if not tagged and (len(n)>12 or n.startswith("0") and n!="0"):
            continue
        if not tagged and not label and (re.search(r"[/+]\s*$",pre) or re.match(r"\s*[/+]\s*\d",post)):
            continue
        value=_money(n,m["unit"],m["cur"])
        if label is None and re.search(r"(?:[+,]|plus|ditambah)\s*$",pre) and re.match(rf"\s*{_FEE}\b",post):
            label="fees_oneoff_idr"
        if label in ("fees_oneoff_idr","recurring_idr"):
            if re.match(rf"\s*{_PERMO}\b",post):
                label="recurring_idr"
        elif label!="dp_idr":
            if re.search(r"(?:\b\d+\s*(?:x|×|kali)\s*(?:@|sebesar|senilai|masing-masing|masing masing)?\s*|\b(?:angsuran|cicilan)\s*(?:per bulan|bulanan)?\s*[:=]?\s*)$",pre) or re.match(r"\s*[x×]\s*\d{1,3}\b",post):
                label="installment_idr"
            elif (re.search(r"\bbayar(?:nya)?\s*$",pre) and re.match(r"\s*\d{1,3}\s*[x×]\b",post)
                  and d.val("term_months") is not None):
                label="installment_idr"
            elif re.match(rf"\s*{_PERMO}\b",post):
                if re.search(rf"\b{_RECUR}\b[^,;]{{0,16}}$",pre):
                    label="recurring_idr"
                elif re.search(rf"\b{_INST}\b",s):
                    label="installment_idr"
                else:
                    label="recurring_idr"
            elif re.search(r"\b(?:cicilan|angsuran) (?:pertama|per bulannya)\s*$",pre):
                label="installment_idr"
            elif label is None and re.search(r"\b(?:yang perlu disiapkan|dibayar sekarang|tagihan|total bayar|uang muka dan biaya|bayar awal|dana awal|saldo|sisa|limit|dana|biaya hidup|modal|biaya makan|kontrak|potongan|kebutuhan|tabungan|pemasukan)\b[^,;]{0,11}$",pre):
                continue
        if label=="price_idr" and value==0:
            d.block("price_idr","harga_nol_perlu_konfirmasi")
            continue
        candidates.append((label or "price_idr",value))
    # Compact multiply notation 12x750rb (no separating whitespace).
    for m in re.finditer(rf"(?<!\w)(\d{{1,3}})\s*[x×]\s*(rp\.?\s*)?({_DEC})\s*({_UNIT})?\b",s):
        if (re.search(rf"\b{_INST}\b",s) or (d.candidates["term_months"] and candidates)) and (m[2] or m[4] or len(m[3])>=4):
            d.add("term_months",int(m[1]) or None)
            d.spans.append(m.span())
            d.add("installment_idr",_money(m[3],m[4],m[2]))
        elif not re.search(rf"\b{_INST}\b",s):
            d.block("price_idr","jumlah_dan_harga_satuan")
    for label,value in candidates:
        d.add(label,value)
    for field,rx in [("dp_idr",_DP),("recurring_idr",_RECUR),("fees_oneoff_idr",_FEE)]:
        field_text = re.sub(rf"\b{_RECUR}\b","<rutin>",s) if field=="fees_oneoff_idr" else s
        if re.search(rf"\b(?:{_NOT}\s+{rx}|{rx}\s+(?:nol|gratis|nihil|free|tidak ada|ga ada|gak ada|nggak ada))\b",field_text):
            d.add(field,0)
    if re.search(r"\b(?:tanpa|tidak ada|gak ada|nggak ada|bebas)\s+(?:biaya|fee)(?:\s+tambahan)?(?:\s+(?:apa pun|apapun|lain(?:nya)?|sama sekali))?(?:$|[,.!;]|\s+(?:sama sekali|dan))",s) and not re.search(rf"\b{_RECUR}\b",s):
        d.note("konfirmasi_biaya_rutin")
    if re.search(r"(?:@\s*(?:rp|[0-9])\w*|(?:\bper |/\s*)(?:buah|unit|pcs|gelas|item|biji|orang)|satuan(?:nya)?|masing[- ]masing|satunya|sebiji|segelas|patungan|urunan|split bill|per orang)\b",s) and not re.search(r"\b(?:harga total|total akhir|total belanja|totalnya|total harga|harga keseluruhan)\b",s):
        d.block("price_idr","jumlah_dan_harga_satuan")
    if len(d.candidates["price_idr"])>1:
        d.block("price_idr","lebih_dari_satu_nominal")
    if d.val("price_idr")==0:
        d.block("price_idr","harga_nol_perlu_konfirmasi")
    if any(d.val(name) is not None and d.val(name)>0 for name in ["fees_oneoff_idr","recurring_idr"]):
        for key in ("fees_oneoff_idr","recurring_idr"):
            if len(d.candidates[key])>1 and not all(x==0 for x in d.candidates[key]):
                d.block(key,"konfirmasi_total_biaya")
    if d.val("price_idr") and d.val("dp_idr") is not None and d.val("dp_idr")>=d.val("price_idr"):
        d.block("dp_idr","dp_mencapai_harga")
    if d.val("installment_idr")==0:
        d.block("installment_idr","angsuran_nol")


def _method(s,d):
    cash=re.sub(rf"\b(?:(?:tidak|bukan|ga|nggak|gak|bkn|harga|opsi|versi)\s+{_CASH})\b","",s)
    no_credit=rf"\b(?:tanpa|tidak|gak|nggak|ga|enggak|bukan|bkn)(?:\s+(?:pakai|pake|memakai|menggunakan))?\s+{_INST}\b"
    credit=re.sub(no_credit,"",s)
    credit=re.sub(r"\b(?:kartu kredit|cicilan (?:lama|lain|aktif|saat ini|sekarang))\b","",credit)
    if re.search(rf"\b{_CASH}\b",cash):
        d.add("method","cash")
    if re.search(rf"\b{_INST}\b",credit) or any(d.val(k) is not None for k in ("term_months","installment_idr","dp_idr","interest_pct")):
        d.add("method","installment")
    if re.search(rf"\b(?:(?:{_INST}|{_CASH})\s+(?:atau|ato|vs|versus)\b|(?:tidak|belum|gak)\s+(?:tahu|tau|pasti|tentu)\s+(?:mau )?(?:{_INST}|{_CASH}))",s):
        d.block("method","pilih_satu_metode")


def _item_lead_prefix(s):
    # Explicit interjection/social framing or financing-first wording. Don't
    # expose the framing itself as the product when the noun is absent.
    return re.match(
        rf"^(?:(?:bgt|banget)\s+|racun\s+tiktok\s+nih\s*[,;:]\s*|"
        rf"(?:pake|pakai|menggunakan)\s+{_INST}\s+\d{{1,3}}\s*{_TERM}\s+(?:buat|untuk)\s+)",
        s,re.I)


def item_prefix_has_no_fallback(text):
    return bool(_item_lead_prefix(text))


def _item(raw,s,d):
    # Label only a short noun phrase; don't put the rest of the utterance in a title.
    lead=re.search(r"\b(?:mau beli|mau membeli|mau bayar|membeli|beli(?:in)?|mau ambil|pesan(?:in)?|checkout|check out|mau kredit|mau nyicil|mau cicil|mau ganti|ambil|beliin|nyicil|cicil|kredit|co|tebus|upgrade|ganti|naksir|ngincer)\s+",s)
    if not lead:
        lead=re.search(r"\b(?:pengen|ingin|mau)\s+",s)
    if not lead and d.val("price_idr") is not None:
        lead=_item_lead_prefix(s)
    start=lead.end() if lead else 0
    end=min([a for a,b in d.spans if a>=start]+[len(s)])
    stop=re.search(rf"\b(?:{_CASH}|{_INST}|{_DP}|{_FEE}|{_RECUR}|harga(?:nya)?|seharga|sebesar|senilai|dengan|sama|buat|untuk|bayar(?:nya)?|tadi|kemarin|kemaren|nanti|besok|karena|sekarang|bunga|hari ini|di toko|yang|lewat|pakai|pake|di marketplace|saat|dan|agan|paket|waktu|lagi|cashback|ongkir|kira[ -]kira|promo|sebaiknya|kalau|kalo|sekitar|tinggal|total|jadi|pas|eh|tp|tapi|sebelum)\b|[;,:?!/+]",s[start:end])
    if stop:
        end=start+stop.start()
    if not lead and not (d.val("price_idr") and d.val("method")):
        return
    item=raw[start:end].strip(" .-,")
    item=re.sub(r"^(?:sebuah|satu|[0-9]{1,2}\s*(?:unit|buah|pcs|pasang)?)\s+","",item,flags=re.I)
    if re.search(r"\b(?:saya|aku|dia|gw|gue|gaji|rekening|kartu|saldo(?! (?:game|gim|digital|e-money|tol))|dp|rp|transfer|duit|rencana|cuma|mau|beli|nanti|tahun|bulan|per|tabungan|gimana|apakah|cek)\b|@|\d{5,}|[^\w .'’()\-]",item,re.I):
        return
    if len(item)<=52 and re.search(r"[a-zA-Z]",item):
        d.add("item",item)


def item_before_foreign_amount(text, end):
    """Only an explicit personal-purchase noun phrase, not a financial value."""
    if end is None:
        return ""
    pre=text[:end].lower()
    if not re.match(r"^(?:(?:aku|saya|gue|gw|gua)\s+)?(?:mau|ingin|pengen|pengin|berencana|rencana)\s+(?:beli|membeli|pesan|ambil)\s+",pre):
        return ""
    d=_Draft()
    d.spans.append((end,len(text)))
    _item(text,text.lower(),d)
    return d.val("item") or ""


def _route(raw,s,d):
    intent="clarify"
    if not s or len(s)>500:
        return intent, True, "input_tidak_valid"
    out=predict_intent(raw)
    if not out.get("model_ready"):
        return "clarify",True,"model_tidak_tersedia"
    label=out["intent"]
    hard_hold = bool(re.search(
        r"\b(?:refund|dikembalikan|dikembaliin|dibalikin|batal|dibatalkan|gagal|pending|diproses|tidak jadi|gak jadi|ga jadi|nggak jadi|bukan saya|bukan aku|tak mau|nggak mau|ga mau|gak mau|tidak mau|tidak ingin|cuma tanya harga|jual|dijual|gajian masuk|bukti transfer|otp|kata sandi|no rekening)\b|"
        r"\b(?:teman|temen|tetangga|kakak|bapak|ibu|adik|ayah|istri|suami|dia|mereka|mama|papa|pacar|anak)(?:ku|nya)?\s+(?:(?:aku|saya|gw|gue|sudah|udah|baru|tadi|mau|yang|kemarin|sebelah|rumah|depan|toko|sana|habis|abis|barusan|ingin|lagi|mau|aja|saja|sedang)\s+){0,5}(?:beli|bayar|mau beli|nyicil|checkout)\b|"
        r"\b(?:dibayar|dibayarin|ditraktir|yang bayar) (?:(?:sama|oleh|itu)\s+)?(?:teman|temen|tetangga|kakak|bapak|ibu|adik|ayah|istri|suami|dia|mereka|mama|papa|pacar|anak)\w*\b",s))
    # A request about someone else's choice or credit eligibility is not
    # equivalent to the speaker's own purchase, even with a complete price.
    subject = re.match(rf"^([a-z]{{2,24}})\s+{_MODAL}\s+{_ACTION}\b",s)
    if subject and raw[0].isupper() and subject[1] not in {
            "gw","gue","gua","aku","akuin","saya","aq","sy","kita","kami","ane","sya",
            "lagi","sekarang","jadi","mungkin","kalau","kalo","rencananya","besok","masih",
            "nanti","pengen","pgn","ingin","lagi","kayak","kayaknya","kebetulan","cuma",
            "misal","rencana","seandainya","kok","dan","bakal","tetap","aku","mau",
            "sedang","jadi","kemungkinan","sepertinya","barangkali","pikiran","kepo","penasaran",
            "besok","habis","akhirnya","setelah","lebih","semisal"}:
        hard_hold=True
    if re.search(r"\b(?:(?:cuma|hanya|sekadar) (?:disuruh|diminta|dimintai|ditanyai|dimintain)|(?:diminta|dimintai|dimintain) (?:saran|pendapat)|(?:bisa|boleh|dapat|bolehkah|bisakah) (?:di)?(?:cicil|angsur|kredit)(?:kan)? (?:ga|gak|ngga|nggak|tidak|gk|enggak|kah)|(?:memenuhi syarat|layak) (?:untuk )?kredit)\b",s):
        hard_hold=True
    if label=="expense" and re.search(
            rf"\b(?:gak|ngga|tidak|ga) jadi (?:pakai |pake )?(?:{_INST}|{_CASH})\b.*\b"
            r"(?:sudah|udah|telah) (?:saya|aku|gue|gw) bayar\b",s):
        hard_hold=False
    if hard_hold or out.get("u3_policy") in ("memory_or_status","payer_not_verified") or out.get("policy") in (
            "reported_not_personal","do_not_record","contradictory_plan","status_not_settlement",
            "other_actor","not_personal","untrusted_format"):
        return "clarify",True,"transaksi_perlu_konfirmasi"
    explicit_plan=bool(re.search(rf"\b{_MODAL}\s+(?:(?:untuk|banget|coba|sekali|nanti|besok|langsung|mau|bisa|ambil|jadi|juga|lagi)\s+){{0,3}}{_ACTION}\b",s))
    past=bool(re.search(rf"\b{_DONE}\b",s))
    if past and explicit_plan:
        if re.search(r"\b(?:tadi|kemarin|kemaren|dulu)\s+(?:mau|pengen|rencana)",s):
            return "clarify",False,"waktu_ambigu"
        if re.search(r"\b(?:sudah|udah|tadi|telah|barusan)\s+(?:bayar|beli|transfer|checkout)",s):
            return "clarify",False,"lebih_dari_satu_kejadian"
    if label!="clarify" and explicit_plan and not re.search(r"\b(?:tidak|belum|ga|gak|nggak|tak|bukan)\s+(?:perlu|akan|mau|jadi|pengen|ingin)\b",s):
        return "purchase",False,"rencana_eksplisit"
    # Preserve U3 safety vetoes. Don't re-interpet 'lupa HARGANYA' as
    # 'lupa SUDAH BAYAR': U3 already distinguishes the two contexts.
    if label=="expense":
        missing_time=bool(re.search(r"\b(?:saya|aku|gue|gw|gua|sy)\s+(?:membeli|beli|checkout|bayar)\b",s)) and not past
        uncertain_action=re.search(r"\b(?:bayar(?:in)?|beli(?:in)?|transfer|checkout|lunas|nyicil|tebus|talangin)\s+(?:gak|ga|nggak|belum|tidak|bukan)\b",s)
        if missing_time or "?" in s or uncertain_action:
            return "clarify",False,"waktu_atau_status"
        return "expense",True,"pascabeli"
    if label=="purchase":
        return "purchase",False,"model_rencana"
    if re.search(r"\b(?:beli|bayar|checkout)\b",s) and past:
        return "clarify",True,"pascabeli_perlu_konfirmasi"
    return "clarify",False,"waktu_ambigu"


SENSITIVE_INPUT = re.compile(r"\b(?:otp|password|pin kartu|bank account number|credit card number|card pin|one[- ]time passcode|nomor rekening|no\.? rek|nomor kartu|kata sandi|cvv|cvc)\b", re.IGNORECASE)


def _draft_fields(text: str):
    """Read one offer. All returned numeric values are unconfirmed; never auto-book."""
    raw=unicodedata.normalize("NFKC",text).strip() if isinstance(text,str) and len(text)<=500 else ""
    raw=re.sub(r"\s+"," ", raw)
    s=raw.lower()
    d=_Draft()
    if not s or len(s)>500:
        s=raw=""
    if SENSITIVE_INPUT.search(s):
        s=raw=""
        d.note("hindari_data_sensitif")
    if s:
        _dates(s,d)
        _terms(s,d)
        _rate(s,d)
        _prices(s,d)
        _method(s,d)
        _item(raw,s,d)
    return raw, s, d


def fields_only(text: str) -> dict:
    """Unconfirmed deterministic suggestions. Does not resolve intent or load weights."""
    return _draft_fields(text)[2].export()


def parse(text: str) -> dict:
    """Read one offer. All returned numeric values are unconfirmed; never auto-book."""
    raw,s,d=_draft_fields(text)
    intent,hold,reason=_route(raw,s,d)
    slots=d.export()
    get=d.val
    ask=[k for k in ("price_idr","method") if get(k) is None]
    if hold or ask:
        gate="home_clarify"
        if "hindari_data_sensitif" in d.notes:
            question="Jangan masukkan PIN, OTP, atau nomor rekening. Tulis barang, harga, dan metode bayar saja."
        elif not s:
            question="Tulis satu pembelian (maksimal 500 karakter), harga barang dan cara membayarnya."
        elif reason=="transaksi_perlu_konfirmasi":
            question="Ini rencana belanjamu sendiri atau transaksi lain? Belum ada yang dicatat."
        elif ask:
            question="Tolong lengkapi "+ " dan ".join(ID_LABELS[k] for k in ask)+"."
            if intent=="expense":
                question+=" Ini tampaknya sudah dibeli. Mau cek dampaknya saja?"
        elif intent=="expense":
            question="Pembelian ini sudah selesai? Cek dampaknya tanpa mencatat transaksi."
        else:
            question="Ini baru rencana atau sudah kamu bayar sendiri?"
    else:
        if get("method")=="installment":
            ask.extend(k for k in ("dp_idr","term_months") if get(k) is None)
            if get("installment_idr") is None:
                if get("interest_pct") is None:
                    ask.append("interest_pct")
                elif get("interest_pct")!=0 and get("interest_kind") is None:
                    ask.append("interest_kind")
            ask.extend(k for k in ("first_due_date","first_in_upfront") if get(k) is None)
        ask.extend(k for k in ("fees_oneoff_idr","recurring_idr") if get(k) is None)
        if get("recurring_idr") and get("recurring_first_date") is None:
            ask.append("recurring_first_date")
        ask.extend(k for k,v in slots.items() if v["status"]=="ambiguous" and k not in ask)
        if intent=="clarify":
            ask.insert(0,"intent")
        gate="simulate_partial" if ask or d.notes else "simulate_ready"
        fields=[ID_LABELS[k] for k in ask if k in ID_LABELS]
        segments=[]
        if "intent" in ask:
            segments.append("Ini baru rencana atau sudah dibayar?")
        if fields:
            segments.append("Lengkapi "+", ".join(fields)+".")
        if "konfirmasi_harga_setelah_diskon" in d.notes:
            segments.append("Pastikan harga akhir setelah potongan.")
        question=" ".join(segments) or "Periksa lagi rincian sebelum melanjutkan."
    return {"intent":intent,"gate":gate,"slots":slots,"missing":ask,"question":question,
            "intent_reason":reason,"notes":d.notes,"requires_confirmation":True,
            "transaction_written":False}
