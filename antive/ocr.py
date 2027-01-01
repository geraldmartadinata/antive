"""Antive's receipt reader. OCR coordinates preserve label and column context."""

from dataclasses import dataclass
from functools import lru_cache
from io import BytesIO
from math import atan2, cos, degrees, hypot, isfinite, sin
from statistics import median
import os
import re
from threading import Lock
from unicodedata import normalize

# Configure ONNX Runtime before the lazy RapidOCR dependency is imported.
os.environ.setdefault("ORT_DISABLE_TELEMETRY", "1")

ENGINE = "antive_engine"
MAX_BYTES = 4 * 1024 * 1024
MAX_PIXELS = 20_000_000
MAX_SIDE_RATIO = 12  # Long receipts fit. The OCR library enlarges a thinner strip until it fills the memory.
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
        r"^(?:total\s+(?:pembayaran|bayar|dibayar|tagihan|amount|payable|payment)|jumlah (?:bayar|pembayaran|dibayar)|"
        r"grand\s*total|amount (?:due|payable|paid)|net (?:total|paid)|total akhir)\b", re.I,
    )),
    (2, re.compile(r"^(?:total (?:pesanan|belanja)|order total|gross total)\b", re.I)),
    (1, re.compile(r"^total(?=\s*[:|.]|\s+(?:rp|idr|rm|\d)|\s*$)", re.I)),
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


def _deskew_angle(boxes, scores) -> float:
    """Estimate common text-line slope in radians; abstain for inconsistent geometry.

    RapidOCR quadrilaterals are top-left, top-right, bottom-right, bottom-left.
    A median of the top/bottom long-edge angles resists short or vertical boxes.
    The image is not rotated and OCR is not rerun: only parser coordinates change.
    """
    estimates = []
    for box, score in zip(boxes, scores, strict=True):
        if not isfinite(score) or score < 0.6 or len(box) != 4:
            continue
        a, b, c, d = box
        if not all(isfinite(float(v)) for point in box for v in point):
            continue
        top = b[0]-a[0], b[1]-a[1]
        bottom = c[0]-d[0], c[1]-d[1]
        width = (hypot(*top)+hypot(*bottom))/2
        height = (hypot(d[0]-a[0],d[1]-a[1])+hypot(c[0]-b[0],c[1]-b[1]))/2
        if height <= 0 or width < 1.5*height or min(top[0],bottom[0]) <= 0:
            continue
        angles = (atan2(top[1],top[0]),atan2(bottom[1],bottom[0]))
        if abs(degrees(angles[0]-angles[1])) > 4:
            continue
        angle = (angles[0]+angles[1])/2
        if abs(degrees(angle)) <= 20:
            estimates.append(angle)
    if len(estimates) < 3:
        return 0.0
    center = median(estimates)
    inliers = [x for x in estimates if abs(degrees(x-center)) <= 2.5]
    if len(inliers) < 3 or len(inliers)*3 < len(estimates)*2:
        return 0.0
    answer = median(inliers)
    return answer if abs(degrees(answer)) >= 0.4 else 0.0


def _receipt_lines(result, *, deskew=True) -> list[Line]:
    """Produce ordinary axis-aligned display boxes or corrected parsing boxes."""
    if result.boxes is None:
        return []
    angle = _deskew_angle(result.boxes,result.scores) if deskew else 0.0
    co, si = cos(angle), sin(angle)
    lines = []
    for box, text, score in zip(result.boxes,result.txts,result.scores,strict=True):
        if angle:
            coords=[(float(x)*co+float(y)*si,-float(x)*si+float(y)*co) for x,y in box]
            xs,ys=zip(*coords)
        else:
            xs,ys=box[:,0],box[:,1]
        lines.append(Line(text,float(min(xs)),float((min(ys)+max(ys))/2),
                          float(max(ys)-min(ys)),float(score),float(max(xs)-min(xs))))
    return lines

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


_PAYMENT_FIELD = re.compile(r"\b(?:cash|tunai|change|kembalian)\b", re.I)
# Recover a total in a merged row only after an isolated, plausible
# quantity cell. Unknown words or monetary fields are not neutral evidence.
_NEUTRAL_TOTAL_PREFIX = re.compile(r"[1-9]\d{0,2}")


def _neutral_total_prefix(cells: list[Line]) -> bool:
    return (len(cells) == 1
            and _NEUTRAL_TOTAL_PREFIX.fullmatch(_text(cells)) is not None)


def _total_candidate(row: str, following: str, foreign: bool) -> tuple[int, int | None] | None:
    for priority, pattern in _TOTAL:
        label = pattern.match(row)
        if not label:
            continue
        tail = row[label.end():].strip(" :|")
        # A standalone trailing label dot is a delimiter, not a decimal
        # amount. A dot immediately followed by digits stays ambiguous.
        dotted_label = re.match(r"^\.+(?=\s|$)", tail) is not None
        tail = re.sub(r"^\.+(?=\s|$)", "", tail).strip(" :|")
        if (not tail or tail.lower() in {"rp", "rp.", "idr"}) and _MONEY.fullmatch(following):
            tail = f"{tail} {following}".strip()
        # A merged row may contain a distinct cash/change field after the
        # payable amount. Only an already complete amount before that label
        # qualifies; TOTAL CASH without a payable amount remains unfilled.
        payment = _PAYMENT_FIELD.search(tail)
        if payment:
            before = tail[:payment.start()].strip(" :|")
            if _MONEY.fullmatch(before):
                tail = before
        amount = None
        # After a dotted label, a short bare number could be punctuation,
        # a count, or a broken decimal. Require explicit currency or an
        # unambiguous amount form in this context, not a global price floor.
        if dotted_label and re.fullmatch(r"\d{1,3}", tail):
            return priority, None
        if _MONEY.fullmatch(tail) and (not foreign or _IDR.search(tail)):
            amount = _rupiah(tail)
        return priority, amount
    return None


def _total(rows: list[str], groups: list[list[Line]] | None = None) -> tuple[int | None, str | None]:
    totals: list[tuple[int, int | None]] = []
    foreign = any(_FOREIGN.search(row) for row in rows)
    for index, row in enumerate(rows):
        following = rows[index + 1].strip() if index + 1 < len(rows) else ""
        candidate = _total_candidate(row, following, foreign)
        if groups is not None:
            # Separate payable-label cells in one geometry row are competing
            # totals, not permission to take the rightmost amount. Only
            # reconcile them when every independent field gives the same
            # complete amount; otherwise require the user's confirmation.
            group = groups[index]
            labels = [column for column, cell in enumerate(group)
                      if any(pattern.match(_text([cell])) for _, pattern in _TOTAL)]
            if len(labels) > 1:
                if labels[0] and not _neutral_total_prefix(group[:labels[0]]):
                    return None, "ambiguous_total"
                fields = [_total_candidate(_text(group[start:end]), "", foreign)
                          for start, end in zip(labels, labels[1:] + [len(group)])]
                values = {field[1] for field in fields if field is not None}
                if len(values) != 1 or None in values or any(field is None for field in fields):
                    return None, "ambiguous_total"
                totals.extend(field for field in fields if field is not None)
                continue
        if candidate is not None:
            totals.append(candidate)
        if groups is None or (candidate is not None and candidate[1] is not None):
            continue
        # The row builder can merge an unrelated cell to the left of a
        # distinct total label. Inspect separate label cells and their own
        # right-hand amount; do not search arbitrary free-text substrings or
        # borrow an amount from another row.
        group = groups[index]
        for column in range(1, len(group)):
            cell = _text([group[column]])
            if not any(pattern.match(cell) for _, pattern in _TOTAL):
                continue
            if not _neutral_total_prefix(group[:column]):
                continue
            anchored = _total_candidate(_text(group[column:]), "", foreign)
            if anchored is not None and anchored[1] is not None:
                totals.append(anchored)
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
    price, reason = _total(rows, groups)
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
    with _lock:  # Also around the decode: several full-size photos at once could use up the memory.
        try:
            with Image.open(BytesIO(data), formats=("JPEG", "PNG", "WEBP")) as source:
                if source.width * source.height > MAX_PIXELS:
                    raise UnreadableImage("Resolusi gambar melebihi 20 megapiksel.")
                if max(source.size) > MAX_SIDE_RATIO * min(source.size):
                    raise UnreadableImage("Gambar terlalu panjang atau terlalu tipis. Potong bagian barang dan totalnya dulu.")
                image = ImageOps.exif_transpose(source).convert("RGB")
                image.thumbnail((2400, 2400))
        except (UnidentifiedImageError, Image.DecompressionBombError, OSError) as exc:
            raise UnreadableImage("Gambar tidak bisa dibuka. Gunakan JPG, PNG, atau WebP.") from exc
        result = _reader()(np.ascontiguousarray(np.asarray(image)[:, :, ::-1]))
    lines = _receipt_lines(result, deskew=False)
    report = parse_receipt(_receipt_lines(result))
    # The browser uses geometry for highlighting and for its existing currency review.
    report["lines"] = [
        {"text": line.text, "confidence": line.confidence * 100,
         "bbox": {"x0": line.x, "x1": line.x + line.width,
                  "y0": line.y - line.height / 2, "y1": line.y + line.height / 2}}
        for line in lines[:110] if line.confidence >= 0.6
    ]
    return report
