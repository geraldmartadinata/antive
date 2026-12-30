# MODEL_CARD_V5 — L2 C=0.5 frozen research-only (release rejected)

**Status: REJECTED FOR RELEASE.** Final actual HTTP regression fails V4 false-expense no-increase criterion. D06 sole fallback exhausted; retain V4, no more tuning or fitting. Research-only freeze recorded in research/v5/configs/frozen_candidate.json. Independent Claude assessment has now returned (30 December 2026) and fails four further quality gates. Release gate FALSE; not deployed. L1 rejected in MODEL_CARD_V5_DRAFT.md. D06 fallback authorization 33f70392b4e6d927b8332378149922916bda0f03, exact selection JSON SHA256 119deff9b2c4e1a4c321716a6d67933f308ba93ad052a1df363902ce758c251c. A3 wrapper audit in FALLBACK_WRAPPER_AUDIT_A1.md. No calibration or guard tuning against L1 failed examples, no locked inputs accessed by the development team.

## Actual open HTTP regression: FAIL, no further fallback
A5 local exact L2 model test (source commit 46939e73000df05c683a8a5f2a1ff1263526d5b2, temporary manifest SHA 40691dcdf74c4f5655f983ebec57fbccec0e8b2779aa6c4ac6f3fc8a43e823d7), same baseline V4 65cabdb and matched FX/time replay as L1. Open regression report SHA256 6e470afac64cbfbca65a867c283a093c2050462321aa340866e5191e61b9dd45. No locked access.

| Set | V4 F1 | L2 F1 | V4 false expense | L2 false expense |
|---|---:|---:|---:|---:|
| old150 | .841037 | .776544 | 0/100 | 0/100 |
| recovered466 | .881675 | .821972 | 0/311 | 1/311 |
| U3 120 | .975102 | .966768 | 0/80 | 0/80 |
| new dev150 | .746394 | .805280 | 0/100 | 2/100 |

New FE IDs dev-012-clarify, C071-1, C071-4. Regression SHAP parity exact 886/886. Actual open HTTP safety failure remains decisive even with positive calibration and SHAP size/faithfulness. A5 operational benchmark (exit0; local ASGI, not Vercel): 660/660 HTTP raw-rank/SHAP-label/additivity exact (max 1.776e-15), 252,555 B, 2,060 features, warm predictor p95 24.875754ms (95% bootstrap 20.762566–38.538471, n250); ASGI HTTP p95 88.531485ms (95% interval 69.938419–110.714669, n250). Large outliers predictor max 302.3485ms and HTTP max 474.783165ms retained. AMD EPYC 7763, 9 visible CPUs, shared host load before1.23/after1.36, one sequential A5 process, no repeated timing. Size and predictor p95 criteria pass, not evidence smaller model necessarily faster. Deletion 50 pairs mean top vs uniform margin drop difference 2.935924 CI [2.481204,3.390643], 45/50 positive; 50 pairs each item/amount no margin or final label change, negation/time 50/50 changed final label. Synthetic authored fixtures only, not causal. Source research/v5/shap/final_l2/candidate_audit.json SHA a8d5e43c88393738f4ca229b1153deaa227509455f6af7ed73e1ae8c00671338. Do not substitute outer-development FE0 evidence for actual final candidate behavior.
 
## Use and design
Intent triage purchase / expense / clarify, never a measure of regret or impulsivity; user confirmation before any action. Multinomial L2-regularized logistic regression C=.5, LBFGS max_iter1000 tol1e-5; same V4 sequence (ordered cues), context, event feature extractor + fold-local sublinear L2 TF-IDF (min df2). Portable five-block order character,word,sequence,context,event with first two vocabularies empty; remaining scales 1.3,1.05,1.15 absorbed into coefficients. Runtime labels clarify,expense,purchase, exact ties clarify>purchase>expense. Margin intercept + weighted normalized feature terms, then softmax and class thresholds; downstream guard confirms routing. Independent explanatory background mean from 1,500 train rows, bound exact to model hash; SHAP additive to contrast margin, not causal. Less lexical memorization is design intent, not an established generalization benefit.

## Data and selection
Frozen synthetic data 1,500 train (300 homogeneous semantic families of five, 500 per label), 150 dev (30 families, 50 per label); no real user data, old V4 fit excluded. Corpus SHA dd23e638b6809d978b5cfb85a00129f8fd1bc29ce54024a8da05f806c894e878; EVAL_PROTOCOL SHA 49bc19df663d31f14738c924ff1f8a68e33d4f8742e1a3c245e8d828409c9aa5, G1 710dc60a674f278e93ad538f01f9c7760bdea774. Five outer/three inner grouped nested CV, seed1216, every C .1,.5,1,2,5,10; inner raw mean cost min, macro F1 max, lower C; class-order cost [[0,10,2],[1,0,3],[1,10,0]]. Inner-selected calibrations only inner OOF, outer untouched. D06 risk-first actual outer HTTP L2 macro F1 .8021408855, FE0/1000, mean cost .2206666667, C=.5 pooled repeated inner cost .355 (n6000 not independent rows). Raw diagnosis L2 F1 .8871793 (95% family bootstrap [.8671855,.9062965]), FE29/1000, F1 delta vs L1 −.02173176 [-.03392884,-.00989362]. L2 chosen only after predeclared one-fallback rule, L1 regression failed. No promise of superiority from 0 FE in outer development.

## Final raw refit (verified)
5 crossfit folds on train only, all 1,500 IDs exactly once; independent A1 checked all fold member SHA marks, train/eval family disjointness, correct original family/gold labels, exact concatenation and assembled raw member SHA. Final plan SHA 3b84cf88b1d7582d62f4913f6ac5198abbcd08b42247a172863478095c5de1e5; OOF SHA 428bb37ccd1bbd2fb01abc520cefc25210d4ca99b3abb64ae66ee9c752f34395. Full train refit (dev150 used only for descriptive export/validation, not fit). Files under research/v5/results/final_raw/L2:
- model_raw.json 208,150 bytes SHA 88baa490bd96c9c4518ef17030b67f8de555642805e8279f54bd4e74dbcbfc72.
- background_raw.json 44,877 bytes SHA bea97f5ae1987d640d729278a1fc2fed7a99e8467d79937c18773655378e41fc.
- complete.json SHA 7b9514627477b4973c1bb3772802dc5408d8eed22c218e9006885ff11ed6ba78.
- block dimensions 0 / 0 / 1,421 / 155 / 484 = 2,060 features. Raw portable checked logit max parity error 2.6645352591003757e-15.

## Final calibrated fallback (verified locally)
T=.8096070778971628, purchase .60 and expense .85 thresholds. NLL .3016287073 to .2933361335 on full train OOF calibration (training-only); selected cost mean .18666667, F1 .8677931, coverage .5766667, 5/1000 FE at calibrated preguard threshold. Do not report this as external performance. Descriptive dev150 preguard raw F1 .880000, threshold F1 .8485074, both FE2/100; actual final HTTP in regression table above (still unsafe). Model/reference output paths research/v5/results/final_fallback_L2/candidate:
- model_v5.json 207,678 bytes SHA 3fb6da255762cf27a2aec010089b66fd429c5f06924263ee01fba7eb3a978c98.
- background_v5.json 44,877 bytes SHA 5bcc588239836c21e2e5177b1b2ce876f9d340e99e631b2490b1ae81b7735027. Total model/reference 252,555 bytes (<10 MB size criterion).
- calibration_export.json SHA 18591086b2e125de67340f7102bb1644f68df57e5dfb3e4a6eae061df9d7ce77.
- parent final_export_report.json SHA bfc91238f85402ec3858fc4904f614a62cd92c3f36bf464324a9715961b76dd2; full_train_calibration.json SHA 48b783fd8ed7fbc4f3c23ac0382b920a59e0b3977e6ce7dac8627d2f9c931433.
A1 independently rehashed all five calibrated outputs, checked all 2,060 feature IDFs and ordered vocab unchanged, 6,180 coefficients + 3 intercept exactly raw/T (max discrepancy 0), background means unchanged, n1500, exact model hash binding. No locked or actual hosted test.

## Reproduce from approved exact branch history
Python 3.12.16, NumPy2.3.5, SciPy1.17.0, sklearn1.8.0. Use source identities in raw complete marker; single worker and BLAS threads. No fit before G1 and D06 authorization. Preserve L1 artifacts. Each fold checkpoint+push, then assemble (replace --fold N with --assemble), then calibrate:
```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -B -m research.v5.src.final_fit \
  --input research/v5/data/intent_corpus.csv \
  --gate1-commit 710dc60a674f278e93ad538f01f9c7760bdea774 \
  --corpus-sha256 dd23e638b6809d978b5cfb85a00129f8fd1bc29ce54024a8da05f806c894e878 \
  --protocol-sha256 49bc19df663d31f14738c924ff1f8a68e33d4f8742e1a3c245e8d828409c9aa5 \
  --selection-commit 33f70392b4e6d927b8332378149922916bda0f03 \
  --selection-file research/v5/configs/final_selection_fallback_L2.json \
  --system L2 --C .5 --output research/v5/results/final_raw/L2 --fold 1
# Repeat remaining folds 2..5 with each checkpoint saved, then --assemble.
python -B -m research.v5.src.calibration_final \
  --raw research/v5/results/final_raw/L2 \
  --selection-commit 33f70392b4e6d927b8332378149922916bda0f03 \
  --selection-file research/v5/configs/final_selection_fallback_L2.json \
  --output research/v5/results/final_fallback_L2 \
  --candidate-dir research/v5/results/final_fallback_L2/candidate
```
Preserve checkpoint hashes; use exact commit/artifacts to avoid retraining. Verified wrapper commit c7a314afe03e102abbf91d9da313de7c2b63bc30.

## Batas dan keputusan akhir
Synthetic families and author correlation, no real-population representativeness, external fairness or true confidence established. Grouping prevents direct family leakage only. Outer development selected architecture, inner grids repeated; final train OOF calibrated thresholds materially higher expense cutoff, still false positives. Open descriptive data cannot establish locked or production readiness. Identical historical and new-dev actual HTTP no-increase FE regression failed, so release is rejected, V4 remains; no further fallback/guard patch/tuning. Operational benchmark passed; the completed owner-locked assessment also fails four quality criteria. Neither can reverse the failed regression gate. Neither fit nor export nor completion of the locked evaluation is authorization for production.

## Evaluasi terkunci independen (M5.2 selesai; gagal rilis)

Claude melaporkan evaluasi HTTP pada freeze `a8e31058d46e6037a48500130e80051fa8a37393` dengan pembanding V4 `65cabdb553c9c162741453dcf3ae2f29c1e6fa25`, 120 kalimat uji yang ditulis manusia (40 per kelas). SHA input `e98de26214a1817079e6f065422c08365cf5f0fd8843505600493b136381e461`, manifest `3a6e79dc509e69aa064e80521e93a944cc32b80d1e63fba0745c4f0e810360e7`, evaluator `94ac43b12a8633cfa3ed0bbda52cff6a7b480c0d0cf37ddcbdfc2ce4480b36e5`; identitas artefak dicocokkan terhadap freeze. Pada M5.2, hanya agregat tersedia; hasil per baris tidak tersedia untuk mereplikasi bootstrap atau verifikasi langsung penulisan/praregistrasi.

| Metrik HTTP | V4 | L2 | Δ L2−V4 (CI95) |
|---|---:|---:|---|
| Akurasi | 82/120 (68,3%) | 77/120 (64,2%) | −4,2 pp [−10,0;+1,7] |
| Macro-F1 | .6818333 [.595858,.758247] | .6255419 [.540314,.704690] | −.056291 [−.123667,+.007103] |
| Recall rencana | 67,5% | 67,5% | 0 pp [−10;+10] |
| Recall pengeluaran | 45,0% | 30,0% | −15 pp [−27,5625;−2,5] |
| Recall klarifikasi | 92,5% | 95,0% | +2,5 pp [0;+7,5] |
| FE / nonexpense (Wilson CI95) | 3/80 [1,28%;10,45%] | 2/80 [0,69%;8,66%] | target 0 tidak tercapai |
| Predictor p95 lokal | 2,684959 ms (n116) | 4,303688 ms (n120) | <50 ms L2 |
| SHAP aditif / label cocok | 116/116;115/116 | 120/120;120/120 | L2 lulus |

Gagal FE=0, F1 lebih tinggi, batas bawah Δ F1 >−.03, serta recall tidak turun >5 poin. Tiga syarat operasional lulus. Recall pengeluaran L2 raw .75 (FE14/80) → ambang .375 (FE5/80) → HTTP .30 (FE2/80). Ambang menukar sensitivitas dengan pengurangan kesalahan; menurunkan ambang saja bukan solusi. Pada validasi silang sintetis L2 +.0292 vs V4; pada 120 kalimat uji yang ditulis manusia −.0563, tidak cukup bukti generalisasi ataupun non-inferiority. Sensitivitas label asli F1 V4 .675 vs L2 .619, Δ −.056 [−.124,+.006]; tanpa tujuh ambigu .715 vs .647, Δ −.068 [−.137,−.003], dilaporkan oleh Claude sesuai rencana sebelum uji. 

[Agregat terkunci](../../research/v5/results/locked/hasil-uji-terkunci-agregat.json) dan [hasil](RESULTS.md#rq9--apakah-keuntungan-sintetis-berpindah-ke-120-kalimat-uji-yang-ditulis-manusia) memuat sumber dan batas. L1/L3 tidak diuji. **Holdout ini sudah terpakai**, dilarang untuk evaluasi ulang atau pemilihan V5. Pemakaian berikutnya hanya sebagai data pengembangan V4c sesuai protokol baru; hasil V5 tetap beku. L2 tetap frozen research-only, bukan kandidat deployment. Tidak ada model/ambang/aturan yang diubah setelah freeze, tidak ada fit atau rerun locked, V4 dipertahankan. V4 juga masih salah; klaim unggul bagi populasi tidak didukung.

## One actual educational inference
See [educational example](../../research/v5/shap/final_l2/educational_example.md) and exact JSON (SHA bab0a403e…). Input “Mau beli sepatu flash sale Rp275 ribu, bayar tunai” fictional. Feature counts 0/0/7/10/55 total72; raw calibrated logit clarify -1.675948, expense -.956140, purchase2.632088; softmax .0129285/.0265557/.9605158; purchase threshold .60, guard all pass. SHAP expected margin .316399 + situation1.733732 + sequence1.538096 + lexical0 → 3.588228 exact, error0. Draft Rp275000 cash, confirm required, transaction_written=false. Score on one input is not accuracy or proof of safety. [L1 rejected candidate card](../../research/v5/wip/MODEL_CARD_V5_DRAFT.md).
