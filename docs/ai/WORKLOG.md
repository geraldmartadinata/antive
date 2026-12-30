# Handoff AI Antive — checkpoint awal

Tanggal: 2026-12-30. Branch integrasi: `ml-v5`. Jangan merge/push main, force push, atau deploy tanpa persetujuan. V4 production tetap dipakai.

## Terverifikasi
- Main awal `65cabdb553c9c162741453dcf3ae2f29c1e6fa25`; dua commit audit/FX yang sudah publik dari `codex/ml-v5-fx-demo` (`e8bfc3e89641d868c29c0ea4a05df37a4e334c15`, `7bd429e6edc85377b0d98f8ce960b955e1561fba`) dibawa ke branch integrasi. Perbandingan dengan merge base menunjukkan 7 file FX/evaluasi/handoff/tes berbeda; tidak bertumpang tindih dengan 3 commit main.
- Production pada 30 Des 2026: 3 contoh sintetis, masing-masing POST /api/parse dan /api/ai/intent-shap HTTP 200. V4 purchase 0.9632127522, expense 0.9590414281, clarify 0.9909893842; galat aditif SHAP maksimum 8.88e-16; draf tidak menulis transaksi. Ini smoke test, bukan evaluasi akurasi.
- Belum ada training atau model V5. Tidak ada korpus baru yang diciptakan. Korpus V4 dan arsip lama sedang dicari di M0; lihat `docs/ai-handoff.md` untuk artefak, hash dan batas reproduksi historis.
- Checkpoint ini tidak mengunggah laporan pengguna, struk asli, kredensial, data pribadi, atau set uji terkunci. File publik lama tidak berarti boleh disalin ke artefak baru. Penggantian dua contoh OCR dengan fiktif dilakukan oleh pemilik tugas.

## Lanjut
1. Buat `docs/ai/QUEUE.md`, `INDEX.md` dan protokol/dokumen M0–M1. Jalankan 6 slot, masing-masing branch `ml-v5-a1`–`ml-v5-a6`, merge hasil yang lolos ke `ml-v5` saja.
2. Baseline: `python -m unittest discover -s tests -v`, `node --test tests/test_impulse_reflection.cjs tests/test_receipt_ocr.cjs`. Evaluator historis: `python -m research.evaluate_parse_v4 --handoff <arsip-lokal> --output <hasil> --check`; arsip belum tersedia dalam repo.
3. Sebelum training, selesaikan Gerbang 1 (M0, M1, label guide, korpus grup tanpa duplikat, protokol dan hash, evaluator dari clone bersih). Set uji terkunci tetap di pemilik/Claude.
4. Push setiap tugas dan checkpoint maksimal 15 menit. Semua angka harus punya bukti; jangan mengaku hasil eksperimen yang belum dijalankan.

Antrean `docs/ai/QUEUE.md` dibuat, gelombang pertama siap. Agent memakai brief dokumen tugas, tidak memakai set terkunci dan tidak melakukan training sebelum G1.

## 17.30 WIB — baseline dan temuan awal
- Clean clone branch `ml-v5` HEAD 0dce08a619627cc749bdd462251b762d2e6179aa = ls-remote origin refs/heads/ml-v5. Python 3.12.16, Node 24.24.0. `python -m unittest discover -s tests -v`: 97 tests, 96 pass, 1 skip (exit 0); Node 22/22 (exit 0).
- A1 menemukan `fit.csv` asli dalam arsip privat `Antive_AI_Handoff.zip`, hash cocok persis `4bb6b006edffe3438d9aa69301d69fdc8af752b368c9987caaab48d0e580823b`; dev dan train.py juga ditemukan. Verifikasi privasi/provenance masih berlangsung sebelum publikasi; jangan publikasikan arsip.
- A6 mereproduksi skor V4 dari 150 kalimat historis via ASGI, mentah 138/150, threshold 138/150, guard 132/150, HTTP 126/150, false expense HTTP 0/100. Detail alat dan JSON akan masuk branch A6. A2 dan A3 sudah memiliki checkpoint branch masing-masing. Semua 6 agent masih bekerja; tidak ada fitting.
- Lanjutkan M0/M1 dan review independen sebelum G1. Watchdog pemulihan tiap 30 menit (cadence aktif push ≤15 menit).
- Protokol studi impulsivitas M4.3 dibuat (dokumen saja, belum ada studi/fit); menunggu review independen. Keputusan awal D01–D05 dicatat.

- CLAIMS.csv WIP 73 klaim angka; sumber dan status dibedakan; tidak menyalin dokumen pribadi. Lengkapi/exact replay setelah A1/A6 review. INDEX tersedia.

- M0.2 review PASS: merge A6 commit a3165e4c59715fa759e268733e6a6ab131d63ebd; sumber `research/v5/audit/replay_v4.json`, `replay_regret.json`. Root menjalankan ulang pada worktree exact A6: semua stage scores dan 150 row traces identik; Regret JSON identik kecuali field base_commit (baseline vs checkout audit). T2/T5/T7/T8/T9/T10 terbukti dengan batas yang dicatat; T3/T4 fit ditunda sampai G1. M4.3 A6 review PASS; n=293.154→294, attrition 368/group, 736, presisi .0499763; sebelum studi minta preregistrasi ambang false alarm/calibration dan missing bounds, belum ada studi.
- V4 artifact root SHA e8271d20c0f372944a4e50b33a3eea2444093e221257714a356b322007858032; 5 vocab 19229/7969/1670/177/529 = 29574. Threshold 0.55 expense, 0.70 purchase. A6 mulai OCR synthetic.

- M3.2 dan M4.1 merge A5 9a7a540d74c2ec6ec2a38bf35d70fb85982d151a; root clean worktree `python -m unittest discover -s tests -p 'test_v5_shap.py' -v` PASS 5/5; 144/144 panel tersedia cocok label, 6 FX bypass, 0 fabricated SHAP; rerun integrasi setelah A4. A5 suite 102 Python (101 pass, 1 skip) + Node22/22.
- Root `node research/v5/regret/simulate.cjs /tmp/antive-regret-independent` dan gzip -n: 4/4 SHA256 byte-identik (results, summary, sensitivity, sessions.gz) pada 28,800 sesi, 5,346 jalur. Gate efisiensi negatif: current 5.34 vs fixed 5.3175 matched, shifted 5.3508 vs 5.33, uniform 5.3842 vs 5.3712, MAE 3.13/3.13/3.68; gunakan sebutan urutan pertanyaan berbasis perolehan informasi. Perubahan kategori 6.1541–12.8694% pada sensitivitas. Ini simulasi, bukan validasi perilaku.

- Audit T1–T10 WIP tersimpan docs/ai/AUDIT_T1_T10.md, termasuk bukti dan batas; akhir G1 menunggu A1/A2/A3 serta review independen.

- Integrasi archive checkpoint A1 e8451f417fa3e30d51556a8b495a1f781e9e5e7a: 11 exact historical safe synthetic training/development files under research/v5/wip/archive/v4/training, RECOVERY, MODEL_CARD_V4, TRAINING_HISTORY. A3 independently checked 11 SHA/size and 4089 fit/466 dev, normalized unique and no literal group overlap. Grid 6 model fits ×20 threshold pairs; selected objective .953768, 428/466 dev F1 .919329. Training history/provenance gaps explicit; no training performed. Final A1 U3/XGB/runtime archive companion pending, no claim missing late artifacts recovered. User's original report/ZIPs not published.

- M1.2 reviewed and merged de91ea96aca371dafc9dfcc21f7b7828e1276a4b: A6 clean exact clone 11/11 PASS, real ASGI smoke, V5 fails before reading input absent manifest, input SHA from exact bytes captured before parse, isolated detached commit excludes untracked source. Protocol fixed before fit (5 outer,3 inner, C grid six, cost matrix, temperature scaling, paired clustered CI, gate release immutable). No Claude data accessed.

- M0.1 complete after merge A1 e9602645cb4e4a449e5a314921ce57afb33191f8, original runtime, CLI, historical U3/dev and 97 XGB scenario artifacts. Root verified exact clean checkout `77923b7` (subsequent e960 only original CLI file+handoff), sha256 fit/dev/train/U3/predictions/XGB; `python -B -m research.evaluate_parse_v4 --handoff research/v5/wip/archive/replay --output /tmp/v4-replay.json --check` exit0, matches_v4_baseline true. U3 HTTP 117/120 F1 .97510158, 0/80 false-expense; dev HTTP 410/466 F1 .88167522, 0/311; no fit. Root full output `research/v5/audit/replay_recovered_http.json` 499792 bytes SHA256 eddebc0532062f738d993b32ae98dc6827b392cfa208332b8245520515afe5b1. Missing 72 old holdout, V4b additional240/weights/background, historical 40x5 OCR benchmark explicitly recorded.

- M3.1 merge A4 19f7ef65a747f46a283896e0b4b72ae8962056f2. Independent root worktree tests 8/8 PASS, regenerated dev_slots.csv SHA473132da, rerun evaluator JSON equal all keys to final.json. HTTP price 139/143 (97.2%, wrong2/162), tenor74/74 (wrong0), item154/156 wrong1/162, method132/136, DP64/65, fees73/74; raw price wrong5/162 and raw item wrong8/162, interest raw62/62 not exposed HTTP. Five original bug categories tested under old regression; FX ambiguity/stale stays fail-closed. CRF not justified. A4 whole suite 105 Python (104 pass,1 skip), JS22/22; combined A4+A5 independent verification next.

- A5 V4-only perturbation f484f2f01b86cf7aa6890a94ef630d3a79cc8afe, A4 independent QA confirmed script preregistered d13a1c64, JSON exact, CSV normalized line endings equal, all mean/CI/Wilson recalculated. Top cue removal vs uniform control 6.5201 vs1.3684 logit margin drop, paired delta 5.1518 [4.3810,5.9225], 50/50 wins; 50 pairs each item/amount/negation/time: abs margin delta .0848/0/10.5564/9.5911; draft flips 0/0/50/45. Descriptive synthetic common-template intervals; raw feature correlation and perturbation semantics limit causation. No V5 fit; A5 runtime structural work separate.

- M1.1 candidate merged caac0dec1e78353262b3e3725b725c0357ff0173 after root independent `python -m research.v5.src.data_build --check` PASS on clean worktree; corpus SHA dd23e638b6809d978b5cfb85a00129f8fd1bc29ce54024a8da05f806c894e878 and manifest SHA a4dc2b1491ed07e8391aacf61ce625db0a19c66bb3c581124502b2c2bd88c5d9. Train1500/300 families, dev150/30, 500/50 per class, exact & normalized dup zero, 94 masked Jaccard≥.8 same family only, cross-family and split zero across 1,360,425 pairs. A6 initial independent 98/100, 2 ambiguous family texts fixed, dev split SHA/group per-label slice balanced; A6 final review pending. NO G1 pass or fit until independent signoff; provenance new synthetic separate from recovered original V4.

- Final prefit evaluator A3 8a520d1e9fbbabe7324af6c94412706dbb170a7a integrated: A6 independent exact checkout 12/12 PASS, verified distinct model/background hashed tracked paths. Additional archived training audit and calibration design. Pre-fit tie decision locked: clarify > purchase > expense only exact ties, no epsilon, V4 old argmax unchanged. A4+A5 combined at b9fcda5 120 Python pass+1 prior skip, Node22/22; 305/305 available panels across open150 +162 synthetic, 7 bypass; max additive error 1.776e-15. Same-date old150 HTTP .8410→.8800 with false-expense0/100, six dong recoveries correct. Slot JSON SHA byte-equal independent. No fit.

## GERBANG 1 PASS (30 Desember, 17.47 WIB)
- M0: recovered original V4 fit/development/train+runtime, U3, XGB and grid provenance; all T1–T10 responded in AUDIT_T1_T10. Missing historical 72/V4b/40×5 OCR explicitly noted, no fabricated results. Root replay old 150 and recovered dev/U3 passed.
- M1: new corpus 1650/330 families (1500/300 train; 150/30 dev), each class 500/50. Corpus SHA256 dd23e638b6809d978b5cfb85a00129f8fd1bc29ce54024a8da05f806c894e878. Independent A6 100 blind rows initial 98 match; two disagreements fixed, four affected text variants re-reviewed, same sample 100/100 accepted (not model accuracy). Independent all-pair audit 94 same-family near pairs, no cross-family or split/dup, dev all eight required slices. Root clean clone data_build --check PASS. A6 12/12 evaluator from exact branch, root same integrated 12/12; no locked input accessed. Evidence selected from 273090289db2491410f16b665f0b1ead333c15ca (OCR WIP excluded).
- **Training authorized from this G1 commit onward**, never locked set. C ranking uses inner OOF raw argmax mean cost then macro-F1/C, calibrate/threshold selected inner OOF and apply ONLY outer heldout. Compare systems same grouped folds. Save fold outputs and hashes each fold; no model swap/deploy.
- Queue M2.1 READY; A1 train core, A2 ablation, A3 calibration, A5 runtime, A4 QA, A6 OCR. Gate2 awaits candidate and independent clean reproduction. Do not modify EVAL_PROTOCOL after G1; model config frozen relative to this gate SHA.

- A1 prefit core tests 4/4, no fit. G1 already locked. Source ab0fa762467d4db937f3bfeffefbdbbe2aaa19eb. G1 locked commit 710dc60a674f278e93ad538f01f9c7760bdea774, EVAL_PROTOCOL SHA49bc19df663d31f14738c924ff1f8a68e33d4f8742e1a3c245e8d828409c9aa5.

- A3 prefit pure math tests12/12; no corpus fit. Preserve exact locked EVAL_PROTOCOL; tie already recorded. Source 980efdb3733d4366867d037645edb2c2c9ba87cc. G1 locked commit 710dc60a674f278e93ad538f01f9c7760bdea774, EVAL_PROTOCOL SHA49bc19df663d31f14738c924ff1f8a68e33d4f8742e1a3c245e8d828409c9aa5.

- A5 structural 10/10 + V4 SHAP5/5; A4 adversarial independent tests 4/4. No trained model/manifest. V4 remains default. Source 25e75e10b31f820df1ec8f1df55eb532ce1afe71. G1 locked commit 710dc60a674f278e93ad538f01f9c7760bdea774, EVAL_PROTOCOL SHA49bc19df663d31f14738c924ff1f8a68e33d4f8742e1a3c245e8d828409c9aa5.

## M2 now active
A1 B0/B1/B2/L1, A2 L2/L3 + 10 ablations and learning curves, A3 fold-local calibration, A4 historical V4/T3/T4 replication, A5 release harness, A6 OCR and independent checks. G1 explicit authorization conveyed, candidate training only after exact corpus/protocol checks. Start from integrated 111f62d5567497e1aad776a5088d022d7c7ec265, checkpoint each fold. No final candidate, locked data, or production changes yet.

- M4.2 merge A6 574498351171fd7097caecd3209f212ec7755b60: new synthetic 40×7 dataset, actual RapidOCR PP-OCRv6 via ONNX 1.32, 280 image pairs. Root independently recomputed raw 280 unique records SHA e08488d54f9222923e8b4a84eed01b9eb6dd676307ecad134057275661ec5013: baseline -10 missing10/wrong30; ±5 each empty40, +10 empty40; 0,±2 each40/40; deskew all seven angles 40/40 correct, 0 wrong. Root actual local HTTP smoke: two generated JPEGs exact names/totals Rp126500, Rp204500, rotated synthetic Rp47000; HTTP200 no-store, no consent 403; 3/3 new OCR unit tests. A6 full suite 100 Python (99 pass,1 skip), JS22/22. Does not recreate historical 40×5 OCR results, only new fixture. Original sample paths replaced by generated fictional assets in branch, history unchanged; no real user image copied.

- First M2 outer fold fit reported by A1: n300, B0 rules F1 .3409, B1 V4 gate .7496, B2 raw C=.5 .8134 (14/200 false expense), L1 raw C2 .8806 (4/200 false expense); calibration and real HTTP outer fold pending. Do not compare raw scores to full HTTP. A1/A2 packing compressed exact fold archives; A3 calibration active, A5 actual HTTP per-fold harness. A4 archive rerun reported identical 466 dev metrics and archived grid/predictions, raw model drift only last floating-point bits (await evidence merge). No candidate chosen.

- Draft LIMITATIONS and research/v5/README.md checkpointed; final one-command reproduction and candidate results remain pending M2.

- A4 post-G1 archival retrain and T3/T4 diagnostic b2f00763c001b6940fe6fd09340e94f93faca5e0 merged. Original train.py reproduces fit/dev/grid/predictions bytes, dev428/466 F1 .919329 false-expense0/311, parity466/466; model FP coefficient diff max 1.27343e-13 and probability max 1.17462e-13, rebuilt SHA differs; exact original frozen artifact retained. Root independently recalculated confusion macro-F1 all five diagnostic tables: T3 fixed C2 char+word .548856, all five .919363, handcrafted .912665 (n150 opened), no claim exact reviewer settings. T4 750 row-random .992008 727/750 shared scenarios vs recorded-scenario grouped .901358 zero overlap. Strong leakage warning; exposed old templates not independent. Research/v5/audit/historical_fit/ contains scripts and every row evidence.

- A6 clean remote ZIP+manifest verification and raw byte parity: L2 folder6 and plans4 members. Independent fold1 F1 .866823 raw 260/300, 7/200 false expense; calibration separate. Source f65166f828f1943bec06982f5bdf4aab88c04f0d; other folds still running. Restore helper research/v5/src/ablation_checkpoint.py verifies manifest, no overwrite differing files.

- A6 clean remote ZIP restore all four systems exact; independent raw metric recount: B0 rules .340933, B1 V4 gate .749592, B2 raw .813381, L1 raw .880568, n300 each. Raw/guard metrics distinct; no locked data. Source 76c71c7111fad95fd1b4114ca8bdafc2365bf9f8; other folds still running. Restore helper research/v5/src/ablation_checkpoint.py verifies manifest, no overwrite differing files.

- D06 candidate selection recorded before pooled results; use HTTP full-fold risks/cost and macro-F1, final C from inner grid aggregation; release gate immutable. No selection yet.

- Work redistribution after first systems: A2 L2/L3 and LC10/25/50 (LC100 reuse L1), A1 once primary folds complete only_* five blocks ×5, A4 after slice tooling drop_* five blocks ×5. A2 owns pooled ablation/curve summary and CI. A3 calibrated fold exports, A5 full HTTP, A6 independent evidence. No grid reduction, archive path disjoint; checkpoints pushed each fold.

- A6 clean restore B0/B1/B2/L1 fold2 exact hashes, metrics checked; 300 each. Raw/threshold distinct. Source 433d58a9f53835961a975f34f183cc3c1632c619.

- Independent A6 restored L2 folds2–5 all SHA exact; all five raw L2 evidence now in integration. Source 860c807f5138b0080b0fa767a045952e7598d7d4.

- A6 independent raw member & scaled artifact restoration; 200 threshold-grid cells, 300 posterior rows, 21 paired intervals per fold. B2/L1 folds1–2, L2 folds1–4. Some outer NLL worsens and pre-guard false expense nonzero; retain negatives. Source be687280b3bbde61065b67892a8a4eac506fdd41.

- A6 independent exact remote restores folds3–5, primary_summary CI and paired deltas recounted; 1500 unique heldout rows each. B0 rules .365705, B1 raw .826789, gate .780943; B2 raw .873833, L1 raw .908911. Raw model vs HTTP not interchangeable. Source 5b6495fb8817ce784e1bb12b7a5d85813ed07910.

- A5 actual development HTTP traces 484398f1a863abf6e4198a833750ca4b2a920a8d merged, A6 independent per-stage confusion/13 grouped bootstrap, IDs, transition counts and SHAP; L2 full n1500 HTTP .8021409 CI [.773839,.828136], FE0/1000, 1500/1500 SHAP parity. Threshold→V4 guard harms73 fixes5. Partial B1/B2/L1 only. Root candidate audit harness 12/12, absent manifest fails closed exit2 no output. Waiting complete all systems verification before selection.

- D06 independent complete 25 HTTP OOF selection: L1 five-block LR C=2 chosen (FE0, cost .20266667, F1 .81512749); L2 FE0 cost .22066667; L3 & B2 FE2. A6 verified same 1500 IDs/300 and calibration parity, final C pooled inner. A3 authorized final raw crossfit + T/threshold+refit in own branch (not freeze/no locked); A1 final checkpoint implementation while only_* ablations. Final M2 ablation/curve and M3 candidate acceptance pending.

- D06 selection artifact research/v5/configs/final_selection.json pinned to 85a6ff9 rationale; A3 final_fit requires this commit with exact bytes as ancestor. Do not alter file for tuning; final candidate freeze separate.

- Final fit module selectively integrated from c59b9ea0bfcc7fbcdb1e52907c49dfb68ce38fc0 (only source/test, single-block archives pending independent verification). Source structure1/1 pass; exact D06 selection ancestor 9de9da3, no final training yet. A3 final five full-train grouped crossfit checkpoints and assemble on fresh integrated checkout; frozen candidate later.

- Complete 25 HTTP folds + pooled paired group bootstrap from ed923702e43930c2aba64e41be9bedfad7d87d8f; all 25 digest verified by clean A5 checkout, A6 independent D06 same 1500 IDs/family/metrics. Root checked exact pooled JSON: paired L1-B1 HTTP F1 +.04220494 CI95 [.02455596,.06107345], cost -.0473333 CI [-.074,-.022], false-expense1/1000→0/1000 Wilson and paired interval (not proof zero risk). L3 F1 greater but two false-expense; D06 L1. These are development, not locked. A6 remote CI review continues; candidate L1 final crossfit now active.

- A6 all 30 primary raw archive restores exact; A2 L3 five folds complete. Raw L3 F1 .909466, false-expense26/1000, not HTTP. Source 8497cd014de8b652f4a7c3b01bda41a883e657e9.

- A6 verified remote exact all 20 calibrated archives, four pooled 21 paired 5000-family CI checks. L1 raw .908911→threshold .878883 FE27→3/1000, pooled NLL .258618→.262222 CI delta includes0; ECE .018257→.012729 also inconclusive. Preserve negatives and do not conflate stage with HTTP. Source 00f5183e7a448d937e7165c3773d384bf04cf47e.

- A6 independent exact remote 50 paired family CI checks, 10 comparisons on 1500/300 IDs. All results development; L1 full HTTP separate. Source 20919bb8bddb4e2575952d6e166b0b155d48e98c.

- A6 exact verification package for 30 raw+20 calibrated folds, 4 pooled, 25 local actual HTTP D06 selection, independent C2. Preserve separate source and tests. HTTP final remote paired verification supplemental checkpoint pending. Source 53c079385142d052748287d276ef96a33db04160.

- RESULTS.md WIP primary data and CI, CLAIMS rows, primary_http.csv figure. All primary evidence integrated; no final M5 claims. Waiting ablations/curves, final candidate and QA.

- A3 final crossfit 5/5 durable source branch 5b25e9f7; selective calibration_final.py wrapper copied from exact Git blob fdbed741f9d6735eb7cdc5064333fb9c758ca649 to allow clean integrated final export. A3 assembling and calibrating, no frozen manifest yet.

- A1 25 only_* folds, ZIP+member hashes exact. A1 independent aggregate check (all systems) passed; A6 strict integrated replay pending. Source dcedc1de8a979df8656a8347243201f9c5903306.

- A2 15 LC10/25/50 grouped fold fits, LC100 reuse L1. A2 raw result archives remote exact. Curve early nonmonotonic; A6 replay pending. Source 1095848d22088ade1b5d977fa96b81294a219e0c.

- A4 25 drop_* exact remote checkpoints; temporary ref failure recovered without force. A2 pooled all 75 local + L1 reference verified, A1 independent 816 scalar estimates. A6 strict clean clone restore still pending. A4 L1 manual error review ongoing. Source 9c0aa1da93a1682d58936eec14e12851492dbed3.

- A6 independent remote full HTTP/paired QA and one-command replay progress from 2c856a5a500c1ef3c08cc4e2f081460ab7365a73. 75/75 ablation archives subsequently independently restored exact; A1 reaggregate all 17 rows/816 scalar/CI cells exact, A6 rechecked 272 intervals exact. Final strict replay after aggregate files and final candidate evidence integration.

- A1 rehashed 95 raw ZIPs, 17 systems 816 scalar/CI exact and 7-layer336 cells; A6 272 intervals and all75 remote restores separately verified. Source 4b50ffc063c89f76e2773e50d137e22f5e7022a2.

- A2 full paired results JSON+figures, 75 variant folds +5 L1 refs, all150 remote ZIP/manifest exact blob checks, A1 independent aggregate exact, A6 independent 272 CI checks. Raw ablation only, not release selector; no grid reduction. Source b7f6f2225caa55a13c897b93a3ed1b43484531a1.

- Final L1 C2 crossfit and full-train calibrator artifacts merged 39fa9862867a6682c03c0a5b2c8b537e1b6c7931; A6 independent exact remote restored 5/5, raw assembled archive, 200 grid cells, T derivative and paired CI; reconstructed scaled model hash dba5e842afe78743e891b4da4316070da6261ce4975b5e48850a78b1779c6baf, background 174ce24e9147e170391eb45fa477ff8286721369b0565f356c1beb803e091d9f, combined3509912 bytes. T=.976617700350258, threshold purchase .55, expense .85. Dev raw .879691, pre-guard threshold .867566. A5 actual open regression FAIL: V4 0 on all, L1 old150 0/100, recovered466 2/311, U3 0/80, new dev150 2/100; no model freeze, no locked data, no deployment. Preserve failed candidate and actual report (A5 pushing). D06 fallback permitted once before freeze, no tuning on old regression or locked; L2 C=.5 next zero-OOF-FE. V4 stays active.

- L1 failed existing open regression gate (negative persisted; no freeze). One predeclared fallback L2 C=.5, exact independent D06 rank, record separate final_selection_fallback_L2.json. A3 same train-only OOF calibration, no tuning on old regression/locked; preserve L1. A5 evaluate identical regression/engineering before deciding G2. No further fallback if L2 fails.

- M2 ablation/curve complete: all75 remote +5 L1 reused; A1 816 and A6 272 interval independent checks; direct links in RESULTS. Final L1 operational p95 7.239ms, size3,509,912, SHAP660/660 but regression safety FAIL. Preserve actual negative report, one D06 fallback L2 before freeze. M5 still pending no locked.

- A1 independently verified 29,828 feature vocab, coefficients/intercept exact raw/T, background unchanged; actual L1 rejected by open regression. Draft not final L2 card. Source 456dc498562c730ba5374075c9cd0539e61013c5.

- A4 reviewed 50 distinct synthetic errors from complete 1500 OOF; 45 gold supported /5 ambiguous noted without relabel. 283 finals; origins raw102 threshold78 V4 gate75 U2 3 U3 6 extractor19. No locked; additional final 4 regression failure analysis pending. Source c903b8e515c0118c0c63fbb77e4ef8bedff040af.

- Fallback wrapper exact A3 source c7a314afe03e102abbf91d9da313de7c2b63bc30 with --selection-file verifying committed bytes/ancestry and rejecting writes to original L1 subtree. A1 independent review no model math change, py_compile exit0. L2 one fallback authorized at selection commit33f70392; proceed clean integrated checkout.

- A6 independent exact 886 ID/gold/family rows, 20 paired deltas, FE Wilson/IDs, p95 nearest-rank & bootstrap, perturbation/size/checks. L1 operational 7.239ms p95, 3,509,912 bytes, 660/660 SHAP exact but old dev2/311 and new dev2/100 FE vs V4 zero: rejected. No locked/freeze. D06 next ranked fallback active. Source b992d8f855ff53992e923f28a3da73eca4e92975.

- A6 all75 remote restores exact, 17 systems bootstraps, final L1 raw 5/5 and calibrated byte reconstruction exact; independent verification supports evidence not release. Strict final replay update and fallback due next. Source 94fd8cf6321d90aafc6b03445a31788d149553be.

- A4 independent four actual L1 false-expense cases replay source bdf1fa0, exact text+guard failure diagnosis; docs/ai/ERROR_ANALYSIS added links to 50 manual OOF reviews/283 errors and 4 final failures. No patch/relabel. Root integrated Python suite 157 run,156 pass,1 legacy skip, exit0 at 992707b.

- A6 generalized one-command replay and L1 negative QA ef89be2d5f17e92543d9cf48b9c14df8f7cd51a4 merged. Partial integrated evidence 39 checks (75 ablation restore, 272 paired interval checks, primary/HTTP, baseline figures, OCR/Regret, slot 16,524 row-slot checks, L1 final raw/cal). Actual L1 regression safety gate FALSE, p95/size/SHAP evidence PASS. Strict final awaits only L2 fallback actual artifacts & QA then clean clone replay. Root 157 Python tests 156 pass/1 skip, Node22/22 at 992707b, G1 hashes unchanged.

- L2 one fallback raw full refit/crossfit 5/5 integrated 65d07cc905f94a060b6a0eec2a76a745724531c8; A6 independent exact remote archive/member, all 1500 train OOF IDs/300 groups and separate dev150, G1 and D06 preserved. A3 reports calibrated 252555 bytes, T .8096071, purchase .60 expense .85 and exact new hashes, pending final export/QA. No locked/freeze/deployment. L1 failed kept.

- A6 41-check clean partial replay exit0, all L1 negative, slot/OCR/Regret, raw/cal/ablations verified; L2 final QA pending strict. No gate relaxation. Source 21bd880c4163a797cb0a4f6ff417c8db46b3762b.

- A4 exact pinned diff main unchanged, 117 ZIP 631 safe hashed members, 125250 repeated synthetic prediction rows, 13870 text fields screened no recognized PII/secret patterns, two fictional demo assets regenerated identical, max changed2.85MB; inherited history not scanned. Incremental fallback audit next. Source 7124d47ae3872d4627f3a5b9b254652a12f4f903.

- L2 technical card draft + wrapper independent review merged A1 ba04cbcea2127a093cf3eacc4a508498084b1bba; 2060 IDFs unchanged, 6180 coeff+3 intercept exactly raw/T, means alignment exact, 252555 B. Train OOF pre-guard threshold F1 .867793 FE5/1000; dev pre-guard .88→.848507, FE2/100. Actual fallback regression and operational QA pending A5. No deployment claim.

- A6 independent remote calibrated artifact verify_final exit0, exact scaled model/background bytes 252555 total; T .8096070778971628, threshold .60/.85. Actual A5 open regression preliminary FAIL: recovered4661/311 and new dev2/100 vs V4 zero. No further candidate, no production. Source b605c543364a2a741c3586fe01f60f190568b3bb.

- A2 plan/self-test PASS 87 steps and 23 source pins, 12 CLI flag sets. Full expensive refit not rerun; read-only A6 replay independent. No auto freeze, no locked, no deploy. Source 26aeea02cd193976ac96dcc7287817df1b1cc370.

- L2 actual open regression and operational evidence selected from 239878c9be373a89b0964216f890bcc50c28f305, no model changes. FAILED safety: recovered466 FE1/311 vs V4 0; new dev150 FE2/100 vs V4 0; old150/U3 no false-expense. A4 independent four case replay confirms old dev-012 and C071 family flags/guard, student case .8054 below .85 resolves by threshold not guard. A5 operational p95 predictor24.875754ms (250, CI [20.762566,38.538471]), local HTTP p95 88.531485ms, max predictor302.35ms; shared CPU not head-to-head speed comparison; 252555B, 660/660 SHAP exact. Both candidates rejected; no further fallback/tuning, V4 remains live. A6 remote exact audit and strict replay pending. L2 may freeze only as research-only rejected artifact for Claude's one locked evaluation; release eligibility false regardless of score.

- A6 exact remote final L2 calibration and negative open regression audit: all row/interval/latency/SHAP/size checks reproduce, release safety FALSE. Both candidate failures immutable. Strict clean replay running. Source 82ee24a679273f9aaf846beb7fb8f0945e075c40.

- A1 final L2 technical card marks REJECTED, operational and open regression exact, full train and calibration artifacts, no release/retune. Source 3cc1d7d200e685b922fa2773ca8ab922dcb795a0.

- L2 actual educational example source 06e715b5e273d6f0ed86d0056a7f7641ec1079f5: fictional Sepatu, active feature counts 0/0/7/10/55=72, logits [-1.675948,-.956140,2.632088] labels clarify,expense,purchase; softmax [.0129285,.0265557,.9605158], purchase threshold.60 all guard pass; SHAP base .316399 + situation1.733732 + sequence1.538096 =3.588228 margin additive error0. This example explains math, not accuracy; both candidates fail release safety.

- A4 L2 independent four-case actual HTTP + incremental public QA merged fda635e. Three false-expense retained, one prior L1 error now held by .85 threshold, not guard fix. Pinned incremental diff47 paths, max207678 bytes, one raw ZIP safe exact, regression gzip1772 paired rows matched source (no raw user text), zero recognized PII/secret patterns, no images/docs added. Final candidate rejected. No further model changes.

## Research-only freeze decision (18.35 WIB)
Complete evidence for both final candidates: L1 false-expense 2/311 historical +2/100 new dev; L2 1/311 historical +2/100 new dev; V4 zero all open sets. No additional candidates, tuning, guard changes or promotion. L2 final attempted predeclared model is frozen **only for a research assessment by Claude/owner** of independent 120 set as requested, marked rejected for release permanently in this run. Its known regression gate already FALSE regardless of locked score. Manifest `research/v5/configs/frozen_candidate.json` pins 64 artifact SHA256 including 2 model files (252555 bytes), runtime, exact G1 corpus/protocol/selection; candidate_id antive-v5-L2-C0.5-research-rejected-2026-12-30. V4 live unchanged. No locked test here. Claude run exact freeze commit after validating private file hash, `python -m research.v5.evaluate_locked --input <locked.csv> --systems v4,v5 --locked --set-name owner_locked --output <private-result.json>`; return only aggregate report and evaluated commit/input SHA, no raw CSV or per-row output pushed publicly. Independent A6 strict clean replay already 43 checks exit0, missing=[] on 2836820; synthetic eval_smoke.csv on this new frozen commit pending. Final post-freeze verification is documentation/evidence only; never modify frozen artifact or decision after locked evaluation.

- Research freeze commit immutable `a8e31058d46e6037a48500130e80051fa8a37393` (exact reference to supply Claude). This commit only changes documentation after freeze, no candidate source/model/manifest changes. Strict replay evidence and synthetic functional smoke to follow.

## Gate 2 research handoff complete — release denied (18.40 WIB)
- A6 final independent strict replay `283682069d3ae4c8b78a833ebcfd264826da7b76` clean detached checkout, 43 checks all pass/missing=[]; both L1/L2 candidate_open_false_expense_gate false. Strict evidence `research/v5/audit/REPRODUCTION_FINAL.json` + compressed log from c9698286. All user-readable methods/claims/model cards/figures/results in docs/ai/INDEX.md; full training driver plan validated (not rerun full fit).
- Immutable research-only freeze SHA **a8e31058d46e6037a48500130e80051fa8a37393**, manifest SHA256 3a6e79dc509e69aa064e80521e93a944cc32b80d1e63fba0745c4f0e810360e7, 64 tracked source/artifact hashes verified by A6. Actual model hash 3fb6da255762cf27a2aec010089b66fd429c5f06924263ee01fba7eb3a978c98 and bg 5bcc588239836c21e2e5177b1b2ce876f9d340e99e631b2490b1ae81b7735027. No candidate weights/source/config altered after freeze.
- Fresh clean exact freeze checkout A6 actual evaluator synthetic eval_smoke.csv only, six rows (not --locked) exit0, V4 and V5 correct scoped commits, model-scored SHAP parity/additive true, 12 HTTP draft/no writes; Python157 run,156 pass 1 existing optional skip, Node22/22, exit0; evidence merged from ba4080ca5a8d82fed6c1a288138d4770f2da2123. Smoke is not accuracy evidence. No locked set seen.
- M0,M1,M2,M3,M4 and research preparation M5.1 complete. M5.2 external owner/Claude-only locked evaluation remains blocked; release criterion already failed, V4 stays production even if locked result excellent. User/Claude uses exact freeze and private input, returns aggregate + input hash + exact commit; do not push locked text/output rows. Then update aggregate RESULTS/CLAIMS only, no model/threshold/guard tuning or deployment. Pause watchdog until owner result. Main unchanged 65cabdb.


## M5.2 — 20.20 WIB, laporan terkunci diterima

Agregat dan ringkasan dari pemilik/Claude masuk. A6 mengulang 425 pemeriksaan aritmetika matriks, mencocokkan 64 pin/ukuran blob dan SHA evaluator+manifest, tanpa membaca raw holdout. V4 .681833 F1; L2 .625542, FE3/80 vs2/80, recall expense 45%→30%. Gate release gagal. Rencana analisis/kelompok sensitivitas dan overlap berasal dari MD eksternal, tidak direkomputasi tanpa data privat. L1/L3 tidak diuji dan set ini dikonsumsi. Lihat `research/v5/audit/LOCKED_AGGREGATE_REVIEW.md`. Handoff terakhir dipisah dari log historis.

### M5.2 final integration
A1 exact aggregate and archive verification merged 3d274925; A3 locked results e4ec641; A6 audit c7aed562. Owner approved A–D at 20:24 WIB and replaced V6 proposal with V4c. No further V5 evaluation/training. PR v4-fixes and V4c development are separate from historic freeze.

## Log checkpoint V4c (30 Desember 2026)

# Handoff AI Antive — M5 selesai, V5 tidak dirilis

Tanggal: 2026-12-30. Branch penelitian: `ml-v5`. **V4 tetap production**. Jangan merge/push main, force push, deploy, mengubah model/threshold/guard frozen, atau mengulang evaluasi locked.

## Status terakhir

- M0–M4, M5.1 selesai. Gerbang 1: `710dc60a674f278e93ad538f01f9c7760bdea774`. Korpus 1.650 sintetis (1.500 train/150 dev; family-grouped), semua fold/checkpoint dan bukti audit ada di `research/v5/`. Audit 43/43 replay; 156 Python lulus, 1 skip bawaan; Node 22/22; synthetic OCR 280/280. Refit lengkap tidak diulang; replay arsip lengkap.
- M5.2 diterima sebagai **hasil penelitian negatif** (bukan kelayakan release). Claude/pemilik melaporkan 120 kalimat uji yang ditulis manusia, 40 per label, dan input SHA-256 `e98de26214a1817079e6f065422c08365cf5f0fd8843505600493b136381e461`. Audit agregat 425/425 aritmetika cocok, tetapi input privat/CI bootstrap individu tidak diakses. V4 F1 .681833 (82/120), V5 L2 .625542 (77/120); FE V4 3/80, V5 2/80; recall expense 45%→30%; selisih F1 -.056291 CI95 [-.123667,.007103] dilaporkan Claude. Empat syarat locked gagal. L1/L2 sudah gagal open regression sebelum locked.
- Freeze penelitian **`a8e31058d46e6037a48500130e80051fa8a37393`**, manifest SHA256 `3a6e79dc509e69aa064e80521e93a944cc32b80d1e63fba0745c4f0e810360e7`. Model L2 252.555 byte, p95 predictor locked 4.303688ms pada CPU evaluator Claude, SHAP 120/120. Ini bukan bukti perbaikan akurasi atau latensi produksi. Seluruh 64 pin tetap identik.
- Main baseline `65cabdb553c9c162741453dcf3ae2f29c1e6fa25`. Tidak ada promosi model V5; **set terkunci sudah dikonsumsi dan tidak boleh menjadi holdout lagi**.
- Histori lengkap dipindahkan ke [WORKLOG.md](WORKLOG.md) tanpa membuang log. Ringkasan dan tautan: [INDEX.md](INDEX.md), [RESULTS.md](RESULTS.md), [QUEUE.md](QUEUE.md), [MODEL_CARD_V5.md](MODEL_CARD_V5.md), [LOCKED_AGGREGATE_REVIEW.md](../../research/v5/audit/LOCKED_AGGREGATE_REVIEW.md). Agregat pemilik/Claude di `research/v5/results/locked/hasil-uji-terkunci-agregat.json`.

## Cara melanjutkan

1. Verifikasi bukti arsip (tanpa fit/holdout): `python -B -m research.v5.audit.reproduce --output /tmp/antive-evidence-replay`.
2. Tes aplikasi: `python -m unittest discover -s tests -v` dan `node --test tests/test_impulse_reflection.cjs tests/test_receipt_ocr.cjs`.
3. V4-fixes (pemilik sudah menyetujui): branch terpisah dari main dengan perubahan aplikasi yang diseleksi, model/ambang V4 identik, uji empat set regresi terbuka, PR tanpa merge. Hasil tambahan 85/120 dari laporan Claude hanya eksploratif; jangan gunakan ulang locked set.
4. V6 (jika pemilik menyetujui): proposal saja, tidak melatih. Butuh data bahasa manusia dan holdout baru yang dibuat orang lain. Keputusan desain/training selanjutnya melewati persetujuan terpisah.
5. Commit/push per tugas, maksimal 15 menit selama aktif; checkpoint per fold panjang. Catat bukti, SHA, kekurangan, dan perintah resume di HANDOFF; pindahkan histori ke WORKLOG. Tidak memublikasikan data pribadi, raw locked, struk asli, maupun kredensial.

**Tindak lanjut disetujui pemilik (20:24 WIB):** PR `v4-fixes` dari main (tanpa merge), V4c E0–E3 dengan protokol pra-pelatihan. A2 data/protokol, A4 PR, A5 evaluator; A1 runner, A3 threshold, A6 independent QA. Jangan gunakan hasil resmi V5 sebagai holdout kembali. Lihat QUEUE dan D08; tunggu protokol dipin sebelum train.

Instruksi bahasa laporan: gunakan istilah “120 kalimat uji yang ditulis manusia”; asal-usul metode sekali di DATA_CARD dan metode, pengujian dengan penulis di luar tim dicatat di LIMITATIONS. Jangan klaim banyak pengguna atau kelompok usia. Queue V4c tercatat; PR checkpoint 76a2bdb, regresi sedang berjalan.

A6 checkpoint 162d270: audit script + pretrain checklist; self-test PASS. A2 draft/data still pending; no training allowed.

A3 checkpoint d09cbe1: E3 thresholds source, 14/14 synthetic tests, primary references; no data or model fitting. Actual threshold selection awaits verified new-family OOF and protocol.

A5 checkpoint b6b6f41: locked evaluator and runtime; 6 synthetic HTTP cases, 4/4 SHAP per system. No human_val accessed, dev suite/OOF replay pending.

A1 checkpoint da883bb: original legacy fit fixed each fold; new family folds isolated. Four static tests PASS, no fitting until G-C0.

A6 independent audit d03f989: exact source/split hashes, 9/9 historical comparisons, 0 matches/PII patterns; no raw val output. E1 requires corpus/family/fold QA; final protocol amendment exact PR pinned pending merge. CSV integration is blocked by disclosure confirmation; owner picker sent. No fit.

A2 final V4C_PROTOCOL.md revision 3496efd, hash 42975a1329a0190bcad4f7f071547e06fcd2c6e0af8b93b80f6cae15a5005b12, exact v4-fixes PR c359c315. This checkpoint includes protocol and aggregate metadata only, not raw CSV blobs or agent parent. Await owner explicit public CSV confirmation before raw integration. No fit or val eval yet.

A5 f40791d: final evaluator, six unit tests, three-system synthetic smoke and OOF parity pass. A1/A5 E0 privately running after user requested A–C report delivered. Exact protocol 42975a13 and PR c359c315. No raw publication until explicit owner confirmation.

A4 E2 feature checkpoint 510076e; exact source-only runtime 54e859d, 14 contextual cues only fifth feature block, legacy event/gate byte-identical, 28 synthetic contrast examples no human_dev verbatim. No fit or human_val, branch auto-deploy disabled. Candidate loader must validate new signals pin; no loosened production model guard.

A1 E0 no-fit reproduction pass (2c6a539), clean exact protocol and PR, 4/4 tests, manifest exact model/background and thresholds. A5 human_val eval pending, no fit or raw publication.

A5 E0 one-shot done 1a1fff4: human_val n60, 44 correct, F1 .723563, expense recall 9/18=.50, FE2/42, SHAP60/60 exact, p95 predictor 56.12ms shared-host. Four open sets FE0, 886/886 SHAP. No raw/per-row in repo; one-run receipt preserved. E1 still corpus and QA/permission pending; do not rerun E0 val.

A2 synthetic-only corpus fdb4c6b, 647 AI rows/239 families, 216P216E215C, sha e3175394; zero verbatim human sentences or original substring>=12, zero PII pattern hits; A6 independent count/legacy/lineage audit PASS. No source or split CSV nor A2 branch parent merged. A1 prefit plan pending; no fit until A6 verifies exact fold isolation.

A6 d4035e3: final protocol 2 exact edits; PR c359c315 clean suite 109 pass+1 skip, Node22, independent 1,772 paired HTTP requests exact aggregates; corpus16/16 independent mechanical checks, 7.56M historical comparisons, val exclusion A2 aggregate. A1 private plan 4764a69 (707 new, 240 families) awaits fold audit. No raw CSVs. E1 private fit only after QA.

A1 prefit aggregate cf0e263: 4,796 fit rows; legacy 4,089 fixed, 707 new/240 families across holds 140/141/143/140/143; plan SHA 4764a69, selection SHA e6d4bbb. A6 independent fold QA underway. No fit, no row IDs or human CSV.

A6 17e6630 OOF prefit 19/19 PASS: independent reconstruction exact plan/pins, all 240 new families single fold, legacy fixed, no human_val in training checkout. Coordinator approved E1 private fit at 20:43 WIB. Per-fold aggregate/hash public; model/row-level data encrypted owner-private until disclosure clearance. A5 E0 OOF on same 707 new held rows; no re-run of validation.

A1 E1 fold1 4d422ce: fit4656/held140, 36 iterations, 11.269s, portable parity140/140 (max 5.55e-16), model/background 4,428,132 bytes; private encrypted recovery, public SHA only. Fold2 underway.

20:46 WIB: Pemilik secara eksplisit mengizinkan ketiga CSV sumber/split dipublikasikan pada repo publik geraldmartadinata/antive. A6/A2 audit SHA dan pola PII sebelumnya lulus. Hanya tiga CSV ini yang diintegrasikan; semua branch publik memerlukan izin sebelum data manusia baru dipush. human_val tetap evaluasi A5 saja; tidak dibaca untuk fitur. PR #8 pemilik yang akan merge, jangan ubah. Parser regression follow-up dilaksanakan terpisah dari runtime E0–E3 untuk menjaga protokol. Gabungkan checkpoint kecil, push paling lambat 15 menit.

Owner direct 20:49:52 WIB supersedes previous ask-before-push: routine safe experiment branch code/tests/docs/log/config/synthetic/aggregate/checkpoint/scanned models and 3 CSV authorized. No main/deploy/force/delete/new human data/paid without approval. Human_val rows private. A6 E0 audit323/323 PASS cda57b8; E0 selection F1 .817259, FE6/473, recall expense174/234. E1 folds2/3 public aggregate, folds4/5/final encrypted privately complete; A1 publication audit126/126 PASS, A5 all 707 OOF .840215 FE6, human_val in progress once; parser patch separate. Batch checkpoint within 15min.

E1 final: 4796 rows, model 330ec584, background 9bdaf0f7, 4,597,197B, 49 iters, parity max1.67e-15. A6 scan126/126 and 214,175 vocab keys no recognized PII/secrets, six exact safe archives + restore. A5 E1 OOF F1 .840215 FE6/473, human_val 44/60 F1 .724691 FE3/42 (fails), expense9/18 no gain, new_dev FE1 vs0 (fails), SHAP946/946 p95max14.64ms. No rerun. E2 same plan hashes verified A1, source54e859d and A6 source audit PASS, private fitting now. A4 separate parser patch 6b5d167: three requested examples correct draft extraction, 886 pair regression no label/price changes, 7 item fixes, 115 Python pass1 skip Node22; not applied to PR#8/E0–E3.

E2 safe artifacts d6794e5: 6 ZIPs/restore exact, E2 full4,644,412 bytes, model d4dd2c28/bg79c39dae, A6 c62f34c 126/126 privacy and lineage 6/6; OOF F1 .840006 FE6/473 expense174/234, human_val44/60 F1 .724691 FE3/42 expense9/18 unchanged (fails gates). E3 OOF E1 parent, grid441 feasible, selected expense .60/purchase .50, F1 .849017 FE6, A5 direct707/707. E3 one-shot 46/60 F1 .754656, Δ+.031093 CI[-.016686,.093978], expense recall9/18 unchanged, FE3/42 and new_dev FE1/100 fail. All E1–E3 rejected; no further fit or val; final audit/aggregate/archive docs pending. A2 data report 9c89ca3.


E3 final evidence f697e172, A5 7ae5ba5, A6 49d41309; all candidate gates failed, no release. Final restore-only audit pending.
A6 final restore-only review 8b3adffa: 13 safe archives/39 members, 8/8 aggregate hash, 20 matrices reproduced, no protected val rows or execution. Semua tugas selesai sesuai protokol. V4c ditolak, tidak meminta final locked test dan tidak ada eksperimen kelima.
