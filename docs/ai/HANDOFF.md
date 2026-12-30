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


### A5 checkpoint — V4c evaluator ready
Six synthetic unit tests passed; three-system actual offline HTTP smoke (six rows each) 5/6 across V4, exact c359c315 PR, local synthetic same-weight V4c injection; all scored SHAP 4/4; annotation-only item 3/4 vs 4/4. OOF cached native/accept/clarify and direct threshold .45/.80 parity 6/6. Dev evaluator receipt locks per E0–E3 and private E0 cache; no human_val used to date. Next: E0 one-shot using pinned protocol 42975a... and private exact val split, four open regressions, aggregate only. Runbook research/v4c/EVALUATION.md.


### A5 E0 — one-shot development validation COMPLETE
Protocol 42975a13..., evaluator f40791d4..., v4fix c359c315. Five set /api/parse checks succeeded exit 0. human_val 44/60, F1 .723563, expense recall 9/18=.50, FE2/42, SHAP60/60, predictor p95 56.117ms on shared CPU (do not rerun or treat as candidate acceptance). Old150 F1 .880020 FE0/100, recovered466 .893865 FE0/311, U3 120 .983332 FE0/80, new150 .746394 FE0/100. Aggregate SHA 0d7e1996...; receipt.started + completed saved. E0 private cache 0600 excluded from repository; A5 alone can reuse it for E1–E3 paired CIs, never rerun E0 human_val. No raw CSV, row IDs or per-row results pushed. Next wait E1/E2 trained artifacts and protocol OOF grouped manifests.

### A5 E0 held-new selection checkpoint
New standalone E0 full-HTTP evaluator pinned to the prefit selection plan hash e6d4bbbb..., training-only source hashes. Aggregate and private labels only; no human_val. Next invoke exact c359c315 on 707 new rows, 240 families. No training data or private row diagnostics committed.

### A5 E0 held-new selection COMPLETE
Actual HTTP 707 rows/240 families, 574 correct, macro F1 .8172593, FE6/473, expense recall .7435897; 696/696 scored SHAP additive + final label. Aggregate SHA 7b081401..., private row table SHA 1eab1dec..., owner-only. No human_val access. Private OOF wrapper supports exact local-only fold commits, reuses cached E0 labels and private training-root; synthetic 6-case replay parity verified. Next E1/E2 held-fold HTTP and native threshold parity; only aggregate receipts pushed.

### A5 E1 — five-fold OOF and one-shot validation COMPLETE (release rejected)
707 held-new / 240 families, E1 F1 .8402145292 vs E0 .8172592957, FE6/473 equal, expense recall .747863; 696/696 SHAP. E1 full-fit one-shot human_val 44/60 F1 .724691 vs E0 .723563, expense recall .50 unchanged, FE3/42 > E0 2 (FAIL); open new150 FE1>0 (FAIL), 3 other old sets FE0. All SHAP additive/final, p95 max14.64ms; no rerun. Aggregate SHA1766b11e..., exact local eval candidate cfb637c... and manifest7329d575..., no model/row/cache in this commit. Git bundle exact 6 refs against public c359c315 verified 8,255,662 bytes, SHA dd5ff5a5...; private encrypted retention, public recipe/hash only. Next E2 fit + held fold OOF; E3 selection solely OOF. Keep validation cache private.

### A5 FINAL E0–E3 — strict gates reject all V4c candidates
E2 OOF 707/240 F1 .8400063 FE6/473 equal E0; full val44/60 F1 .724691, expense9/18 unchanged, FE3/42>2 FAIL, all old sets FE0. E2 dev SHA440d2430..., actual full candidate2d9e8dc9..., evaluator manifest e561e587..., p95 max10.04ms; A3 selector ~3s launch overlap documented, no rerun. E3 parent E1 chosen exclusively OOF thresholds .60 expense/.50 purchase; direct actual HTTP707/707 parity (SHA1c092a53...). E3 full val46/60 F1 .75465587 vs E0 .723563 (delta .031093 CI[-.016686,.093978]), expense9/18 unchanged, FE3/42>2 FAIL; new150 FE1>0 FAIL. All scored SHAP946/946, max p95 16.896ms, model/bg4.597MB. E3 aggregate SHAe6f2b54f..., exact candidate5b1a848c..., manifest8b814713.... E0/E1/E2/E3 one-shot receipts archived; no repeated val, no fifth experiment, no fresh locked test or candidate freeze for release. V4 remains production; V4fix PR owner approval. E1/E2/E3 exact local runtime bundle hashes + reconstruct records published, source-only recipe verified exact commit/tree for each full candidate; encrypted private bundles/cache outside Git, no raw or row diagnostics. Public summary research/v4c/results/evaluation_summary.json.
