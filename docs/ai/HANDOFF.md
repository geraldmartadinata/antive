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

## A6 · M0 audit independen (branch ml-v5-a6)

Reproduksi 150 fixture publik dan enumerasi Regret Lab ada di `research/v5/audit/README.md`, dua skrip, dua JSON replay, dan `PRODUCTION_SMOKE.json`. Raw V4 138/150 macro-F1 .919663, guard U3 langsung 132/150 .8800197, HTTP 126/150 .841037; semua draf stateless. T5/T7/T9/T10 cocok; T3 SHAP 92.3292% tiga blok handcrafted, training T3/T4 menunggu Gerbang 1. Tidak ada training dan set terkunci tidak dibaca. Lanjutkan review 100 baris A2 dan evaluator A3 dari clone bersih ketika keduanya siap; kemudian M4 OCR setelah koordinasi.

## A6 · M4.2 OCR ongoing

Synthetic generator/fixture design, coordinate-only deskew and unit regressions are now in the OCR-owned paths. The two demo JPGs are newly generated, no original image data used; README updated. RapidOCR installed in isolated `/tmp` dependency target (do not commit packages). Real full OCR benchmark is pending: use `python -m research.v5.ocr.generate --output <dir>` then `python -m research.v5.ocr.evaluate --fixtures <dir> --checkpoint <jsonl> --output <json>`; checkpoint supports resume. Before/after use identical recognized boxes. No production edits or training. Acceptance only after real OCR ≥32/40 and ≤2 wrong fill on each ±5°; original 40/40.

A6 clean-clone evaluator review recorded in `research/v5/audit/EVALUATOR_REVIEW.md`; 8/8 tests + historical 150 exact HTTP metrics, two hardening recommendations to A3. M4.3 formula independently checked.

A6 independent Gate1 data review initial results `corpus_review_initial.json`, `label_review_initial.csv`: seed1216 text-only sample before unblind →98/100 agreement; E025-2 and P066-1 returned to A2 for explicit own payment/purchase intent. Structural audit 94 same-family near pairs matches all-pair manifest; 0 exact/normalized duplicates and family/split overlap. Dev split initially biased (all 50 expense dev regular payment), advised deterministic slice coverage. A3 final hardening 12/12 clean checkout passed. Training still blocked until final corrected corpus re-review.

OCR per-image WIP checkpoint copied to `research/v5/ocr/results/checkpoint.jsonl` and exact synthetic fixture manifest to `fixture_manifest.json`; regenerate fixtures then seed an isolated local checkpoint from these bytes if the process is interrupted. The output remains incomplete and cannot support acceptance until all 280 images run.

A6 independent M1.3 PASS on exact corrected corpus `caac0dec1e78353262b3e3725b725c0357ff0173`, SHA256 dd23e638b6809d978b5cfb85a00129f8fd1bc29ce54024a8da05f806c894e878. Both sample disagreements corrected, same sample now 100/100 accepted (original 98/100 retained), SHA256 seeded dev slices corrected, independent all-pair audit exact matching 94 pairs/zero cross. A3 latest 8a520d1e 12/12. See `research/v5/audit/GATE1_QA.md` and review CSV/JSON. Coordinator alone closes Gate1 and starts fit. Resume OCR partial checkpoint; no V5 training performed by A6.

A6 M4.2 real local RapidOCR evaluation completed 280/280; `research/v5/ocr/results/summary.json` acceptance true, 40/40 totals at every angle after deskew, 0 wrong at each ±5°, original0° unchanged40/40. New fixtures synthetic and per-angle repeated originals; no historical report replay or production OA claim. Full backend100 (99 pass/1 legacy skip), Node22 pass. Checkpoint JSONL complete, manifest and model hashes captured. Final real API smoke + demo bytes to be verified before merge.

M4.2 final local HTTP smoke: both final synthetic demo images return correct item + nominal (Parfum Melati Rp126500, Mouse Nirkabel Rp204500), rotated fixture correct Rp47000; three HTTP200 no-store and absent consent403. Full 280 fixture hash parity verified after demo-only generator adjustment. Results complete and ready for independent coordinator merge of OCR-owned paths; no main/deploy.

M2 A6 first-fold independent verification: integrated 111f62d structure4/4, calibration12/12, runtime10/10. A1/A2 identical plan SHA 5357b97d..., own verifier all outer/inner group/IDs/class/hashes exact; first B0/B1/B2/L1/L2 complete checkpoints raw confusion/selected inner OOF/grid cost and model/background digests recounted. `research/v5/audit/M2_QA.md`, `verify_fold.py`, `FOLD1_REVIEW.json`. Full M2 still ongoing; B1 gate explicitly not HTTP. No locked input or duplicate fit. Continue recount when further fold artifacts complete.

A6 fold1 remote restore verified actual A1 76c71c7 and A2 f65166f archives (6 total, exact member/marker SHA and local raw equality), canonical independently recounted metrics SHA 208b5899…; `FOLD1_REMOTE_RESTORE.json`. A3 B2/L1/L2 fold1 calibration independently recounted from existing OOF: 200 threshold-grid values, 300 probabilities, paired-family bootstrap intervals per system, all pass. B2 NLL improved, L1/L2 outer NLL worsened; preserve as findings. See `verify_calibration.py`, `calibration_fold1_*.json`, `M2_QA.md`. Next: restore/recount remaining folds after producers checkpoint, eventual clean candidate replay only from frozen SHA. No locked input.

A6 primary raw/calibration independent QA complete: all 30 raw archive restore exact; A1 raw b4bf2fed, summary 5b6495fb; A2 raw 8497cd0; A3 00f5183e full 20 calibration archives and 4 pooled summaries. Review evidence in research/v5/audit/{PRIMARY_RAW_AGGREGATE_REVIEW,L2_L3_RAW_AGGREGATE_REVIEW,PRIMARY_CAL_ALL_REVIEW,D06_INDEPENDENT_SELECTION}.json. 25 local actual HTTP report SHA/ID/gold verified, pooled D06 selects L1 (FE0, cost .202667, F1 .815127), L2 runner-up (FE0, .220667, .802141). L1 final inner aggregate grid chooses C2. Remote full HTTP archive and pooled CI recheck next. No locked data, no refit. A6 then implement one-command isolated replay.

A6 final primary remote A5 ed923702 verified full 25 HTTP folds and pooled SHA58b2d7f; all nine stage metrics+group intervals and 28 paired intervals exact; full independent JSON compressed gzip and compact pooled report. A3 paired 20919bb independently reproduced 50 intervals. Added no-fit one-command `research.v5.audit.reproduce` command + REPRODUCE.md, tested against current integration while ablations still being merged; strict completion pending full archive and figure outputs. No locked dataset or fresh model training. 

A6 one-command progress replay actual e42ae554 integration checkout plus newly added audit source, exit0 PARTIAL, 35 verified checks, only missing all 75 ablation variant archives; complete primary raw/cal/HTTP, OCR and Regret evidence replay passed. Exact SHA/check list in REPRODUCTION_PARTIAL.json. Strict final clean clone test after remaining ablation merges.

A6 final raw ablation audit complete: remote A1 dcedc1de (25 only), A2 1095848 (25 L2/L3/learning curve + plan), A4 9c0aa1d (25 drop), all 75 exact archive/member/complete-marker restore and producer byte equality. A2 b7f6f222 raw aggregate SHA7384d5b9e520... and figures equal. Independent verifier covered 75+5 raw checkpoints, nested LC families, same 1500 rows and 300 families, 272 metric/paired interval checks; ABLATION_REVIEW.json. A3 remote39fa986 final raw archive394d5c3d... and five crossfits, 200 calibration grid cells, independent T, 21 dev CI; exact byte derived model dba5e842... and bg174ce24..., 3509912 bytes, FINAL_CALIBRATION_REVIEW.json. Updated strict evidence replay to include independent ablation and final candidate artifacts, baseline figures, not a fit. A5 candidate regression/SHAP/latency pending. No locked or deployment.
