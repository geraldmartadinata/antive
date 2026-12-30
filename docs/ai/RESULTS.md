# Hasil Antive V5 — research evidence, release rejected; locked evaluation pending

Diperiksa independen A6 dari raw/archive/HTTP row predictions, **bukan uji terkunci**. Gate2 research evidence complete; frozen smoke/strict replay passed; V5 release rejected (both trials). Seluruh 1500 contoh OOF berasal dari fit split sintetis (300 keluarga; 5 fold grup, masing-masing 300 heldout, 150 dev terbuka tambahan tidak dipakai di sini). CI macro-F1 bootstrap per family 5000 seed1216; false expense CI Wilson dan denominator 1000 nonexpense. Jangan mencampur angka raw/thresh/guard/HTTP maupun kelompok data. Tidak ada keputusan release.

## M0 dan M1
Fit V4 asli 4089, dev466, training script/grid/runtime, U3 dan XGBoost archive pulih exact SHA. V4 historical dev predictions/grid/fit/dev file hasil retrain byte identik, model weight file berbeda pada FP last bits max 1.27343e-13 (coefficient), prediction probabilities max drift 1.17462e-13. Model produksi asli tetap. V4 historical dev macro-F1 .919329, 428/466, FE0/311 (tuning, bukan holdout). Original training metadata 6 model fits ×20 thresholds =120 pairs. Model/prompt dan chronology tidak diketahui. Old 72, V4b additional240/bobot/background, OCR40×5 lama belum ditemukan. Reconstructed historical 150: raw .919663, threshold .920699, guard .880020, original HTTP .841037; patch parser `dong` enam kasus → HTTP .880020, false-expense tetap0/100. [Audit](AUDIT_T1_T10.md), [provenance](MODEL_CARD_V4.md), [history](TRAINING_HISTORY.md). 

G1 corpus 1.650/330 =1500/300 train +150/30 dev (500/50 per class). 0 exact/normalized dup/family overlap; 94 same family near pairs from 1,360,425 comparisons; masked cross-family/cross-split0. Independent label review 98/100 before, corrected and same sample 100/100 accepted (not model accuracy). [Data card](DATA_CARD.md).

## M2 primary heldout development: actual HTTP
| System | Correct | Macro-F1 (95% cluster CI) | False expense /1000 | Mean cost |
|---|---:|---:|---:|---:|
| B1 | 1151/1500 | 0.7729 [0.7406, 0.8018] | 1/1000 | 0.2500 |
| B2 | 1169/1500 | 0.7827 [0.7511, 0.8120] | 2/1000 | 0.2420 |
| L1 | 1217/1500 | 0.8151 [0.7869, 0.8401] | 0/1000 | 0.2027 |
| L2 | 1197/1500 | 0.8021 [0.7741, 0.8281] | 0/1000 | 0.2207 |
| L3 | 1231/1500 | 0.8237 [0.7954, 0.8484] | 2/1000 | 0.2047 |

Source `research/v5/shap/folds/pooled_http.json` and 25 per-fold JSON hashes (ed923702). B1 isolated exact production commit 65cabdb; candidate runtime actual integrated parser, so differences also reflect extractor/guard fixes, **not solely a new classifier**. B1 rules/FX and candidate parser differences recorded by report. B0 rules only F1 .365705, 722/1000 false-expense (not HTTP); B1 raw .826789, threshold .810342, V4 gate .780943. Candidate L1 selected D06 risk-first, C2 (pooled inner grid cost 1963/6000 repeated OOF =.327167, avg macro-F1 .899655), because L1/L2 FE0 and L1 cost lower; L3 has slightly higher HTTP F1 but two FE. 0/1000 has Wilson upper 0.0038268, not zero risk.

| candidate vs B1 HTTP | Δ macro-F1 | Paired CI95 |
|---|---:|---|
| B2 | 0.0097 | [-0.0128, 0.0326] |
| L1 | 0.0422 | [0.0246, 0.0611] |
| L2 | 0.0292 | [0.0111, 0.0481] |
| L3 | 0.0507 | [0.0321, 0.0703] |

Per-class L1 HTTP recall clarify .962, expense .660, purchase .812; B1 .974, .652, .676. This comparison is outer synthetic development, not actual generic performance or locked release. L1 purchase recall +.136 paired CI [.08958,.18542], expense +.008 CI includes0, clarify -.012 CI includes0. L1 cost delta -.04733 CI [-.074,-.022]. Candidate models' SHAP label parity 1500/1500 each, original B1 panel match1473/1500 (addivity remains mathematical, no behavior claim).

## M2 pre-guard calibration
| Model | Raw F1 (CI95) | Threshold F1 (CI95) | False expense raw→threshold /1000 | NLL before→after | Brier | ECE |
|---|---|---|---:|---:|---:|---:|
| B2 | 0.8738 [0.8479, 0.8972] | 0.8486 [0.8219, 0.8743] | 58→7 | 0.4605→0.3245 | 0.2391→0.1757 | 0.1761→0.0136 |
| L1 | 0.9089 [0.8895, 0.9269] | 0.8789 [0.8556, 0.8995] | 27→3 | 0.2586→0.2622 | 0.1383→0.1391 | 0.0183→0.0127 |
| L2 | 0.8872 [0.8658, 0.9064] | 0.8633 [0.8391, 0.8851] | 29→5 | 0.3145→0.3026 | 0.1676→0.1642 | 0.0447→0.0162 |
| L3 | 0.9095 [0.8898, 0.9282] | 0.8869 [0.8645, 0.9078] | 26→9 | 0.3907→0.2585 | 0.1874→0.1353 | 0.1729→0.0138 |

Source `research/v5/results/calibration/aggregate_*.json`; bootstrap paired probabilities/metrics per family. L1 raw F1 .9089 becomes .8789 at threshold and .8151 at HTTP; rules and guard cost are visible, not hidden by reporting raw. L1 NLL delta +.003605 CI [-.002728,+.010618] and ECE delta -.005528 CI [-.018878,+.010396]: inconclusive; no claim that L1 temperature improves general calibration. L2 NLL delta -.011875 CI[-.025712,+.003157], ECE delta -.028445 CI[-.047999,-.000556]; B2 and L3 NLL improved with intervals excluding0. These calibration metrics conditional on synthetic corpus and fixed folds, not true confidence for real users. Reliability and risk/cov CSV retained per system.

### Contribution beyond rules
A1 paired raw L1-B2 +.03508 CI [.01122,.05862], L1-B1 raw +.08212 CI [.05783,.10690]; B0 rule classifier many false debits. A4 old150 500-fit experiment char/word .548856, all five .919363, handcrafted .912665, nonindependent historical fixture; exact reviewer .48/.93/.93 cannot be claimed without matching configs. Old750 row random .992008 vs recorded-scenario grouped .901358, 727/750 shared scenario in random vs0; heldout old template .548856. Grouped family evaluation mandatory. Final unbiased candidate is not the old150 result.

### Ablations and learning curves
All 75 variant nested fold fits plus five L1 reference complete remote, independently reproduced 17 rows/816 scalar+CI cells by A1 and 272 interval checks by A6. Raw argmax only; label-stratified paired cluster bootstrap 5000 seed20261230, unlike A3 unstratified family bootstrap. [Full table & paired CI](../../research/v5/results/ablation/SUMMARY.md) and [figure CSV](../../research/v5/figures/ablation_summary.csv).
- Dropping sequence Δ−.030095 CI[-.045071,-.015947]; word Δ−.008504, context Δ−.013308 with negative CI; dropping character or event CI crosses0 (event Δ+.009883, not a predeclared release candidate).
- Only sequence .892999, Δ−.015912 CI[-.032577,.000619]; other one-block lower. Raw L2−L1 −.021732 CI[-.033929,-.009894], L3−L1 +.000555 CI crosses0. Raw contributions are benchmark conditional, not causal.
- Learning curve raw (10/25/50/100% outer train families 24/60/120/240, 120/300/600/1200 rows each fold): .861853, .859064, .885474, .908911. Nonmonotonic early; LC100 exact L1 reuse, not another fit. [CSV](../../research/v5/figures/learning_curve.csv). No C1 transformer fit (optional; not necessary).

## M3 and M4
- Slots synthetic162: price139/143 (97.20%, wrong2/162), tenor74/74 (wrong0), item154/156; method132/136, DP64/65, fees73/74. Raw price wrong5/162 and item wrong8/162; interest not HTTP exposed, raw62/62. Combined API 305/305 available SHAP label parity across old150 +162; 7 intentional FX bypass with no SHAP. [Slot report](../../research/v5/slots/README.md).
- SHAP V4 perturbation: 50 top deletion vs control mean drop6.5201 vs1.3684, paired 5.1518 CI [4.3810,5.9225] synthetic; 50 each item/amount/negation/time delta .0848/0/10.5564/9.5911, draft changes0/0/50/45. No causal interpretation, correlated features. Actual L1/L2 perturbation and operational results below.
- Regret 28,800 sessions & 5346 paths; current does not save ≥1 question vs fixed, MAE <5 descriptive. Current matched5.3400 vs fixed5.3175, shifted5.3508 vs5.3300, uniform5.3842 vs5.3712; label “urutan pertanyaan berbasis perolehan informasi”. 6.1541–12.8694% category sensitivity. Root regenerated 4 hashes exact. [Regret report](../../research/v5/regret/README.md).
- OCR real RapidOCR inference on generated 40×7 new synthetic images: clean 40/40, each ±5° baseline0/40→deskew40/40, after all angles280/280, 0 wrong. Original historical 40×5 not recovered; no claim real-struk performance. Real local HTTP three synthetic examples and no-consent403, no raw original receipt uploaded. [OCR report](../../research/v5/ocr/README.md).
- Impulsivity model no training, [prospective protocol](IMPULSIVITY_STUDY_PROTOCOL.md) only. No measured effect on actual spending.

## M5
Final L1 C2 actual candidate complete; T .97661770035, purchase threshold .55, expense .85, 3,509,912 bytes; p95 predictor 7.239ms (250 warmed, CI [6.309,8.844]), actual local HTTP p95 21.73ms. SHAP operational 660/660 exact. **L1 FAILED open regression safety**: old150 FE0/100, recovered466 2/311 vs V4 0/311, U3 0/80, new dev150 2/100 vs V4 0/100. Old150 V4→L1 HTTP .8410→.7812, recovered .8817→.8313, U3 .9751→.9668, new dev .7464→.8243. No false-expense introduced by FX patch, four originate raw expense retained through guards. All artifacts kept; no frozen manifest or locked data. D06 predeclared next ranked fallback L2 C=.5 executed once on the same G1 data/protocol without guard/threshold retuning. **Both candidates rejected for release**; no further training. See exact comparison below.

### Final fallback actual open HTTP (same offline replay context; n886 per system)
| Set | V4 macro-F1 | L1 | L2 | V4 FE | L1 FE | L2 FE |
|---|---:|---:|---:|---:|---:|---:|
| old 150 | .841037 | .7812 | .776544 | 0/100 | 0/100 | 0/100 |
| recovered 466 dev | .881675 | .8313 | .821972 | 0/311 | 2/311 | 1/311 |
| U3 regression 120 | .975102 | .9668 | .966768 | 0/80 | 0/80 | 0/80 |
| new dev 150 | .746394 | .8243 | .805280 | 0/100 | 2/100 | 2/100 |

Source `research/v5/shap/final_l1/open_regression_summary.json`, `final_l2/open_regression_summary.json`, paired per-set CI and all row traces in gzip archive; A6 independent 886 exact memberships, 20 paired CI, Wilson FE. These open data are not locked. **No V5 eligible** since independent release rule no more false-expense on regression fails already. Mechanisms incoming transfer and self-account balance movement, see [ERROR_ANALYSIS](ERROR_ANALYSIS.md). No third candidate or threshold/guard adjustment.

| Actual final candidate | model+SHAP bytes | p95 predictor (95% bootstrap, ms) | p95 local HTTP | SHAP exact operational | status |
|---|---:|---:|---:|---:|---|
| L1 C2 | 3509912 | 7.239076 [6.309,8.844] | 21.730269 ms | 660/660 | safety FAIL |
| L2 C.5 | 252555 | 24.875754 [20.762566,38.538471] | 88.531485 ms | 660/660 | safety FAIL |
Benchmarks 250 warm predictor observations each, same shared AMD EPYC host but different moment load; smaller not proven faster, max L2 predictor302.35ms retained. Size/p95 below thresholds does not override safety. Operational perturbation L2 top deletion advantage45/50, mean delta2.935924 CI[2.481204,3.390643]; item/amount no final changes, negation/time50/50 each. All 886/886 regression SHAP match final HTTP for each candidate. 

**Final decision (pre-locked): V4 remains production.** L2 is frozen as a rejected **research-only** artifact for requested independent Claude evaluation. It is not a release candidate. Locked macro-F1/CI, class recall and false-expense remain UNTESTED until owner/Claude returns aggregate evidence. Even if locked score high, failed regression criterion prohibits release. No merge main or deploy. Gate2 evidence strict clean replay verified 43 checks at 2836820 by A6; post-freeze exact SHA a8e31058 synthetic smoke6 exit0, 64 artifact hashes verified; Python157 run (156 pass,1 existing skip), Node22/22. No locked access. Do not loosen or retune.
