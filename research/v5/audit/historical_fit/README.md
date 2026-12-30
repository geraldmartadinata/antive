# Historical fit diagnostic, independent A4 after Gate 1

Source gate `710dc60a674f278e93ad538f01f9c7760bdea774`. Protocol committed before fit (`c5b3fd0`); exact original-script reproduction and T3/T4 fixed script checkpoint `7965a124`. No production weights overwritten; no candidate model selected or trained here. All text fixtures in these experiments were already public, synthetic and exposed. They are not the owner's locked independent set.

## Reproduce on one thread
From repo root, Python 3.12.16 and numpy 2.3.5, scipy 1.17.0, scikit-learn 1.8.0, joblib 1.5.3, threadpoolctl 3.6.0 (versions installed, exact recovered requirements).
```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1
(cd research/v5/wip/archive/v4 && python -B training/train.py /tmp/v4-retrain-new)
python -B -m research.v5.audit.historical_fit.compare_original --retrained-dir /tmp/v4-retrain-new --output /tmp/v4-compare.json
python -B -m research.v5.audit.historical_fit.diagnostics --output-dir /tmp/v4-t3t4-new
python -B -m research.v5.audit.historical_fit.summarize --input-dir /tmp/v4-t3t4-new --output-dir /tmp/v4-t3t4-packaged
```
Original train.py refuses existing output; use a fresh arbitrary directory. This run's fold outputs were captured immediately after each fit; consolidated `diagnostic_runs.json` preserves all row predictions, fold counts, scenario overlaps and metrics. No hidden tuning. `descriptive_intervals.json` is a supplemental exploratory recorded-scenario bootstrap (5,000 replicates seed1216) and row Wilson interval; it does not alter the preregistered diagnostic or account for shared author templates/fold-training dependence.

## Original V4 reproduction
Exact byte hashes reproduced for fit.csv (4,089), development.csv (466), grid.csv (120 combinations), predictions_dev.csv (466). Original script reports runtime parity 466/466 and selected exact configuration scales=.70/.95/1.30/1.05/1.15, C=2, expense=.55, purchase=.70. All metrics/config identical: development macro-F1 .919329, accuracy 428/466, false expense 0/311. Metrics JSON differs **only** in model_sha256. Rebuilt weights are not bit-identical (new SHA 33bff12d0fba9e7e4f6b33304120ac9af7dc642b582529936065b2c6d62c2f68 vs original e8271d20c0f372944a4e50b33a3eea2444093e221257714a356b322007858032). Max absolute coefficient difference 1.2734258092450546e-13; max dev probability difference 1.1746159600534156e-13; IDF and vocabulary ordering exact. Numerical backend/platform can affect last bits; exact cause unproven. Model file kept immutable; rebuilt file used in /tmp only. Delta is tiny but not byte parity. See JSON and original stdout.

## T3 500 authored train and old 150 exposed test (raw LR argmax)
Reviewer exact hyperparameters not given: used archived parameters (C2, selected scales, min document frequency 2 on train, sublinear TF-IDF/L2 per block) for all three variants without tuning on test. Each fit uses vocabulary/IDF from its training rows only. The old 100 validation rows were not used.

| Features | Correct /150 | Macro-F1 | False expense /100 | Fixed threshold + old V4 gate F1 |
|---|---:|---:|---:|---:|
| Character+word | 83 | .548856 | 17 | .583067 |
| Five blocks | 138 | .919363 | 3 | .887870 |
| Handcrafted cue/context/event only | 137 | .912665 | 3 | .875694 |

Exploratory paired scenario bootstrap all-five minus character+word +.37051 CI [.26937,.46939], handcrafted-only minus all-five -.00670 CI [-.02187,0]. Results support reviewer direction (much larger contribution from engineered signals, only 1 label advantage with all blocks), but do not reproduce the exact reviewer .48/.93/.93. Not a claim that engineered features generalize better: rows and cues were already exposed. Authorship chronology remains unknown.

## T4 row-random versus recorded-scenario grouped folds (750 rows)
Character+word pipeline fixed as T3, seed1216, 5 folds. Row-random OOF 744/750 macro-F1 .992008 with 727/750 rows sharing scenario IDs with their respective training folds. Recorded-scenario grouped OOF 676/750 F1 .901358, zero recorded-scenario overlap. Difference -.09065, exploratory paired scenario CI [-.13229,-.05674]. Original 500/150 template split F1 .548856 (T3). The row-random high score reproduces reviewer's leakage concern, while zero **recorded** scenario overlap does not establish independent families: pooled 750 set can still repeat shared phrases across original split scenarios. Neither row-random figure nor old exposed 150 is release evidence; the new V5 family nested CV and owner-set evaluation remain separate.

## Limitations
Original artifact provenance is now recovered, but training label author, exact author prompts and whether regex cues were chosen before looking at each test sentence are not known. Historical data is synthetic, repeated templates and shared author style; intervals are descriptive. No V5 training or evaluation was performed by this A4 diagnostic. 
