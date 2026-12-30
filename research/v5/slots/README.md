# M3.1: Explicit slot extraction (development only)

162 synthetic utterances authored by A4 before edits in this branch. Generator source is the provenance and gold annotations, not a trained model. No real customer data, locked test, API key, or original receipt. The corpus includes 40 cash/colloquial cases, 60 financing cases across 12 wording families, 50 edges/abstention cases, 12 FX cases. It deliberately stresses named known bugs and does not represent population prevalence. These are development and regression results, **not an independent evaluation**.

Reproducible from repo root using Python 3.12.16, FastAPI 0.141.1, httpx 0.28.1:
 
    python -m research.v5.slots.generate
    python -m research.v5.slots.evaluate --output /tmp/slots.json
    python -m unittest discover -s tests -v
    node --test tests/test_impulse_reflection.cjs tests/test_receipt_ocr.cjs

CSV SHA-256: 473132dafdca23daf9e2c92057f7b8347882199a4e6d41cfdba1858f81a5a78d. The frozen replay reference and date (2026-12-20) keep FX results reproducible using the existing ECB snapshot; no current exchange rate is implied. DO NOT use this fixture as real conversion pricing.

## Scoring

Each explicitly specified supported slot is a positive; no unexpressed fees assumed zero. Exact means correct nonmissing gold; empty means a positive with no suggestion; wrong means a different nonempty suggestion including hallucinated values where gold is absent; correct_empty is a negative with no suggestion. Positive exact rate = exact / positive_n. Wrong rate = wrong / all 162, including nonempty suggestions on gold-empty rows. Wilson 95% intervals for both proportions and slice summaries are in each JSON. Item comparison is case-insensitive, otherwise exact. HTTP via FastAPI TestClient invokes actual `POST /api/parse` and asserts no transaction writes, requires confirmation; raw extraction separately tests field-only parser before HTTP safety policy. Interest is not exposed in current HTTP DTO, so score only at field-only layer. Payment and recurring are diagnostic (n=4/1), not claimed performance.

| HTTP field | positives | exact baseline | exact after | empty after | wrong after / 162 |
|---|---:|---:|---:|---:|---:|
| Item | 156 | 138 | 154 | 2 | 1 |
| Price | 143 | 132 | 139 | 4 | 2 |
| Method | 136 | 128 | 132 | 4 | 0 |
| Tenor | 74 | 56 | 74 | 0 | 0 |
| DP | 65 | 64 | 64 | 1 | 0 |
| Fee | 74 | 73 | 73 | 1 | 0 |

Requested HTTP thresholds: price 97.20% ≥90%, tenor 100% ≥80%; wrong rates 1.23% and 0% ≤3%. Raw interest exact 62/62, 0 wrong; field-only price wrong 5/162 (3.09%), notably on unclear/held cases; raw item 8/162 wrong, so raw fields are not release-safe on their own. The HTTP guard must stay. 74/74 synthetic tenor is not assurance on unobserved language. Wilson intervals are descriptive because family dependence exists.

## Experiments (sequential; no training)
- Baseline `baseline.json`, frozen before code changes at integration base 0dce08a.
- Step 1 `step_dong.json`: hypothesis Indonesian particle is not VND when no adjacent bare FX numeric evidence; retain ambiguous bare amounts and explicit Vietnam qualifiers. Five pre-fix failures, two test methods pass after. Old FX four tests pass. Six HTTP prices recovered.
- Step 2 `step_fx_item.json`: preserve explicit personal-purchase item from foreign-price boundary without converting ambiguous currency or relaxing stale FX. Eight target failures before, corrected after; genuinely explicit USD with current reference remains convertible, so negative probe uses ambiguous dollar. Four new FX methods and six old bilingual methods pass. Seven HTTP items recovered.
- Step 3 `step_tenor.json`: explicitly stated one-year duration and repeated payment count, without assuming bare quantities are financing or treating alternatives as known. Seven failing subcases before, two methods pass after; old parser-review 8/8. Tenor 56→74; simultaneous price/payment correction in repeated-payment case.
- Step 4 `step_item.json` and full `final.json`: remove known social/interjection framing and identify financing-first noun phrase without inferring an item when absent. Five before failures, two methods pass after. Items 151→154; two fewer wrong slots and one fewer empty item. No pretrained weights or decision logic changes in extract._route.

Full Python suite: 105 run (104 pass, one pre-existing optional experimental XGBoost demo skip), exit 0. Node reflection + receipt suite 22/22, exit 0. No new dependency. Primary implementation references: [Python re](https://docs.python.org/3.12/library/re.html) (bounded codepoint-aware regex), [ECB reference rates](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html) (reference only; no real-time conversion), existing V4 extractor and confirmation contract. CRF remains deferred: no 500 span-annotated utterances and acceptance thresholds met in development.

## Remaining errors
S030 payment phrase "bayar sekali" unrecognized. S032/131 fee phrasing can collide with sticker amount. S115/116 capitalized interjections trigger conservative third-person hold (do not relax without intent safety evaluation). S117 percentage DP yields absent payment method, intentionally no inferred cash amount. S137 per-piece price remains a candidate despite ambiguous quantity; S139 informational query gives fallback item/price but intent stays clarification and no auto write. S148 zero DP via "enggak ada" unrecognized. These are preserved in the per-case JSON; no deletion/label tuning. Next independent A6 review should rerun after integration with V5/SHAP changes. No locked evaluation and no production changes.
