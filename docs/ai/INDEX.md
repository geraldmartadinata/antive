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
