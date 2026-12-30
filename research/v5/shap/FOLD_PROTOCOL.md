# M2 development-only calibrated HTTP fold replay (not locked evaluation)

Run only on G1 frozen fictional train corpus SHA
dd23e638b6809d978b5cfb85a00129f8fd1bc29ce54024a8da05f806c894e878,
with A1 exact five-by-three family plan and selected outer fold checkpoint.
No classifier fit; no final candidate manifest creation; never open owner /
Claude's locked 120 cases. Per-fold report and digest permit interruption
and verified resume. All case rows contain IDs/labels/codes only, not text.

Candidate systems B2/L1/L2/L3: require completed A1 fold file hashes and
A3 outer calibration .json, .export.json and scaled model/background.
Check T, thresholds, raw and scaled SHA linkage, model file bytes, outer
OOF exact ID/family/gold and complete held-out membership. Temporary
directory holds copied hashed model/background/runtime and a
**development-only** manifest consumed by isolated evaluation_context.
It is removed even on failure. Evaluate real ASGI /api/parse with
socket egress disabled, after one unrelated warmup; capture predictor and
extractor once (FX/English bypass null spans). Fold B1 uses a separate
process from exact untouched production commit 65cabdb with its actual
V4 app, not the candidate adapter. Each app keeps its own FX date/reference;
freeze request today 2026-12-30 and actual FX reference day, disclose rate
reference differences. Do not attribute app changes wholly to new weights.

Stages: raw, threshold, V4 guard, U1, U2, U3, extract, draft, HTTP.
Report per-stage support, 3-class macro-F1/accuracy, false expense and
denominator, intervals via shared A3 metrics (5000 family-cluster
bootstrap, seed1216; Wilson for proportions), per-class precision/recall/F1,
cost, coverage, risk, adjacent correct→wrong and wrong→correct with
comparable denominator; descriptive HTTP slice metrics. Preserve
bypasses as null before draft: full HTTP includes every outer member.
For candidate (calibrated) raw/threshold compare separately against A3
OOF predictions when no model bypass/FX conversion/English path; FX
rewrites cannot be compared to original text logits. Compare top raw
confidence within 1e-8; count all drift and IDs, do not hide mismatches.
SHAP checks additivity ≤1e-10 and actual final label; historical V4 panel
mismatch remains factual, candidate mismatch is gate failure.
Actual CPU predictor elapsed and local ASGI wall timings warm per fold are
only descriptive, not the separate frozen-candidate latency gate.

No slot labels exist in this intent corpus; do not synthesize slot errors.
All output includes exact input/model/calibration/script hashes and source
commit. A completion digest companion authenticates a resumed report;
different input or altered checkpoint fails closed.

After all 25 HTTP fold reports and digest markers exist, pool:
```sh
python -m research.v5.shap.aggregate_folds --fold-root <fold-report-directory> \
  --corpus <G1-intent_corpus.csv> --plan <fold_plan.json> --output <pooled.json>
```
Validates exact 1500 common outer cases/300 families in each system and
all checkpoint digests, same app commit for candidates, frozen V4 baseline.
Reports pooled HTTP metrics and paired candidate−B1 differences in
macro-F1, accuracy, mean cost, class recall and false-expense rate using
5000 identical family-cluster bootstrap draws (seed1216). Development
architecture order: lower false-expense count, lower cost, higher macro-F1.
This is not the locked release decision.
