# MODEL_CARD_V5 — technical draft (development only)

Status: L1-C2 selected by D06; final raw fit observed. NOT a release, production, or locked-evaluation claim. Coordinator integrates after A3 final calibration and A5 freeze; replace pending calibration fields from exact artifact evidence, not estimated values.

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
- Raw placeholder thresholds expense .55 / purchase .70 are not final. A3 fits temperature and thresholds from final train OOF only; divides coefficients/intercept by T, does not alter feature IDFs/background means; rebinds reference to scaled model hash. Final calibrated artifact hashes, temperature and thresholds: pending verified A3 export. Never substitute placeholder thresholds.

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
Resume from exact complete hashes rather than re-fit. Do not run against different corpus/protocol or main. A3 handles final calibration command separately.

## Limitations
All training/evaluation data synthetic and curated, likely correlated through author style despite family split. No real-world rate, fairness or calibration across demographic/population groups established. OOF arms share same held-out IDs, and model choice uses those development outcomes. Zero false-expense observations on selection data not a guarantee of zero live errors. Raw classifier and end-to-end draft behavior intentionally differ because guard/extractor/HTTP layers. Need release gate on untouched locked set, historical regression, slots, OCR, SHAP faithfulness, package/latency and deployed endpoint evidence; no deployment or locked gate confirmed here. Use explicit uncertainty UI, fallback clarification, user confirmation, no financial/psychological claims.
