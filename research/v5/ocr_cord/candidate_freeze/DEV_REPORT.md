# CORD v2 OCR parser development (validation only)

Base: `176eb5332d204e23765d06d79ebf6f3573d43a84` (current production-source main after PR #8). No held-out test rows, images, labels, traces, metrics, or outcomes were made available to this developer. Validation only, no sampled train, no retraining or model changes. All 100 validation receipts and all five predeclared variants were used; gold excludes 2 missing totals in each condition. Dataset revision `7f0115a4b758a71d6473b8d085751692da2fef98`; validation parquet SHA256 `0d0f6dac11fdcc549de2746aa9f53136a3bc22a2a1aff2b0b847f7622ad60c15`. Protocol source `9f11a6b73c076a5101cb62a4d546292526d36e82`; transform/gold code SHA256 `6f9fe97468d743fcf91e3a43865184429d45fb7984c4e9ecd2f50715c35f023d`, privacy amendment `48508b4fd6b9fb8cec8e2355841735285692db59`.

Baseline: actual `/api/ocr/parse` HTTP path with original app consent, fixed protocol transforms, unchanged 4MB upload cap, exact default RapidOCR inference; raw geometry was cached privately. For each HTTP200, original parser recomputation matched API draft price. Candidate replay on exactly the same cached geometry isolates parser rules, not OCR model/preprocessing or network changes. Output is aggregate only; raw OCR text, images, row records and gold values are not included. One interrupted development capture was restarted/resumed before official complete validation-only run. No official held-out rerun requested or performed here.

| Condition | Eligible | Correct base→R1→R2 | Wrong base→R1→R2 | Empty base→R2 | HTTP413 |
|---|---:|---:|---:|---:|---:|
| Original | 98 | 52→64→64 | 4→4→4 | 28→16 | 14 |
| 40% resolution | 98 | 63→76→76 | 1→1→1 | 34→21 | 0 |
| Gaussian blur | 98 | 58→68→68 | 2→2→2 | 30→20 | 8 |
| +5° tilt | 98 | 53→63→63 | 3→3→3 | 29→19 | 13 |
| Simulated photo | 98 | 63→76→76 | 4→4→4 | 31→18 | 0 |
| Overall | 490 | 289→347→347 | 14→14→14 | 152→94 | 35 |

58 empty→correct, no correct losses, no new wrong, all 14 wrong unchanged. 490 eligible transformed units are repeated conditions of 98 distinct receipts, not independent observations. Exactly 10 units excluded for missing gold. Upload rejections count separately and cannot improve with these parser-only rules.

Baseline diagnostics (201 eligible failures, mutually exclusive primary heuristic categories): explicit label unrecognized 94, upload rejection 35, total unreadable/not detected 24 and geometry row association 24 (joint third), other gold seen but not reliably linked to payable total 19, competing amounts 5. Secondary tags are nonexclusive. These categories are diagnostic inferences using exact gold visibility and anchored lexical/spatial evidence, not definitive causal truth when no gold is visible.

R1: general explicit payable labels and standalone label-dot/currency separators; exact aligned cell association (no arbitrary free-text lookup); explicit cash/change only after a fully parsed payable amount. No edits to OCR reader, deskew, image transform, browser preprocessing, intent model, SHAP, Vercel or transport. Independent R1 source SHA256 `bc8a6a227fedaeb390b37d1ea2bfdf68c4a078d32bd6992f63a361c584d17f43`; R1 source patch `560842e7a1d9ec773f7c1614502b48ad45ab31ecd4065ccb2184457901534651`.

R2, prompted by independent *fictional* adversarial probes only: if a geometry row contains multiple recognized payable-label cells, parse each independent field. Distinct amounts, unreadable/ambiguous fields, non-payable prefix => abstain (`ambiguous_total`); complete equal amounts may reconcile. Validation aggregate unchanged from R1. R2 OCR source SHA256 `6944328eaecc120389183cc28c4b8a411d471672d7e9af352fdd51e4e9cf7e76`; R2 patch SHA256 `53a2f2356c7473866688aca8201159b4f3a44d01cd6c16aa3f6fbbc126a5375a`. R1 synthetic run was stopped after it became superseded, not claimed as complete. No third round; no test-derived feature choice.

Runtime exact CPython 3.12.16, RapidOCR 3.10.1, ONNX Runtime 1.32.0, Pillow 12.3.0, NumPy 2.6.0, PyArrow 25.0.1, FastAPI 0.170.6, httpx 0.29.0, OpenCV headless 5.1.0.95, pyclipper 1.4.0, shapely 2.2.0, omegaconf 2.4.0. Native ONNX weights SHA256 det `090f04abcd9d9a7498bc4ebf677e4cb9bdce1fe4197ddb7e529f1ef44e1ff94f`, rec `6f327246b50388f3c176ae304bd95767ea6dc0c9ae92153ef8cbe210b3c14884`, cls `e47acedf663230f8863ff1ab0e64dd2d82b838fceb5957146dab185a89d6215c`. Privacy: `ORT_DISABLE_TELEMETRY=1` before import; isolated Linux network namespace, only loopback, no routes/no inherited socket fd; additional Python network socket blocking. No real CORD data transmitted.

R2 complete suite: `python -B -m unittest discover -s tests -v` exit 0, 115 total, 114 pass, one existing optional XGBoost demo artifact skip; `node --test tests/test_impulse_reflection.cjs tests/test_receipt_ocr.cjs` exit 0, 22 pass/no skips. A6 independent fictional source probes 9/9 pass and focused test groups 5/5. V4 intent model and SHAP background, OCR reader weights and thresholds, app UI, upload cap and deployment config unchanged.

Final R2 native OCR synthetic regression: 280/280 complete; all seven angles 0, ±2, ±5, ±10 each 40/40 correct, no wrong/empty. Fixture manifest SHA256 `c5432f920138d77ccc9565b747128d0c35d7e13ed7a4bbb762f97d7cf6f3a9d6`. Original frozen generator/evaluator source from aefc7d750fe1be838fa09f5ea1cd12f9f347485c, generator SHA256 `8d6eb2b96bc05d814fb56bd9b41ddd90fee81991c6e148df3311b1302a5e581a`, evaluation SHA256 `f3387c10d5d2499b8b0bcd10d4ddec4162f793c6c068b409a950425b91e64464`. Native OCR once/image, compare un-deskewed and deskewed geometry as original fixture protocol; this is separate from CORD.

Frozen candidate commit `978f2cbc599b053361ec5c80630e062f08170e72`, tree `09dad2529acfd26ea6fa92a3d957f23f27f4b68c` exact parent `176eb5332d204e23765d06d79ebf6f3573d43a84`. Only `antive/ocr.py` and `tests/test_ocr_cord_rules.py` changed. Local source-only bundle and aggregate logs; no push, PR, merge, deployment or held-out test.
