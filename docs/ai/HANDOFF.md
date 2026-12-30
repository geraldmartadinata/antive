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

## A5: SHAP and Regret Lab checkpoint
- M3.2 T9 regression reproduced at base: 5/150 old open cases wrong panel
  final label; corrected U3 + extractor decision trace. New 5/5 tests pass
  locally; 144 available panels match 144/144, six FX bypasses have no
  fabricated SHAP. No model fitting, no locked data, no app parser edits.
- Run `python -B -m unittest discover -s tests -p test_v5_shap.py`.
- M4.1 protocol predeclared in `research/v5/regret/PROTOCOL.md` before
  simulation. Next implement/run audit-only JS comparison and sensitivity.

A5 follow-up: standalone SHAP route now shares full draft routing; skips
FX/English bypass with HTTP 503 instead of giving unrelated V4 attributions.
Old Python suite in writable temp: 102 tests, 101 pass, 1 existing skip.
Regret audit: `node research/v5/regret/simulate.cjs /tmp/regret-audit`,
28,800 synthetic sessions, 5,346 exhaustive current paths; 243 shoe paths
one set and 30/121 multi-candidate nodes. Efficiency gate fails, use
"urutan pertanyaan berbasis perolehan informasi"; sensitivity CSV/JSON and
compressed raw-session evidence. No app changes to Regret, no training.

A5 next: frozen V4 perturbation audit, preregistered
`research/v5/shap/PERTURBATION_PROTOCOL.md`. Fifty fictional pairs each
item / amount / negation / time, 50 faithfulness deletion comparisons.
No fit or locked-test access. Separate candidate V5 audit after G1/M2.

A5 V4-only SHAP perturbation complete: 50 new synthetic deletion pairs and
50 each item/amount/negation/time. Top linked φ deletion drop 6.5201 vs
random-other 1.3684, paired 5.1518 [4.3810,5.9225], 50/50. Item/amount
labels unchanged 50/50; negation 35/50 raw vs 50/50 draft changed,
time 45/50 changed; no model fit. Reproduce:
`python -m research.v5.shap.perturbation_v4 --output-dir /tmp/v4-shap`.
Candidate V5 perturbation still WAITING on G1/M2.

A5 structural V5 evaluation runtime pre-G1: `research/v5/src/runtime.py`
and `tests/test_v5_runtime.py`. Read contract `research/v5/shap/RUNTIME.md`.
Temporary candidate model/reference/runtime hashes tied to manifest; actual
HTTP draft path with real V4+U1/U2/U3 guards, exact V5 tie precedence
clarify>purchase>expense and exact candidate SHAP; FX/English bypass no
fabricated inference. Candidate fixture only, no learned weights or frozen
manifest. 10/10 runtime, 5/5 SHAP tests pass. Full suite 111 prior to extra
tie test: 110 pass/1 existing skip. V4 restoration tested before/after.
V4 perturbation CSV writer now LF for byte-identical clean-clone rerun.

A5 candidate audit harness pre-G1: `research/v5/shap/CANDIDATE_PROTOCOL.md`
and `audit_candidate.py` (requires valid frozen manifest). Uses the
preregistered 50 deletion + 200 pairs; actual local ASGI SHAP label parity,
model artifact bytes/hashes, warm CPU predictor nearest-rank p95
(10 excluded warmups, 250 timed requests; separate local HTTP latency).
Structural tests 12/12 pass. Temporary untrained fixture in-memory run
verified 660 HTTP invariants; no candidate metrics or results persisted.
Real CLI without frozen candidate exits 2 and creates no files. After
G1/M2 freeze run `python -m research.v5.shap.audit_candidate --output-dir /tmp/antive-v5-audit`
then independently verify and report actual results, never substitute V4
or fixture metrics.

A5 M2 development HTTP fold audit after G1:
`research/v5/shap/FOLD_PROTOCOL.md`, `audit_fold.py`,
`tests/test_v5_runtime_fold.py` (3 fabricated membership/checkpoint tests).
Requires exact G1 corpus/plan, A1 complete checkpoint, A3 calibration report
and .export.json + scaled files. B1 uses exact old V4 checkout separately;
no locked data, no fit, no persistent frozen-candidate manifest.
Completed B2/L1 outer_1 at integrated app source e0d38bc: each 300/300
actual raw+threshold parity vs calibrated OOF, 300/300 exact additive and
final HTTP SHAP. B2 HTTP F1 .732959 (false-expense 0/200), L1 .805388
(0/200). Threshold->V4 guard correct→wrong 20 (B2) /17 (L1), wrong→correct
3/0; preserve stage losses. Full per-case ID-only JSON + SHA marker under
`research/v5/shap/folds/{system}/outer_1.json`. Next B1/L2 and remaining
folds; same completion digest allows resume only exact input/code.

M2 outer_1 B1/L2 complete: frozen production B1 HTTP F1 .746753,
false-expense 0/200, 295/300 SHAP labels match (5 historical T9 mismatches,
300/300 additive). L2 HTTP F1 .791814, 0/200, 300/300 OOF/raw/threshold
parity and SHAP additivity/final-label parity. First-fold differences
versus B1 are descriptive only. All rows/digests under folds/.
Next additional completed calibrations B2/L1 outer_2, B1 outer_2/3,
L2 outer_2..5. Remaining folds follow completion markers.

M2 HTTP batch: B1 fold2 .787414 false1/200, fold3 .794417 false0;
B2 fold2 .823743 false0; L1 fold2 .821361 false0. L2 all five completed:
F1 .791814/.818200/.810725/.815427/.772508, each false0/200, pooled
1500 rows F1 .802141, false0/1000; 1500/1500 exact and final SHAP parity
and no comparable OOF drift. B1 historical mismatches preserved.
A4 slice analysis and A6 independent verification have local paths.
Next B2/L1 fold3, B1 fold4, L3 fold1 and remaining marker-ready folds.

M2 next HTTP checkpoints: B1 fold4 F1 .789269 FE0/200 (297/300 old SHAP
labels match); B2 fold3 .772624 FE2/200; L1 fold3 .810915 FE0; L3 fold1
.805388 FE0. Candidate OOF and SHAP parity 300/300 each. Preserve B2
false-expense regression; no retuning here. B1/B2/L1 remaining folds and
L3 fold2 running. All L2 five already pushed.

All 25 actual HTTP development folds completed locally. Pooled N=1500
each: B1 F1 .772923 FE1/1000 cost .250000, B2 .782657 FE2 cost .242000,
L1 .815127 FE0 cost .202667, L2 .802141 FE0 cost .220667,
L3 .823661 FE2 cost .204667. Candidate 1500/1500 per system SHAP additive
and final label parity, zero comparable OOF drift. B1 1473/1500 old panels
match. Safety-first D06 ordering L1, L2, L3, B2, communicated to
coordinator (development only; not release). Pooled paired family-cluster
bootstrap vs B1 `aggregate_folds.py` running on 25 verified checkpoints;
next persist pooled report/digest and audit frozen candidate after G2.

Paired pooled HTTP development report complete (`folds/pooled_http.json` +
SHA marker; all 25 input report SHA hashes included). 5000 family-cluster
bootstrap draws, seed1216, 1500 rows/300 families:
B2-B1 F1 +.009734 CI[-.012766,.032556],
L1-B1 +.042205 CI[.024556,.061073],
L2-B1 +.029218 CI[.011082,.048127],
L3-B1 +.050739 CI[.032143,.070313].
Lower false-expense then cost then F1 selects L1 as proposed D06 winner.
A6 independently verifying all systems; explicit user confirmation needed
before final full-train OOF/fitting, no candidate freeze or locked input
until coordinator authorizes. All development reports kept including
negative B2/L3 false-expense and historical V4 SHAP label mismatch.

- A5 regression harness checkpoint: four pin-checked open sources old150,
  recovered466, U3 120 and new dev150 only. Same historical offline FX
  replay and actual HTTP V4 vs V5, per-set FE no increase and SHAP gate,
  detailed stage traces and paired CI, no locked input or fit. See
  research/v5/shap/REGRESSION_PROTOCOL.md; awaits A3 final export.

- A5 actual L1 C2 final development candidate open regression **FAIL**
  (exit1), exact V4 0 FE in each of four sets, V5 0/100 old150,
  2/311 recovered466, 0/80 U3, 2/100 new_dev150. All four errors raw
  expense surviving threshold and guards. Candidate 886/886 SHAP additive
  and final-label exact. Evidence research/v5/shap/final_l1/open_regression*
  with compressed exact report and summary; no locked/freeze. Retain
  negative result, don't tune gate. Benchmark separate.

- A5 L1 operational check exit0: 3,509,912 bytes, p95 warm predictor
  7.239076 ms (250 timed; 10 warmups), local HTTP p95 21.730269ms, 660/660
  exact SHAP max1.776e-15; deletion positive 46/50, all 200 stability
  pairs stored. Full source, hardware, results in research/v5/shap/final_l1/.
  This does not override L1 open FE gate fail. Coordinator D06 next L2
  fallback once only, same untuned regression/operational protocol.

- A5 last D06 fallback L2 C=.5 actual open regression **FAIL** (exit1):
  V4 zero FE each set; L2 old150 0/100, recovered466 1/311,
  U3 0/80, G1 dev150 2/100. Three raw expense false positives pass
  threshold and all guards. SHAP additive/final label exact 886/886.
  Full report and summary research/v5/shap/final_l2/open_regression*.
  No candidate qualified for release; no further fit/tuning; V4 stays.
  Coordinator may freeze one rejected artifact research-only for owner
  and Claude external locked evaluation, never as release approval.

- A5 L2 operational check exit0: 252,555 bytes, warm predictor p95
  24.875754ms (250 timed, 10 excluded warmups), local HTTP p95
  88.531485ms, max predictor 302.3485ms kept; shared-host timing.
  660/660 exact candidate SHAP max1.776e-15, deletion 45/50 positive
  mean Δ2.935924, 200 perturbation pairs. Full exact files at
  research/v5/shap/final_l2/. L2 remains release-rejected; no more fit,
  thresholds/guards unchanged, no locked access.

- A5 educational example actual L2 rejected research candidate:
  fictional sepatu flash sale Rp275 ribu, model score purchase .9605158,
  all threshold/guards/draft HTTP purchase, 72 active features, SHAP
  margin 3.5882275 additive error0, exact model/bg hashes; confirmation
  required, no transaction write. See final_l2/educational_example.json
  and .md; not performance evidence, no locked data or post-gate tuning.
