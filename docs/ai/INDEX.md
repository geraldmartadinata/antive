# Paket bukti AI Antive

- [HANDOFF](HANDOFF.md): status, perintah, batas.
- [QUEUE](QUEUE.md): status pekerjaan dan pemilik.
- [DECISIONS](DECISIONS.md): keputusan dan sumber primer.
- [CLAIMS](CLAIMS.csv): daftar angka laporan lama, catatan status; ledger bukti; tidak mengesahkan klaim historis tanpa data. Angka historis tanpa artefak masih `TIDAK DAPAT DIREPRODUKSI sementara`; dipertahankan sebagai keterbatasan sampai bukti ditemukan.
- [IMPULSIVITY_STUDY_PROTOCOL](IMPULSIVITY_STUDY_PROTOCOL.md): desain studi, tidak dijalankan.
- [MODEL_CARD_V4](MODEL_CARD_V4.md), [TRAINING_HISTORY](TRAINING_HISTORY.md), [DATA_CARD](DATA_CARD.md), [LABEL_GUIDE](LABEL_GUIDE.md), [EVAL_PROTOCOL](EVAL_PROTOCOL.md) tersedia dan terkunci G1. [AUDIT_T1_T10](AUDIT_T1_T10.md) dan [GATE1_QA](../../research/v5/audit/GATE1_QA.md) menjelaskan bukti. [MODEL_CARD_V5](MODEL_CARD_V5.md), [RESULTS](RESULTS.md), [ERROR_ANALYSIS](ERROR_ANALYSIS.md), [LIMITATIONS](LIMITATIONS.md) selesai untuk evidence development dan final rejection; [manifest frozen research-only](../../research/v5/configs/frozen_candidate.json), [reproduction](../../research/v5/README.md). Locked result pending owner/Claude.
- [Baseline historis](../ai-handoff.md): referensi sebelum branch ml-v5.
- Production tetap V4; tidak ada data uji terkunci di repo. Angka laporan bukan semua bukti independen.

- Freeze research-only immutable SHA [`a8e31058`](https://github.com/geraldmartadinata/antive/commit/a8e31058d46e6037a48500130e80051fa8a37393), [strict replay](../../research/v5/audit/REPRODUCTION_FINAL.json), [synthetic frozen smoke](../../research/v5/audit/FROZEN_SYNTHETIC_SMOKE.json), [frozen suite](../../research/v5/audit/FROZEN_SUITE_REVIEW.json). Release already rejected; only owner locked result outstanding.
