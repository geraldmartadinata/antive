# OCR coordinate deskew (M4.2)

Hypothesis written before full 280-image benchmark: separating OCR boxes into rectified text rows will recover label/amount associations at ±5° without changing the recognized text, source image, total precedence, consent, or original highlight geometry. It will not correct recognition errors, perspective warping, curved paper, 90° rotations or mixed column orientations. Keep manual review for ambiguous/missing totals.

Method: [RapidOCR output contract](https://rapidai.github.io/RapidOCRDocs/main/en/install_usage/rapidocr/usage/) supplies N×4×2 quadrilateral points in TL,TR,BR,BL order; use the median of long-edge angle estimates of at least 3 confident elongated, consistent lines, reject inconsistent evidence and near-zero angles. Rotate corners by the inverse slope before the existing label/amount row merge. [OpenCV rotation transform](https://docs.opencv.org/3.4.9/dd/d52/tutorial_js_geometric_transformations.html) provides the standard rotation formula; no new dependency is necessary. Alternatives: rotate image before OCR (reruns/reprocesses image and can degrade text, rejected first), Hough lines (may follow tables/borders, unnecessary given box geometry), and globally relax the y tolerance (risk mixing different semantic rows, rejected). Only parser coordinate geometry changes; original boxes are returned for highlighting. The browser still requires explicit confirmation.

Fixtures: **new fully fictional** 40 originals, four layouts ×10 item variants; 7 angles (0, ±2, ±5, ±10) =280. This is not the unavailable report's original 40×5 RapidOCR image evaluation, nor the old independent 48-image Tesseract.js name-extraction research. Generator created solely for M4.2. Receipts explicitly marked CONTOH FIKTIF and BUKAN BUKTI PEMBAYARAN; no personal information, no payment data. Two public demo paths are replaced, old history is not rewritten.

```sh
python -m pip install -r backend/requirements-ocr.txt
python -m research.v5.ocr.generate --output /tmp/antive-ocr-fixtures
python -m research.v5.ocr.evaluate --fixtures /tmp/antive-ocr-fixtures --checkpoint /tmp/antive-ocr-replay.jsonl --output /tmp/antive-ocr-summary.json
python -m unittest discover -s tests -p 'test_v5_ocr.py' -v
```

Generator needs DejaVu Sans / DejaVu Sans Bold; specify `--font-dir` on other systems. Full benchmark uses real installed RapidOCR 3.10.1, same OCR result per before/after geometry; no training. Each completed image appended to checkpoint. The threshold is 40/40 at 0°, and on **each** +5° and −5° ≥32/40 correct & ≤2 wrong fill. ±2° and ±10° diagnostic, not extra acceptance conditions. Do not treat synthetic success as real receipt accuracy. Timing observed on local CPU; no production latency claim.
