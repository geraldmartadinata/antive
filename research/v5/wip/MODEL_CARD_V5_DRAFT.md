# MODEL_CARD_V5 — technical draft (development only)

**Status: L1-C2 REJECTED at pre-freeze regression gate; no release, deployment or locked test.** D06 selected L1 for development, but actual final fit did not preserve V4 false-expense safety. Coordinator authorized the single predeclared L2-C0.5 fallback in commit 33f70392b4e6d927b8332378149922916bda0f03. This card is historical evidence for rejected L1 only, not the fallback card.

## Pre-freeze actual HTTP regression (FAILED)
Source A5 research/v5/shap/final_l1/open_regression_summary.json, report source commit adbffe83804c469572e79936e823778aaaddd30b; baseline 65cabdb553c9c162741453dcf3ae2f29c1e6fa25. Candidate model dba5e842..., temp manifest 0d7723dee203580f5b3e32c87525f231cb6f33b23e958ff2dbd798376d328ab1. Matched FX replay Dec18 snapshot with Dec26 today; not current FX. Values are actual full HTTP results; previous pooled nested development selection was a different experiment.

| Open set | V4 macro F1 | L1 macro F1 | V4 false expense | L1 false expense |
|---|---:|---:|---:|---:|
| old150 | .841037 | .781181 | 0/100 | 0/100 |
| recovered466 | .881675 | .831265 | 0/311 | 2/311 |
| U3 120 | .975102 | .966768 | 0/80 | 0/80 |
| new dev150 | .746394 | .824337 | 0/100 | 2/100 |

Exit 1; four new false-expense IDs are dev-012-clarify, student-student6-clarify, C071-1 and C071-4. All error traces stayed expense through raw/threshold/guard/HTTP rather than being corrected; pascabeli reason, no FX involvement. No tuning, no extra guard patch, no locked inspection. Do not hide safety failures behind macro F1 gain on dev. A5 full open regression report compressed SHA 635513e03cc23be4c12db2abe82de43ba912c0253bff9f02e36253e00155e361. Actual V5 SHAP additive parity 886/886 on regression; operational synthetic audit 660/660 HTTP SHAP checks (max 1.776e-15), size pass 3,509,912 B, warm predictor p95 7.239076ms (95% bootstrap interval 6.308925–8.843933ms, n250), local ASGI HTTP p95 21.730269ms (n250), EPYC 7763 shared host, not hosted deployment latency. Operational pass does not override regression fail. Full results in research/v5/shap/final_l1/candidate_audit.json.

## Intended use
Classify a text input into purchase, expense or clarify so downstream confirmation/extraction rules can form a draft. Neither the intent classification nor SHAP is a probability of impulsivity, regret or financial wellbeing. A user-confirmed draft is required; avoid automatic transactions. Clarify abstention is intentional; the highest cost error is an expense draft from a nonexpense input.

## Corpus and ownership
Only the new synthetic Indonesian/casual bilingual corpus is used for V5 fitting, with 1,500 train rows (300 semantic families, five variants each, 500/class) and 150 development rows (30 families, 50/class). No user records, real receipts, raw reports, contact or original private documents. Exact corpus SHA256 dd23e638b6809d978b5cfb85a00129f8fd1bc29ce54024a8da05f806c894e878, path research/v5/data/intent_corpus.csv; G1 710dc60a674f278e93ad538f01f9c7760bdea774. EVAL_PROTOCOL SHA49bc19df663d31f14738c924ff1f8a68e33d4f8742e1a3c245e8d828409c9aa5. Old V4 fit/dev recovered separately for historical audit, not V5 fit. No locked test accessed by fitting agents.

## Architecture and training
Multinomial L2 logistic regression, C=2; LBFGS max_iter1000 tol1e-5. Runtime label order clarify,expense,purchase; exact ties clarify > purchase > expense. Five V4 feature extraction blocks in order character, word, sequence (ordered cues), context, event; sublinear L2 TF-IDF with fold-local vocabulary/IDF and min document frequency 2. Fixed scales 0.7,0.95,1.3,1.05,1.15, absorbed into respective coefficient blocks on JSON export. Model margin = intercept + sum(block coefficient × normalized feature); softmax over the three margins. Background is training-only mean of normalized feature vector, aligned exactly to each vocabulary order. Explain model margin to another class with linear feature contributions, not downstream guard decision; SHAP is additive to that margin, not causal. Deploy candidate requires exact model and background hash binding.

Outer five/inner three StratifiedGroupKFold shuffle seed1216: no family overlap, fold-local fit. Each C in .1,.5,1,2,5,10 checked; inner raw mean cost minimum then max macro F1 then lower C. Cost matrix in runtime label order [[0,10,2],[1,0,3],[1,10,0]]. On each selected inner OOF only, fit scalar temperature NLL and thresholds; never use held-out outer data to choose calibrator. Outer complete HTTP metrics select architecture; then C via pooled inner grids. D06 selection commit 9de9da3b695857c37e92727f00bbddf97556d178, record research/v5/configs/final_selection.json: L1 grouped development complete HTTP false expense 0/1000, mean cost .20266667, macro F1 .81512749 (n1500); pooled repeated inner grid C2 mean cost .32716667 (n6000, not independent rows). Outer raw L1 macro F1 .908911; B2 .873833; L2 .887179; L3 .909466. Raw ablations are diagnostic, not selection. Independent A1 audit exactly reproduced all 17 raw ablation and 7 baseline-layer report rows (1,152 scalars and confusion matrices) using paired stratified family bootstrap 5000 seed20261230. drop-event +.009883 raw F1, CI includes zero; L3 raw delta also includes zero. Raw > guarded does not imply a better transaction experience.

## Final refit artifacts (observed raw)
Final architecture/C fixed first. Five crossfit folds on the 1500 train rows: each held out once, then all train rows refit full model. Dev150 diagnostics separate; does not calibrate final model. Final plan SHA256 3b84cf88b1d7582d62f4913f6ac5198abbcd08b42247a172863478095c5de1e5; full_train_oof.jsonl SHA256 a5b37753aa0b2a68463c50cb342ebfd5aa5c34802246d7419d176ff4fbcf6b2f. Raw outputs under research/v5/results/final_raw/L1:
- model_raw.json: 2,845,749 bytes, SHA256 279d7cc2dd192fc15a1ebc5214d85e9abc148fe4e0696123b45c5ad086a5ed1a.
- background_raw.json: 664,413 bytes, SHA256 9a29b93b62a0beabb1e60981cb556f06b3b29a18240f0f56ffa19fcaa8c1b11e.
- Vocabulary block dimensions 19,941 / 7,827 / 1,421 / 155 / 484 (=29,828); raw portable max absolute logit parity error 6.217249e-15 on checked validation rows.
- Raw placeholder thresholds expense .55 / purchase .70 are not final. A3 fit temperature and thresholds from final train OOF only; divides coefficients/intercept by T, does not alter feature IDFs/background means; rebinds reference to scaled model hash.

## Final calibrated candidate (development only)
A3 export commit 39fa9862867a6682c03c0a5b2c8b537e1b6c7931. Temperature T=.976617700350258; selected expense threshold .85, purchase threshold .55; unclear falls back to clarify. Temperature optimization NLL .25832153 → .25822654, small improvement on calibration-training OOF. Threshold grid .50 to .95 step .05 on each nonclarify class, minimum cost then macro-F1 and conservative thresholds. OOF threshold-fit results (not unbiased estimate, no HTTP): macro F1 .899235206, mean cost .14, coverage .6026667, 3/1000 false expense. D06 outer complete HTTP validation and this calibration training output are distinct. Do not compare as if both were held-out candidate performance.
- research/v5/results/final/candidate/model_v5.json: 2,845,499 bytes, SHA256 dba5e842afe78743e891b4da4316070da6261ce4975b5e48850a78b1779c6baf.
- candidate/background_v5.json: 664,413 bytes, SHA256 174ce24e9147e170391eb45fa477ff8286721369b0565f356c1beb803e091d9f. Total model + reference 3,509,912 bytes.
- candidate/calibration_export.json SHA b33521778ccd6293f20b5f66884d962d26474dd5e54b6f932431597a89734fe2.
- final_export_report.json SHA 5b5d4bc4a639403260efdaf56e219237c574825f5bcf8170dd571d0cb7bf7d46.
- full_train_calibration.json SHA a81d4c31017c0724de9417cb899c65e4e1b92b108781138df06e8b1e214adb83.
Independent A1 verification recalculated the four export file hashes above, all 29,828 feature IDFs and vocabulary order unchanged, each of 89,484 coefficient entries and three intercepts equals raw/T exactly (maximum discrepancy 0), background means byte-equivalent as parsed arrays and n=1500, correct model hash binding. No frozen manifest yet at export checkpoint; G2 coordinator only.

## Reproduce
Python 3.12.16, NumPy2.3.5, SciPy1.17.0, sklearn1.8.0 (pinned requirements-ml.txt). Run only in the authorized development branch containing G1 and D06 commits. Use single-thread BLAS env. Per-fold checkpoint and push then assemble:
```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for k in 1 2 3 4 5; do
  python -B -m research.v5.src.final_fit \
    --input research/v5/data/intent_corpus.csv \
    --gate1-commit 710dc60a674f278e93ad538f01f9c7760bdea774 \
    --corpus-sha256 dd23e638b6809d978b5cfb85a00129f8fd1bc29ce54024a8da05f806c894e878 \
    --protocol-sha256 49bc19df663d31f14738c924ff1f8a68e33d4f8742e1a3c245e8d828409c9aa5 \
    --selection-commit 9de9da3b695857c37e92727f00bbddf97556d178 \
    --system L1 --C 2 --output research/v5/results/final_raw/L1 --fold "$k" || exit 1
  # Verify checkpoint and push through coordinator policy before next fold.
done
python -B -m research.v5.src.final_fit \
  --input research/v5/data/intent_corpus.csv \
  --gate1-commit 710dc60a674f278e93ad538f01f9c7760bdea774 \
  --corpus-sha256 dd23e638b6809d978b5cfb85a00129f8fd1bc29ce54024a8da05f806c894e878 \
  --protocol-sha256 49bc19df663d31f14738c924ff1f8a68e33d4f8742e1a3c245e8d828409c9aa5 \
  --selection-commit 9de9da3b695857c37e92727f00bbddf97556d178 \
  --system L1 --C 2 --output research/v5/results/final_raw/L1 --assemble
```
Resume from exact complete hashes rather than re-fit. Do not run against different corpus/protocol or main. Then reproduce the calibrated export (only from verified final raw checkpoints):
```bash
python -B -m research.v5.src.calibration_final \
  --raw research/v5/results/final_raw/L1 \
  --selection-commit 9de9da3b695857c37e92727f00bbddf97556d178 \
  --output research/v5/results/final \
  --candidate-dir research/v5/results/final/candidate
```

## Limitations
All training/evaluation data synthetic and curated, likely correlated through author style despite family split. No real-world rate, fairness or calibration across demographic/population groups established. OOF arms share same held-out IDs, and model choice uses those development outcomes. Zero false-expense observations on selection data not a guarantee of zero live errors. Raw classifier and end-to-end draft behavior intentionally differ because guard/extractor/HTTP layers. Need release gate on untouched locked set, historical regression, slots, OCR, SHAP faithfulness, package/latency and deployed endpoint evidence; no deployment or locked gate confirmed here. Use explicit uncertainty UI, fallback clarification, user confirmation, no financial/psychological claims.
