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

## A2 data checkpoint
Label guide M1 dan data card WIP tersimpan. Riset grouped CV sudah dilakukan. Langkah berikut: susun keluarga dan corpus, pemisahan grup, audit exact/near duplicate, kemudian review independen A6. Tidak ada fit atau set terkunci.

A2 family source WIP: 371 total proposed authored family rows (3 phrasing variants each), will select balanced >100 families/class and construct typo/style variants, audit Jaccard and exact duplicates. Files synthetic; no V4 original material or locked data. Do not train.

## A2 M1.1 corpus candidate (review pending)
Sumber 371 keluarga, select 330; 1,650 baris, train 1,500/300 grup (500 per kelas), dev 150/30 (50 per kelas). Exact dan normalized duplicate 0; Jaccard mask 94 pasangan ≥0,8 semua satu family; 0 lintas family/split. Repro `python -m research.v5.src.data_build --check`. Corpus SHA-256 f9616b6d856625d022266464aeda0ec2d26b2ee0d7ba9f81d5d7821059c54069. A6 review `research/v5/data/label_review_sample.csv` (100 teks tanpa gold), compare ke `intent_corpus.csv`. Belum training atau akses set terkunci; G1 masih tertahan review independen dan protokol. A1 provenance terpisah. Lihat DATA_CARD.

A6 independent audit at bf52b77: 98/100, corrected E025-2/P066-1 and derivatives. Also fixed dev slice imbalance (previous FNV selection gave expense 50/50 ordinary payment); SHA256 ranked slice reps, 10 dev per label, all required slices represented. Re-generated 1,650 rows, train 1,500/300, dev 150/30, 94 same-family near pairs and 0 cross-family/split/exact dup. Revised SHA-256 dd23e638b6809d978b5cfb85a00129f8fd1bc29ce54024a8da05f806c894e878. Recheck A6 before G1; no fit.

A2 M2.2 prefitting scaffold: `research/v5/src/ablation.py`, `ablation_metrics.py`, `research/v5/results/ablation/PREFIT.md`. Shares A1 `run_fold`, 12 main variants (L2/L3, 10 block ablations), 3 reduced learning curves + L1 reuse. Structural toy bootstrap PASS, actual 300-family grouped plan PASS, missing gate rejected. NO model fitting until explicit G1 commit + hashes and merge into worktree. A6 corpus review signoff 100/100 after corrections from original 98/100; see A6 independent audit. Commands in PREFIT.md.
