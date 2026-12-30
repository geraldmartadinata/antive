# Handoff AI Antive — M5 selesai, V5 tidak dirilis

Tanggal: 2026-12-30. Branch penelitian: `ml-v5`. **V4 tetap production**. Jangan merge/push main, force push, deploy, mengubah model/threshold/guard frozen, atau mengulang evaluasi locked.

## Status terakhir

- M0–M4, M5.1 selesai. Gerbang 1: `710dc60a674f278e93ad538f01f9c7760bdea774`. Korpus 1.650 sintetis (1.500 train/150 dev; family-grouped), semua fold/checkpoint dan bukti audit ada di `research/v5/`. Audit 43/43 replay; 156 Python lulus, 1 skip bawaan; Node 22/22; synthetic OCR 280/280. Refit lengkap tidak diulang; replay arsip lengkap.
- M5.2 diterima sebagai **hasil penelitian negatif** (bukan kelayakan release). Claude/pemilik melaporkan locked set 120, 40 per label, dan input SHA-256 `e98de26214a1817079e6f065422c08365cf5f0fd8843505600493b136381e461`. Audit agregat 425/425 aritmetika cocok, tetapi input privat/CI bootstrap individu tidak diakses. V4 F1 .681833 (82/120), V5 L2 .625542 (77/120); FE V4 3/80, V5 2/80; recall expense 45%→30%; selisih F1 -.056291 CI95 [-.123667,.007103] dilaporkan Claude. Empat syarat locked gagal. L1/L2 sudah gagal open regression sebelum locked.
- Freeze penelitian **`a8e31058d46e6037a48500130e80051fa8a37393`**, manifest SHA256 `3a6e79dc509e69aa064e80521e93a944cc32b80d1e63fba0745c4f0e810360e7`. Model L2 252.555 byte, p95 predictor locked 4.303688ms pada CPU evaluator Claude, SHAP 120/120. Ini bukan bukti perbaikan akurasi atau latensi produksi. Seluruh 64 pin tetap identik.
- Main baseline `65cabdb553c9c162741453dcf3ae2f29c1e6fa25`. Tidak ada promosi model V5; **set terkunci sudah dikonsumsi dan tidak boleh menjadi holdout lagi**.
- Histori lengkap dipindahkan ke [WORKLOG.md](WORKLOG.md) tanpa membuang log. Ringkasan dan tautan: [INDEX.md](INDEX.md), [RESULTS.md](RESULTS.md), [QUEUE.md](QUEUE.md), [MODEL_CARD_V5.md](MODEL_CARD_V5.md), [LOCKED_AGGREGATE_REVIEW.md](../../research/v5/audit/LOCKED_AGGREGATE_REVIEW.md). Agregat pemilik/Claude di `research/v5/results/locked/hasil-uji-terkunci-agregat.json`.

## Cara melanjutkan

1. Verifikasi bukti arsip (tanpa fit/holdout): `python -B -m research.v5.audit.reproduce --output /tmp/antive-evidence-replay`.
2. Tes aplikasi: `python -m unittest discover -s tests -v` dan `node --test tests/test_impulse_reflection.cjs tests/test_receipt_ocr.cjs`.
3. V4-fixes (jika pemilik menyetujui): branch terpisah dari main dengan perubahan aplikasi yang diseleksi, model/ambang V4 identik, uji empat set regresi terbuka, PR tanpa merge. Hasil tambahan 85/120 dari laporan Claude hanya eksploratif; jangan gunakan ulang locked set.
4. V6 (jika pemilik menyetujui): proposal saja, tidak melatih. Butuh data bahasa manusia dan holdout baru yang dibuat orang lain. Keputusan desain/training selanjutnya melewati persetujuan terpisah.
5. Commit/push per tugas, maksimal 15 menit selama aktif; checkpoint per fold panjang. Catat bukti, SHA, kekurangan, dan perintah resume di HANDOFF; pindahkan histori ke WORKLOG. Tidak memublikasikan data pribadi, raw locked, struk asli, maupun kredensial.

**Tindak lanjut disetujui pemilik (20:24 WIB):** PR `v4-fixes` dari main (tanpa merge), V4c E0–E3 dengan protokol pra-pelatihan. A2 data/protokol, A4 PR, A5 evaluator; A1 runner, A3 threshold, A6 independent QA. Jangan gunakan hasil resmi V5 sebagai holdout kembali. Lihat QUEUE dan D08; tunggu protokol dipin sebelum train.


### A5 checkpoint — V4c evaluator
Implemented isolated V4 portable candidate runtime and aggregate-only evaluator, exact pinned V4/v4fix/candidate commits, locked 60/20-class shape and annotation-only slot metrics. Synthetic six-case HTTP smoke V4 and v4fix both 5/6; SHAP 4/4 scored rows each, item accuracy 3/4→4/4. No human_val read/evaluation. Next: one-shot dev suite and grouped OOF threshold replay; execute test suite from clean checkout. Resume `python -B -m research.v4c.evaluate_locked --help`.
