# Paket bukti AI Antive

- [HANDOFF](HANDOFF.md): status, perintah, batas.
- [QUEUE](QUEUE.md): status pekerjaan dan pemilik.
- [DECISIONS](DECISIONS.md): keputusan dan sumber primer.
- [CLAIMS](CLAIMS.csv): daftar angka laporan lama, catatan status; ledger bukti; tidak mengesahkan klaim historis tanpa data. Angka historis tanpa artefak masih `TIDAK DAPAT DIREPRODUKSI sementara`; dipertahankan sebagai keterbatasan sampai bukti ditemukan.
- [IMPULSIVITY_STUDY_PROTOCOL](IMPULSIVITY_STUDY_PROTOCOL.md): desain studi, tidak dijalankan.
- [MODEL_CARD_V4](MODEL_CARD_V4.md), [TRAINING_HISTORY](TRAINING_HISTORY.md), [DATA_CARD](DATA_CARD.md), [LABEL_GUIDE](LABEL_GUIDE.md), [EVAL_PROTOCOL](EVAL_PROTOCOL.md) tersedia dan terkunci G1. [AUDIT_T1_T10](AUDIT_T1_T10.md) dan [GATE1_QA](../../research/v5/audit/GATE1_QA.md) menjelaskan bukti. [MODEL_CARD_V5](MODEL_CARD_V5.md), [RESULTS](RESULTS.md), [ERROR_ANALYSIS](ERROR_ANALYSIS.md), [LIMITATIONS](LIMITATIONS.md) selesai untuk evidence development dan final rejection; [manifest frozen research-only](../../research/v5/configs/frozen_candidate.json), [reproduction](../../research/v5/README.md). [Agregat V5](../../research/v5/results/locked/hasil-uji-terkunci-agregat.json) dan [audit](../../research/v5/audit/LOCKED_AGGREGATE_REVIEW.md) selesai.
- [Baseline historis](../ai-handoff.md): referensi sebelum branch ml-v5.
- Production tetap V4; tidak ada data uji terkunci baru di repo. Bekas set V5 telah dikonsumsi dan hanya boleh menjadi data pengembangan V4c sesuai protokol. Angka laporan bukan semua bukti independen.

- Freeze research-only immutable SHA [`a8e31058`](https://github.com/geraldmartadinata/antive/commit/a8e31058d46e6037a48500130e80051fa8a37393), [strict replay](../../research/v5/audit/REPRODUCTION_FINAL.json), [synthetic frozen smoke](../../research/v5/audit/FROZEN_SYNTHETIC_SMOKE.json), [frozen suite](../../research/v5/audit/FROZEN_SUITE_REVIEW.json). V5 ditutup sebagai penelitian negatif; hasil resmi dari 120 kalimat uji yang ditulis manusia sudah tercatat. V4c menunggu protocol freeze sebelum eksperimen.

## V4c (E0–E3 selesai, semua kandidat ditolak)
- [Protokol](V4C_PROTOCOL.md) · [Model card V4c](MODEL_CARD_V4C.md) · [Data](../../research/v4c/data/DATA_CARD_V4C.md) · [Agregat semua eksperimen](../../research/v4c/results/evaluation_summary.json) · [Audit akhir](../../research/v4c/audit/E3_FINAL_REVIEW.md)
- [Rekonstruksi runtime](../../research/v4c/EVALUATION.md), [arsip E1](../../research/v4c/results/E1/safe_artifacts/README.md), [arsip E2](../../research/v4c/results/E2/safe_artifacts/README.md), [E3 selection/artefak](../../research/v4c/results/E3/README.md).
- [PR #8 V4-fixes](https://github.com/geraldmartadinata/antive/pull/8) owner merge only. [Patch parser terpisah](../../research/v4c/parser_fixes/README.md) bukan bagian eksperimen.
- [Final restore/reaggregation audit](../../research/v4c/audit/FINAL_RESTORE_REVIEW.md): 13 ZIP, 39 exact members, 8/8 aggregate hashes, 20 confusion matrices terverifikasi; tidak ada rerun human_val.
- [Analisis tahap recall pengeluaran human_val dari hasil tersimpan](../../research/v4c/audit/HUMAN_VAL_EXPENSE_STAGE.md) · [JSON agregat](../../research/v4c/audit/HUMAN_VAL_EXPENSE_STAGE.json). Tidak ada evaluasi ulang.

## OCR CORD-v2 (evaluasi eksternal baru, protokol terkunci)
- [Protokol dan gate](../../research/v5/ocr_cord/PROTOCOL.md) · [reproduksi](../../research/v5/ocr_cord/README.md) · [manifest dataset pin](../../research/v5/ocr_cord/dataset_manifest.json) · [audit skema validation-only](../../research/v5/ocr_cord/source_audit/validation_schema.json).
- Local freeze sebelum akses test `9f11a6b73c076a5101cb62a4d546292526d36e82`, parent exact main `176eb533`, SHA256 `6fc56d563382f5b1cd43c526c18b64d2b32428daba933ef439d11ade8389df5d`. Stage publik source-only; belum ada hasil OCR CORD dalam checkpoint ini. Dataset/struk/teks mentah tidak dipublikasikan. Benchmark sintetis lama 40×5 tetap belum dipulihkan.

- [CORD AMENDMENT_1](../../research/v5/ocr_cord_privacy_amendment/AMENDMENT_1.md) · [wrapper offline](../../research/v5/ocr_cord_privacy_amendment/run_offline.sh): owner-authorized privacy-only one-time fresh baseline; original protocol frozen. Exact local amendment `25a60ebf8061430ea05f934f3bec12bf640a215b`; document SHA256 `9f2638e5cc5f818c7b775086fcbd5636334a74485a20522699df9d4e6b5138c1`, wrapper SHA256 `00419611aef68d196d6a2484c643aded4ea4177cdd7837a89a709c28f06837f2`. Old partial folder tetap privat, no partial score; replacement 500 once, wajib parity semua 13 completed; interruption/mismatch STOP. Tidak ada hasil evaluasi CORD di checkpoint amendment ini.

- [Arsip usulan production telemetry](../../research/v5/ocr_telemetry/README.md) · [patch source](../../research/v5/ocr_telemetry/production_telemetry.patch) · [evidence](../../research/v5/ocr_telemetry/evidence.json) · [exact parity](../../research/v5/ocr_telemetry/exact-comparison.json) · [SHA256SUMS](../../research/v5/ocr_telemetry/SHA256SUMS). 280/280 seluruh field stabil fixture sintetis cocok, 112/113 Python (1 skip lama), Node22/22. Target exact main 176eb533, archive only, tidak diterapkan pada CORD runtime atau production. Tidak ada CORD data/test; butuh persetujuan pemilik sebelum merge/deploy.
