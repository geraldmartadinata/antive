"""Antive's receipt reader. OCR coordinates preserve label and column context."""

from dataclasses import dataclass
from functools import lru_cache
from io import BytesIO
import re
from threading import Lock
from unicodedata import normalize

ENGINE = "antive_engine"
MAX_BYTES = 4 * 1024 * 1024
MAX_PIXELS = 20_000_000
IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}

_PRODUCT = re.compile(
    r"^(?:no\.?\s+)?(?:info(?:rmasi)? p(?:ro)?duk|(?:nama|rincian|deskripsi) (?:p(?:ro)?duk|barang|item)|"
    r"item (?:description|name)|product (?:description|name)|product|produk|barang|item|description)\b",
    re.I,
)
_COLUMNS = re.compile(r"^(?:qty|kuantitas|jumlah|price|harga|amount|unit price|total|discount)\b", re.I)
_ITEM_END = re.compile(
    r"^(?:sub\s*total|grand total|total\b|net total|gross total|net paid|rincian pembayaran|"
    r"shipping (?:fee|charge)|(?:biaya )?(?:ongkir|pengiriman)|metode pembayaran|payment method)\b", re.I,
)
_NOT_NAME = re.compile(
    r"^(?:imei|s/?n|sku|serial|barcode|discount|diskon|voucher|cashback|promo|d/a|"
    r"proteksi|berat|garansi|alamat|pengiriman|penerima|pemesan|pembeli|penjual|customer|"
    r"invoice|nota pembelian|order (?:number|date)|tanggal|nomor|saldo|rincian|checkout|"
    r"item (?:sub\s*)?total|tax|ppn|rp\b|idr\b|cicilan|bayar|koin|lihat|butuh bantuan)\b", re.I,
)
_STOREFRONT = re.compile(r"\b(?:official store|mall\s*\|?\s*ori|toko resmi)\b", re.I)
_ORDER_SCREEN = re.compile(r"^(?:rincian (?:pesanan|order)|detail pesanan|checkout)$", re.I)
_CATALOG = re.compile(
    r"\b(?:i\s*(?:phone|hpone|ph0ne)|phone|smartphone|ponsel|galaxy|redmi|pixel|airpods|"
    r"headphones?|laptop|macbook|ipad|tablet|kamera|sepatu|sneakers?|parfum|perfume)\b", re.I,
)
_VARIANT = re.compile(r"^(?:\d+\s*(?:gb|tb|ml|oz)\b|screen\b|warna\b|varian\b)", re.I)
_FOREIGN = re.compile(r"(?<![a-z])(?:RM|MYR|USD|SGD|EUR|AUD)(?![a-z])|[$€£]", re.I)
_IDR = re.compile(r"\b(?:rp\.?|idr)\s*(?=\d)", re.I)
_MONEY = re.compile(
    r"(?<![\w.,/-])(?:rp\.?\s*|idr\s*)?(?:\d{1,3}(?:[.,]\d{3})+(?:[.,]\d{2})?|\d+(?:[.,]\d{2})?)"
    r"(?![\w.,/-])", re.I,
)
_TOTAL = (
    (3, re.compile(
        r"^(?:total\s+(?:pembayaran|dibayar|tagihan|amount|payable|payment)|jumlah (?:bayar|dibayar)|"
        r"grand total|amount (?:due|payable|paid)|net (?:total|paid)|total akhir)\b", re.I,
    )),
    (2, re.compile(r"^(?:total (?:pesanan|belanja)|order total|gross total)\b", re.I)),
    (1, re.compile(r"^total(?=\s*[:|]|\s+(?:rp|idr|rm|\d)|\s*$)", re.I)),
)
_QUANTITY = re.compile(r"(?<!\w)[x×]\s*\d+\s*$", re.I)
_FREE_ROW = re.compile(r"\s+\d{1,3}(?:\s+0(?:[.,]00)?){1,2}$")
_lock = Lock()


@dataclass(frozen=True, slots=True)
class Line:
    text: str
    x: float
    y: float
    height: float
    confidence: float
    width: float = 0


def _rows(lines: list[Line]) -> list[list[Line]]:
    groups: list[list[Line]] = []
    for line in sorted(lines, key=lambda line: line.y):
        if line.confidence < 0.6 or not line.text.strip():
            continue
        if groups:
            anchor = groups[-1][0]
            if abs(line.y - anchor.y) < 0.55 * min(line.height, anchor.height):
                groups[-1].append(line)
                continue
        groups.append([line])
    return [sorted(group, key=lambda line: line.x) for group in groups]


def _text(row: list[Line]) -> str:
    return " ".join(normalize("NFKC", line.text).strip() for line in row)


def _rupiah(text: str) -> int | None:
    value = re.sub(r"^(?:rp\.?|idr)\s*", "", text, flags=re.I)
    groups = re.split(r"[.,]", value)
    if len(groups) > 1 and len(groups[-1]) == 2:
        if groups.pop() != "00":
            return None
    digits = "".join(groups)
    if not digits.isdecimal() or len(digits) > 13:
        return None
    amount = int(digits)
    return amount if amount <= 10**12 else None


def _total(rows: list[str]) -> tuple[int | None, str | None]:
    totals: list[tuple[int, int | None]] = []
    foreign = any(_FOREIGN.search(row) for row in rows)
    for index, row in enumerate(rows):
        for priority, pattern in _TOTAL:
            label = pattern.match(row)
            if not label:
                continue
            tail = row[label.end():].strip(" :|")
            if (not tail or tail.lower() in {"rp", "idr"}) and index + 1 < len(rows):
                following = rows[index + 1].strip()
                if _MONEY.fullmatch(following):
                    tail = f"{tail} {following}".strip()
            amount = None
            if _MONEY.fullmatch(tail) and (not foreign or _IDR.search(tail)):
                amount = _rupiah(tail)
            totals.append((priority, amount))
            break
    if totals:
        priority = max(rank for rank, _ in totals)
        amounts = {value for rank, value in totals if rank == priority and value is not None}
        if len(amounts) == 1:
            return amounts.pop(), None
        if len(amounts) > 1:
            return None, "ambiguous_total"
    return None, "foreign_currency" if foreign else "missing_total"


def _name(row: str) -> tuple[str, list[int]]:
    row = row.strip(" |•")
    if not row or _NOT_NAME.match(row):
        return "", []
    amounts = []
    for match in _MONEY.finditer(row):
        value = match[0]
        if _IDR.match(value) or re.search(r"\d[.,]\d{2,3}\b|\d{5,}", value):
            amount = _rupiah(value)
            if amount is not None:
                amounts.append(amount)
    tail = re.search(
        r"(?:\s+[x×]?\d{1,3})?\s+(?:(?:rp\.?|idr)\s*\d|\d[\d.,]*[.,]\d{2,3}\b|\d{5,}\b)",
        row, re.I,
    )
    title = row[:tail.start()] if tail else row
    title = _QUANTITY.sub("", title)
    title = re.sub(r"^\d{1,3}[.)]?\s+(?=[A-Za-z])", "", title)
    title = re.sub(r"\bi\s*(?:phone|hpone|ph0ne)\b", "iPhone", title, flags=re.I)
    title = " ".join(title.strip(" |:.-…").split())
    chars = sum(c.isalpha() for c in _FOREIGN.sub("", title))
    if (chars < 3 or len(title) > 100 or _COLUMNS.match(title) or _NOT_NAME.match(title)
            or _STOREFRONT.search(title) or re.fullmatch(r"[A-Z0-9-]{5,}", title) and any(c.isdigit() for c in title)):
        return "", amounts
    return title, amounts


def _item(rows: list[str], groups: list[list[Line]]) -> str:
    for index, row in enumerate(rows):
        label = _PRODUCT.match(row)
        if not label:
            continue
        tail = row[label.end():].strip(" :|")
        inline = row[label.end():].lstrip().startswith(":")
        if tail and not _COLUMNS.match(tail) and not inline:
            continue
        entries: list[str] = []
        if tail and not _COLUMNS.match(tail):
            name, _ = _name(tail)
            if name:
                entries.append(name)
        edge = next((column.x for column in groups[index] if _COLUMNS.match(column.text.strip())), None)
        for offset, line in enumerate(rows[index + 1:index + 15], start=index + 1):
            if _ITEM_END.match(line):
                break
            if _PRODUCT.fullmatch(line.strip(" :|")) or _FREE_ROW.search(line):
                continue
            _, amounts = _name(line)
            name_cells = [cell for cell in groups[offset] if edge is None or cell.x < edge]
            name, _ = _name(_text(name_cells))
            if not name or (amounts and max(amounts) == 0):
                continue
            if entries and _VARIANT.match(name) and not amounts:
                entries[-1] = f"{entries[-1]} {name}"
            elif name not in entries:
                entries.append(name)
        if entries:
            combined = " + ".join(entries)
            return combined if len(combined) <= 100 else ""

    if not any(_ORDER_SCREEN.match(row) for row in rows[:5]):
        return ""
    for index, row in enumerate(rows):
        if _ITEM_END.match(row):
            break
        if _STOREFRONT.search(row):
            for line in rows[index + 1:index + 4]:
                if _ITEM_END.match(line):
                    break
                name, _ = _name(line)
                if name:
                    return name
    for index, row in enumerate(rows):
        if _ITEM_END.match(row):
            break
        if _CATALOG.search(row) and (
            _IDR.search(row) or any(_QUANTITY.search(line) for line in rows[index:index + 3])
        ):
            name, _ = _name(row)
            if name:
                return name
    return ""


def parse_receipt(lines: list[Line]) -> dict:
    groups = _rows(lines)
    rows = [_text(group) for group in groups]
    price, reason = _total(rows)
    item = _item(rows, groups)
    return {
        "engine": ENGINE,
        "draft": {"item": item, "price": price},
        "needs_confirmation": [field for field, missing in (("item", not item), ("price", price is None)) if missing],
        "price_reason": reason,
    }


class UnreadableImage(ValueError):
    pass


@lru_cache(maxsize=1)
def _reader():
    from rapidocr import RapidOCR

    return RapidOCR(params={"Det.lang_type": "id", "Rec.lang_type": "id"})


def read_receipt(data: bytes) -> dict:
    import numpy as np
    from PIL import Image, ImageOps, UnidentifiedImageError

    if not data or len(data) > MAX_BYTES:
        raise UnreadableImage("Ukuran unggahan maksimal 4 MB.")
    try:
        with Image.open(BytesIO(data), formats=("JPEG", "PNG", "WEBP")) as source:
            if source.width * source.height > MAX_PIXELS:
                raise UnreadableImage("Resolusi gambar melebihi 20 megapiksel.")
            image = ImageOps.exif_transpose(source).convert("RGB")
            image.thumbnail((2400, 2400))
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError) as exc:
        raise UnreadableImage("Gambar tidak bisa dibuka. Gunakan JPG, PNG, atau WebP.") from exc
    with _lock:
        result = _reader()(np.ascontiguousarray(np.asarray(image)[:, :, ::-1]))
    lines = []
    if result.boxes is not None:
        for box, text, score in zip(result.boxes, result.txts, result.scores, strict=True):
            xs, ys = box[:, 0], box[:, 1]
            lines.append(Line(text, float(min(xs)), float((min(ys) + max(ys)) / 2),
                              float(max(ys) - min(ys)), float(score), float(max(xs) - min(xs))))
    report = parse_receipt(lines)
    # The browser uses geometry for highlighting and for its existing currency review.
    report["lines"] = [
        {"text": line.text, "confidence": line.confidence * 100,
         "bbox": {"x0": line.x, "x1": line.x + line.width,
                  "y0": line.y - line.height / 2, "y1": line.y + line.height / 2}}
        for line in lines[:110] if line.confidence >= 0.6
    ]
    return report
