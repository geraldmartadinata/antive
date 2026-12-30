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

## Executed result — 280/280, synthetic only

Exact manifest (`results/fixture_manifest.json`) SHA-256 `c5432f920138d77ccc9565b747128d0c35d7e13ed7a4bbb762f97d7cf6f3a9d6`; OCR source SHA-256 `2fdf6de7926132f1877850054c7eee6bfebdcb6145b5a033ddae3ec5c20afd12`. RapidOCR 3.10.1, ONNX Runtime 1.32.0, Pillow 12.3.0, NumPy 2.6.0, CPU threads 2. Model hashes in `results/summary.json`; model files installed from the public dependency wheel, not committed. DejaVuSans font SHA-256 `57f73e11f51999432bf7ab22ce55b6f945d5eca1bf824404cfa9ec2e3718c84e`; DejaVuSans-Bold `a4c5bc453ca281d90ea079e596da7ae0dfeb5777497c29ec254e76d97ff6f890`. Per-image results and image hashes committed; generated 280 PNGs can be recreated from code and manifest, not uploaded as raw images.

| Angle | n | Original correct / empty / wrong | Deskew correct / empty / wrong |
|---:|---:|---:|---:|
| 0° | 40 | 40 / 0 / 0 | 40 / 0 / 0 |
| −2° | 40 | 40 / 0 / 0 | 40 / 0 / 0 |
| +2° | 40 | 40 / 0 / 0 | 40 / 0 / 0 |
| −5° | 40 | 0 / 40 / 0 | 40 / 0 / 0 |
| +5° | 40 | 0 / 40 / 0 | 40 / 0 / 0 |
| −10° | 40 | 0 / 10 / 30 | 40 / 0 / 0 |
| +10° | 40 | 0 / 40 / 0 | 40 / 0 / 0 |

Acceptance PASS: 40/40 at 0°, 40/40 on each ±5° and zero wrong fill. The two original/rotated geometry implementations consume the same real OCR boxes, so this tests coordinate grouping rather than recognition retraining. For any single 40/40 stratum, Wilson two-sided 95% lower bound ≈91.24% (zero wrong upper ≈8.76%); repeated angles of the same 40 fictitious originals are not 280 independent receipt sources. These engineered fixtures are intentionally text-column challenges, not diverse mobile camera or user receipt samples. No conclusion about general currency, poor lighting, perspective, names or real receipt accuracy. Unit geometry tests 3/3, full backend 100 tests (99 pass/1 legacy skipped), Node22/22, all exits 0. The new demo JPGs use an explicit item colon for UX (not part of benchmark); all 280 benchmark fixtures remain byte-identical.

Real local ASGI smoke `python -m research.v5.ocr.smoke_http --fixtures /tmp/antive-ocr-fixtures` (requires exact synthetic image hashes; no external requests) verifies the final two demo previews: `Parfum Melati`, Rp126.500; `Mouse Nirkabel`, Rp204.500; rotated +5° fixture total Rp47.000; each HTTP200, cache-control no-store. The same request without consent HTTP403. See `results/http_smoke.json`. Only total is expected for general benchmark fixtures; product title may need manual confirmation. Real smoke doesn't establish OCR name generalization or browser UI, and does not deploy.
