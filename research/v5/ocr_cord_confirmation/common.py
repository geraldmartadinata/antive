"""Frozen CORD gold and deterministic image transforms; no OCR or test I/O here."""
from __future__ import annotations

import io
import json
import re
import unicodedata
from typing import Any

import numpy as np
from PIL import Image, ImageFilter, ImageOps

SEED = 20261230
CONDITIONS = ("original", "resolution_40", "blur", "tilt_plus5", "photo_sim")
MAX_IDR = 10**12


def normalize_idr(value: Any) -> tuple[int | None, str | None]:
    """Read a single annotated whole IDR amount, never infer from other fields."""
    if value is None:
        return None, "missing"
    if not isinstance(value, str):
        return None, "multiple_or_nonscalar" if isinstance(value, (list, dict)) else "invalid_type"
    s = unicodedata.normalize("NFKC", value).strip()
    if not s:
        return None, "missing"
    s = re.sub(r"^(?i:rp\.?|idr)\s*", "", s)
    if not s:
        return None, "missing"
    # Plain integer or uniform groups of exactly three, optionally followed
    # by an explicit zero decimal suffix with the opposite group separator.
    if re.fullmatch(r"[0-9]+", s):
        digits = s
    elif re.fullmatch(r"[0-9]{1,3}(?:\.[0-9]{3})+", s):
        digits = s.replace(".", "")
    elif re.fullmatch(r"[0-9]{1,3}(?:,[0-9]{3})+", s):
        digits = s.replace(",", "")
    elif re.fullmatch(r"[0-9]+[.,]00", s):
        digits = s[:-3]
    elif re.fullmatch(r"[0-9]{1,3}(?:\.[0-9]{3})+,00", s):
        digits = s[:-3].replace(".", "")
    elif re.fullmatch(r"[0-9]{1,3}(?:,[0-9]{3})+\.00", s):
        digits = s[:-3].replace(",", "")
    else:
        return None, "ambiguous_or_noninteger_format"
    if len(digits) > 13:
        return None, "out_of_bounds"
    amount = int(digits)
    return (amount, None) if 0 <= amount <= MAX_IDR else (None, "out_of_bounds")


def _strict_object(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate annotation key")
        out[key] = value
    return out


def _reject_constant(value):
    raise ValueError("nonfinite annotation constant")


def gold_total(ground_truth: str) -> tuple[int | None, str | None]:
    try:
        obj = json.loads(ground_truth, object_pairs_hook=_strict_object, parse_constant=_reject_constant)
    except (TypeError, ValueError):
        return None, "invalid_annotation"
    if not isinstance(obj, dict):
        return None, "invalid_annotation"
    parse = obj.get("gt_parse")
    if not isinstance(parse, dict):
        return None, "invalid_annotation"
    total = parse.get("total")
    if total is None:
        return None, "missing"
    if not isinstance(total, dict):
        return None, "multiple_or_nonscalar"
    return normalize_idr(total.get("total_price"))


def _encode(image: Image.Image, kind: str) -> tuple[bytes, str]:
    out = io.BytesIO()
    if kind == "jpeg":
        image.save(out, format="JPEG", quality=72, subsampling=2, optimize=False, progressive=False)
        return out.getvalue(), "image/jpeg"
    image.save(out, format="PNG", compress_level=6, optimize=False)
    return out.getvalue(), "image/png"


def _photo(image: Image.Image, ordinal: int) -> Image.Image:
    """Fixed mild perspective, directional light, sensor noise; label-independent RNG."""
    w, h = image.size
    source = [(0, 0), (w-1, 0), (w-1, h-1), (0, h-1)]
    dest = [(0.04*(w-1), 0.03*(h-1)), (0.96*(w-1), 0.05*(h-1)),
            (0.98*(w-1), 0.96*(h-1)), (0.02*(w-1), 0.97*(h-1))]
    a, b = [], []
    for (x, y), (u, v) in zip(dest, source, strict=True):
        a.extend([[x, y, 1, 0, 0, 0, -u*x, -u*y],
                  [0, 0, 0, x, y, 1, -v*x, -v*y]])
        b.extend([u, v])
    coeff = np.linalg.solve(np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64))
    warped = image.transform((w, h), Image.Transform.PERSPECTIVE, tuple(coeff),
                             resample=Image.Resampling.BICUBIC, fillcolor=(245,245,245))
    arr = np.asarray(warped, dtype=np.float32)
    # Mild diagonal light gradient: factor 0.82 at one corner and 1.08 at the other.
    light = (0.82 + 0.13*np.linspace(0, 1, w, dtype=np.float32)[None,:]
             + 0.13*np.linspace(0, 1, h, dtype=np.float32)[:,None])
    rng = np.random.default_rng(np.random.SeedSequence([SEED, ordinal, 4]))
    noise = rng.normal(0.0, 4.0, arr.shape).astype(np.float32)
    return Image.fromarray(np.clip(np.rint(arr*light[:,:,None] + noise), 0, 255).astype(np.uint8), "RGB")


def transform(raw: bytes, condition: str, ordinal: int) -> tuple[bytes, str]:
    if condition not in CONDITIONS:
        raise ValueError("unknown condition")
    with Image.open(io.BytesIO(raw)) as source:
        kind = {"JPEG":"image/jpeg", "PNG":"image/png", "WEBP":"image/webp"}.get(source.format)
        if kind is None:
            raise ValueError("unsupported original image format")
        if condition == "original":
            return raw, kind
        image = ImageOps.exif_transpose(source).convert("RGB")
    w, h = image.size
    if condition == "resolution_40":
        resized = image.resize((max(1, round(w*0.4)), max(1, round(h*0.4))), Image.Resampling.LANCZOS)
        return _encode(resized, "png")
    if condition == "blur":
        return _encode(image.filter(ImageFilter.GaussianBlur(radius=1.5)), "png")
    if condition == "tilt_plus5":
        return _encode(image.rotate(5.0, resample=Image.Resampling.BICUBIC, expand=True,
                                    fillcolor=(255,255,255)), "png")
    return _encode(_photo(image, ordinal), "jpeg")
