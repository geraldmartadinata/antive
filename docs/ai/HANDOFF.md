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

## A2 fit checkpoint — G1 passed
Coordinator explicitly approved G1 710dc60a674f278e93ad538f01f9c7760bdea774, corpus SHA256 dd23e638b6809d978b5cfb85a00129f8fd1bc29ce54024a8da05f806c894e878, protocol SHA256 49bc19df663d31f14738c924ff1f8a68e33d4f8742e1a3c245e8d828409c9aa5. M2.2 prefit tested; start L2 and L3 nested folds one at a time, push checkpoint each fold with raw logits, grid, model/background; coordinate A3 calibration. No final locked data consulted. Resume using `python -m research.v5.src.ablation --execute --systems L2 --outer-fold 1 --gate1-commit 710dc60a674f278e93ad538f01f9c7760bdea774 --corpus-sha256 dd23e638b6809d978b5cfb85a00129f8fd1bc29ce54024a8da05f806c894e878 --protocol-sha256 49bc19df663d31f14738c924ff1f8a68e33d4f8742e1a3c245e8d828409c9aa5`. See PREFIT.md; fit not yet started at this checkpoint. 

### A2 L2 outer fold 1 complete
Actual nested fold completed. Raw exact checkpoint archived as `research/v5/results/ablation/checkpoints/L2-outer_1.zip` SHA-256 `3021858f63a896d763e7ef2fe8b6c24996d96d4e09df457ce802fb2fcb35e9e6` (120616 B) with manifest (all six member bytes/hashes). Plans archive SHA `62f1c281b121ee9a149b16714998597d0428b870f87e57319ddde8ded50ead7d`. CLI Git push authentication unavailable; connector non-force writes verified remote. To restore: `python -m research.v5.src.ablation_checkpoint restore-all` (checks archive, exact members and complete marker; rejects symlink/path traversal/corrupt/conflicting files). Actual L2 fold 1 pack+restore diff -r exit0. A1 uses same helper with `--root research/v5/results/oof`; A2 summarizer use `--reference-output research/v5/results/oof` when comparing L1. Next L2 folds2–5, L3 folds1–5, all ablations/curve per fold. No locked.

A2 L2 outer fold 2: COMPLETE, inner-selected C=0.5, raw macro-F1=0.916914, false-expense=3/200. Archive `L2-outer_2.zip` SHA256 `d103f5c8b6a7b509a4b420db34a235bf29077ded6085f05a8a487355097cf334` (122375 B); exact raw members/marker verified. Resume next uncompleted fold using PREFIT command, restore-all first on a clean checkout.

A2 L2 outer fold 3: COMPLETE, inner-selected C=0.5, raw macro-F1=0.893140, false-expense=9/200. Archive `L2-outer_3.zip` SHA256 `1804203ec4227b251690b5b0c3d52594d697aa5ad6853773b2a13b3ba00b058f` (119996 B); exact raw members/marker verified. Resume next uncompleted fold using PREFIT command, restore-all first on a clean checkout.

A2 L2 outer fold 4: COMPLETE, inner-selected C=0.1, raw macro-F1=0.867317, false-expense=8/200. Archive `L2-outer_4.zip` SHA256 `a0ae26aafb7fbf8e76f2568957ce11ebf48118bba3356411e737a2026c421aa8` (121643 B); exact raw members/marker verified. Resume next uncompleted fold using PREFIT command, restore-all first on a clean checkout.

A2 L2 outer fold 5: COMPLETE, inner-selected C=0.5, raw macro-F1=0.891437, false-expense=2/200. Archive `L2-outer_5.zip` SHA256 `4b96dd96b3af5f30f7e9b67cd6b37137e88dc2a82050c9277b904864899abd52` (121161 B); exact raw members/marker verified. Resume next uncompleted fold using PREFIT command, restore-all first on a clean checkout.

A2 L3 outer fold 1: COMPLETE, inner-selected C=0.1, raw macro-F1=0.866755, false-expense=6/200. Archive L3-outer_1.zip SHA256 254a81996a987620201cf3e0158e62327a5acaf1f3c5ef5e96515cd90a2fa4b8 (839345 B); exact raw members/marker verified. Resume next uncompleted fold using PREFIT command, restore-all first on a clean checkout.

A2 L3 outer fold 2: COMPLETE, inner-selected C=0.5, raw macro-F1=0.959736, false-expense=3/200. Archive L3-outer_2.zip SHA256 663c16189a8fefa4ab0a4e5038d2f0e8dc1b3d8fcd44a62d3e53c61b70f4232e (811794 B); exact raw members/marker verified. Resume next uncompleted fold using PREFIT command, restore-all first on a clean checkout.

A2 L3 outer fold 3: COMPLETE, inner-selected C=0.5, raw macro-F1=0.906496, false-expense=7/200. Archive L3-outer_3.zip SHA256 813be29e9bdefd3b41e20bcbc984db9d0d4bb66e843006e3d8cbd8a6ceac7ab8 (805709 B); exact raw members/marker verified. Resume next uncompleted fold using PREFIT command, restore-all first on a clean checkout.

A2 L3 outer fold 4: COMPLETE, inner-selected C=0.1, raw macro-F1=0.907049, false-expense=8/200. Archive L3-outer_4.zip SHA256 75fa4acf8fb54c8c44d226378096e3759dfb2f6ca2cf1b95832eec5f9a204e79 (836535 B); exact raw members/marker verified. Resume next uncompleted fold using PREFIT command, restore-all first on a clean checkout.

A2 L3 outer fold 5: COMPLETE, inner-selected C=0.5, raw macro-F1=0.907629, false-expense=2/200. Archive L3-outer_5.zip SHA256 c8e1c649b8fa2afcc7dc74488a35020cf01d483b326ef1cdb3ef8baa12ea3161 (807832 B); exact raw members/marker verified. Resume next uncompleted fold using PREFIT command, restore-all first on a clean checkout.

A2 LC10 outer fold 1: COMPLETE, inner-selected C=0.1, raw macro-F1=0.804296, false-expense=15/200. Archive LC10-outer_1.zip SHA256 733898a1642d84ba7e222217085b12e902bd1f2a00bb6205baf94628c21a80d7 (153078 B); exact raw members/marker verified. Resume next uncompleted fold using PREFIT command, restore-all first on a clean checkout.

A2 LC10 outer fold 2: COMPLETE, inner-selected C=0.1, raw macro-F1=0.906285, false-expense=7/200. Archive LC10-outer_2.zip SHA256 264009f65a307e35d6f9046298fd0374ba5fb723e092cf41a2c3bfff849d9d71 (150306 B); exact raw members/marker verified. Resume next uncompleted fold using PREFIT command, restore-all first on a clean checkout.

A2 LC10 outer fold 3: COMPLETE, inner-selected C=5, raw macro-F1=0.890434, false-expense=3/200. Archive LC10-outer_3.zip SHA256 0878a61e3bed60cabc94ece66acfb78bfbb2a6bcadb1e13a6e0a0d14352a6143 (153026 B); exact raw members/marker verified. Resume next uncompleted fold using PREFIT command, restore-all first on a clean checkout.

A2 LC10 outer fold 4: COMPLETE, inner-selected C=0.1, raw macro-F1=0.860045, false-expense=11/200. Archive LC10-outer_4.zip SHA256 cb3915b9a252d9c23be446189ee7394479f2d1b87da8195428b64d002b4ad4db (146543 B); exact raw members/marker verified. Resume next uncompleted fold using PREFIT command, restore-all first on a clean checkout.

A2 LC10 outer fold 5: COMPLETE, inner-selected C=0.1, raw macro-F1=0.846677, false-expense=7/200. Archive LC10-outer_5.zip SHA256 a91ee714a50834a0ff6759bbacdc713d90b1da6ee553edad8570d7c1eefc8393 (150867 B); exact raw members/marker verified. Resume next uncompleted fold using PREFIT command, restore-all first on a clean checkout.

A2 LC25-outer_1: COMPLETE, C=1, raw macro-F1=0.794204, false-expense=16/200, archive SHA256 9ebf769c63405653a3505bc0afc6823d870521c759c5fd24c3ea734b3ebbbb8c (329674 B), exact raw members and blob checked.
A2 LC50-outer_1: COMPLETE, C=5, raw macro-F1=0.863397, false-expense=6/200, archive SHA256 d7e7bbb6457645168a1bb4bee4f077808e1cba473fbc75157b6e8c4527116c8e (560346 B), exact raw members and blob checked.
Continue next outer fold (both independent LC25/LC50 fits), restore-all before resuming a new checkout.

A2 LC25-outer_2: COMPLETE, C=10, raw macro-F1=0.939403, false-expense=5/200, archive SHA256 d1fd9b37842559af79fd79acda2263ef1eb87eb6cdf3ddf7de8548e7b7647107 (319461 B), exact raw members and blob checked.
A2 LC50-outer_2: COMPLETE, C=1, raw macro-F1=0.939811, false-expense=5/200, archive SHA256 e46faac785128798f080410310d367c9e0ef56efb37aba14c3fb22edfc25a019 (554485 B), exact raw members and blob checked.
Continue next outer fold (both independent LC25/LC50 fits), restore-all before resuming a new checkout.

A2 LC25-outer_3: COMPLETE, C=0.1, raw macro-F1=0.863664, false-expense=10/200, archive SHA256 6fbf5abef4d4c3d7832cc341430dedb7fcb18a6183a74526296121834bfcbe72 (322474 B), exact raw members and blob checked.
A2 LC50-outer_3: COMPLETE, C=1, raw macro-F1=0.879793, false-expense=8/200, archive SHA256 7a24d9bc3a4e70464be08707d12939eab5cfc14b6ad31861758e5e21ef679bdf (558490 B), exact raw members and blob checked.
Continue next outer fold (both independent LC25/LC50 fits), restore-all before resuming a new checkout.

A2 LC25-outer_4: COMPLETE, C=0.5, raw macro-F1=0.853458, false-expense=10/200, archive SHA256 79f53acb43b83cd195c07cef3d14dadc5f4fd9351df39615c69e2967ec57cfea (317665 B), exact raw members and blob checked.
A2 LC50-outer_4: COMPLETE, C=0.5, raw macro-F1=0.867058, false-expense=9/200, archive SHA256 1c545dc5d69a9633a46828becaff541aef59eb197a4c36513071c45300ab2b56 (552631 B), exact raw members and blob checked.
Continue next outer fold (both independent LC25/LC50 fits), restore-all before resuming a new checkout.

A2 LC25-outer_5: COMPLETE, C=0.1, raw macro-F1=0.842961, false-expense=10/200, archive SHA256 10213bf52516c67831d60505d7dda25a42fcd4db6b38d5ff913b67a59b17910f (324813 B), exact raw members and blob checked.
A2 LC50-outer_5: COMPLETE, C=10, raw macro-F1=0.877066, false-expense=5/200, archive SHA256 306fabddfd9c04c0cf9c6ec0115005ec1f836478ed1aef602e75a913e0c735c6 (556633 B), exact raw members and blob checked.
Continue next outer fold (both independent LC25/LC50 fits), restore-all before resuming a new checkout.

## A2 M2.2 aggregate COMPLETE (raw OOF)
25 A2 +25 A1 only_* +25 A4 drop_* exact archives durable, all 150 ZIP+manifest Git blob hashes verified against remote branches. 75 ablation/curve folds +5 L1 reference restored and identity checked, 1500 OOF IDs/300 families, 5000 paired label-stratified cluster bootstrap. A1 independently matched 816+336 scalar metric cells exactly, A6 clean replay pending. Results `research/v5/results/ablation/SUMMARY.md`, JSON and CSV figures; raw L1 macroF1 .908911 vs rules .365705, Δ+.543206 CI[.518298,.567326], L2 .887179, L3 .909466. Raw data only (not calibrated or HTTP). LC .861853/.859064/.885474/.908911. Full reproducibility commands in SUMMARY. No locked access or release change.

Pinned A1 independent numerical audit: 4b50ffc063c89f76e2773e50d137e22f5e7022a2 `research/v5/wip/ABLATION_AUDIT_A1.md`, 1152 estimates/CI cells exact. Aggregate previous c1e85f9; no result bytes modified.
