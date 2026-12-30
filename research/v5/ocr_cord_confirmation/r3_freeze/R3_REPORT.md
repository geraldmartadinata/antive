# CORD v2 OCR R3 final owner-authorized rule, validation only

Source: immutable commit `a08c1d38a08af5d84e6036bf6669ba4a3ecb5a2f` tree `3f309c6f75e1d4ece91ff2dcc58ab249695a0012`, direct parent R2 `978f2cbc599b053361ec5c80630e062f08170e72`, production-source main `176eb5332d204e23765d06d79ebf6f3573d43a84`. Only `antive/ocr.py` and `tests/test_ocr_cord_rules.py` changed. Exact OCR source SHA256 `2065c051ddf4134bb27720f594f5b9fdb9dff106b4a2c4105b8cd72a48007680`; patch SHA256 from R2 `0af40e81f88d8d25d8c10ac0ed5a02695d383dbbeab4e36a64e1bb3020069263`; from main `2ce553e956116db7a7b8c2007047eeeb82295dae83dad7775873fa46d2ece587`. No remote ref, no push, no PR, no deployment, no retraining, no model/JS/transport changes.

Rules: middle-row payable label now requires positive neutral evidence (one isolated plain positive integer quantity cell, 1–3 digits), rather than prefix denylist. Unknown lexical prefixes cannot supply an item price, but an independently recognized subsequent total remains usable. Multiple explicit payable cells retain R2 conflict/ambiguity abstention. A short bare 1–3 digit unmarked number after a dotted label is ambiguous; currency-marked or well-formed amounts and distinct colon/space label delimiters preserve ordinary small totals. This is a contextual format rule, not a global minimum payable amount. All examples in tests and reviewer probes are fictional, not held-out-derived. A6 independent source-only review passed 36/36 fictional probes, focused tests 7/7. No R4, no adjustments after freeze.

One frozen validation-only rules replay after A6 review, same already captured actual baseline HTTP geometry and gold, no OCR reruns, no train/test/confirmation access; cache SHA256 `c9f37d35f32ee8b74dfa63d4e60192b0e9fe1b78260bdef8fb7ad47e600d1c8a`; only aggregate kept here. Validation parquet SHA256 `0d0f6dac11fdcc549de2746aa9f53136a3bc22a2a1aff2b0b847f7622ad60c15`; exact primary protocol commit `9f11a6b73c076a5101cb62a4d546292526d36e82`, transform/gold code SHA256 `6f9fe97468d743fcf91e3a43865184429d45fb7984c4e9ecd2f50715c35f023d`. Identical runtime/pinned weights, predeclared 500 unit cohort and 490 eligible transformed units, 35 upload rejections and 10 missing gold exclusions. Validation aggregate `r3-validation.json` SHA256 `b3fa3817ee344a93d8c6fae683377087000670c2025d116d9ca9aa45d0c36ea2`.

| Condition | Eligible | Correct main/R2/R3 | Wrong main/R2/R3 | Empty main/R3 | HTTP413 |
|---|---:|---:|---:|---:|---:|
| Original | 98 | 52/64/64 | 4/4/4 | 28/16 | 14 |
| 40% resolution | 98 | 63/76/76 | 1/1/1 | 34/21 | 0 |
| Blur | 98 | 58/68/68 | 2/2/2 | 30/20 | 8 |
| +5° tilt | 98 | 53/63/63 | 3/3/3 | 29/19 | 13 |
| Photo simulation | 98 | 63/76/76 | 4/4/4 | 31/18 | 0 |
| Overall | 490 | 289/347/347 | 14/14/14 | 152/94 | 35 |

No aggregate deterioration vs R2; no baseline new wrong or correct losses. The 490 eligible units are five conditions of 98 receipts, not independent receipts. This is development evidence only, not held-out superiority or confirmation evidence. No real receipt text/images, row-level data, numeric predictions/gold or test metrics included.

Exact CPython 3.12.16, RapidOCR 3.10.1, ONNX Runtime 1.32.0, Pillow 12.3.0, NumPy 2.6.0, PyArrow 25.0.1; identical local ONNX det `090f04abcd9d9a7498bc4ebf677e4cb9bdce1fe4197ddb7e529f1ef44e1ff94f`, rec `6f327246b50388f3c176ae304bd95767ea6dc0c9ae92153ef8cbe210b3c14884`, cls `e47acedf663230f8863ff1ab0e64dd2d82b838fceb5957146dab185a89d6215c`. Privacy wrapper SHA `00419611aef68d196d6a2484c643aded4ea4177cdd7837a89a709c28f06837f2`, ORT_DISABLE_TELEMETRY=1 before import, OS isolated network namespace + Python socket block. No real data transmitted.

Final native OCR fictional fixture regression: 280/280 complete, 40/40 per angle 0, ±2, ±5, ±10, no new wrong or empty. Fixture manifest SHA256 `c5432f920138d77ccc9565b747128d0c35d7e13ed7a4bbb762f97d7cf6f3a9d6`. Original generator/evaluator source from `aefc7d750fe1be838fa09f5ea1cd12f9f347485c`, generator SHA `8d6eb2b96bc05d814fb56bd9b41ddd90fee81991c6e148df3311b1302a5e581a`, evaluator SHA `f3387c10d5d2499b8b0bcd10d4ddec4162f793c6c068b409a950425b91e64464`; each image recognized once and both geometries parsed from identical boxes. This checks separate fictional tilt benchmark, not CORD held-out.

Full final suites: Python117 total, 116 pass and one existing optional XGBoost demo artifact skip; Node22/22, no skips; exit0. Candidate working tree clean and all test source unchanged since freeze. Owner-private source-only bundle from main 4161 bytes, SHA256 `27f688cce5141b9ec6a1fb24be2448f164d401f9cac01bc95e7314a42464e270` verified. R3 engineering/dev gates PASS; no conclusion about independent confirmation.
