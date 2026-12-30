# Antive ML-V5 — antrean (koordinator saja)

Status: WAITING/READY/RUNNING/REVIEW/DONE/BLOCKED. Setiap tugas satu pemilik, setiap push handoff perbarui; branch agent terpisah. Gerbang 1 M0+M1 wajib sebelum fit; Gerbang 2 kandidat beku + verifikasi A6. Set uji terkunci tidak boleh dibaca. Semua angka bersumber dari repo atau ditandai belum terverifikasi.

| ID | Tugas | Bergantung pada | Status | Agent | Mulai WIB | Percobaan | File milik | Syarat selesai | Bukti |
|---|---|---|---|---|---|---|---|---|---|
| M0.1 | Inventaris artefak V4, sejarah, model card, asal data | - | DONE | A1 | 17.26 | 1 | docs/ai/MODEL_CARD_V4.md, TRAINING_HISTORY.md; research/v5/wip/archive/ | 11 hashes A3, original runtime/CLI, root historical replay --check PASS | e960264 |
| M1.1 | Panduan label, korpus sintetis ≥1500/300 keluarga, pemeriksaan duplikat | - | DONE | A2 | 17.26 | 1 | docs/ai/LABEL_GUIDE.md, DATA_CARD.md; research/v5/data/, src/data* | Root clean clone data_build --check PASS; A6 final review pass | caac0de + 2730902 |
| M1.2 | Protokol dan evaluator HTTP terkunci | - | DONE | A3 | 17.26 | 1 | docs/ai/EVAL_PROTOCOL.md; research/v5/evaluate_locked.py, src/eval*, tests/test_v5_eval* | A6 11/11, exact detached commit, hash input snapshot, fail closed | de91ea9 |
| M3.1 | Set slot 150+, regresi dan perbaikan ekstraksi T10 | - | DONE | A4 | 17.26 | 1 | antive/ai/currency_fx.py, extract.py, drafts.py, english_drafts.py, tests/test_v5_slots*, research/v5/slots/ | Root 8/8 targeted, A4 combined 120 Python+22 JS; exact slot/305 SHAP | 19f7ef6 |
| M3.2 | Konsistensi panel SHAP dan desain simulasi Regret Lab | - | DONE | A5 | 17.26 | 1 | antive/ai/explain/contrast.py; tests/test_v5_shap*, research/v5/shap/, regret/ | 144/144 panel tersedia sama; 6 FX bypass, test 5/5 root | 9a7a540 |
| M0.2 | Audit awal independen T1–T10 dan baseline | - | DONE | A6 | 17.26 | 1 | research/v5/audit/ | Root replay stages/150 rows/Regret metrics sama | a3165e4 |
| M1.3 | Review 100 baris, family overlap, near dup, hash, clean clone evaluator | M1.1,M1.2 | DONE | A6 | 17.42 | 1 | research/v5/audit/ | 98/100 blind→100/100 same sample after correction, exact all-pairs, 12/12 evaluator | 2730902 |
| M0.3 | Finalisasi DATA_CARD asal V4, status klaim lama, keputusan | M0.1,M0.2 | DONE | Koordinator | 17.43 | 1 | docs/ai/CLAIMS.csv, DECISIONS.md, INDEX.md | AUDIT_T1_T10, DATA_CARD, MODEL_CARD, history, claims | 90c3222+caac0de |
| G1 | Gerbang 1 | M0.1,M0.2,M0.3,M1.1,M1.2,M1.3 | DONE | Koordinator | 17.47 | 1 | docs/ai/HANDOFF.md | PASS, corpus/protocol locked; review evidence included | GATE1_QA.md |
| M2.1 | B0/B1/B2/L1, nested family folds dan checkpoints | G1 | DONE | A1 | 17.48 | 1 | research/v5/src/train*, configs/, results/baselines/ | 20/20 primary raw folds, A6 exact restores and pooled metrics | 5b6495fb |
| M2.2 | L2/L3, ablasi dua arah, kurva belajar | G1,core M2.1 | DONE | A2/A1/A4 | 17.48 | 1 | research/v5/src/ablation*, results/ablation/, figures/ (disjoint systems) | 75/75 remote; A1+ A6 independent CI exact | b7f6f22 |
| M2.3 | Kalibrasi OOF, threshold biaya, risiko/cakupan | G1,raw fold | DONE | A3 | 17.48 | 1 | research/v5/src/calibration*, results/calibration/ | 20/20 archived, independent all 4 pooled CI | 00f5183e |
| M3.3 | Analisis slice, SHAP kesetiaan/kestabilan | M3.1,M3.2,G1,M2.1 | WAITING | A4/A5 | - | 1 | research/v5/slots/, shap/ | 50 pairs/jenis, max salah isi 3%, harga/tenor target | - |
| M4.1 | Regret Lab empat strategi dan sensitivitas | M3.2 | DONE | A5 | 17.26 | 1 | research/v5/regret/ | Root replay 4 hashes identik; klaim efisiensi gagal, dicatat | 9a7a540 |
| M4.2 | OCR deskew, fixture fiktif, generator + evaluator | M0.2 | DONE | A6 | 17.35 | 1 | antive/ocr.py, backend/receipts.py bila perlu, research/v5/ocr/, tests/test_v5_ocr*, design/antive-v2/ocr/demo/ | 40/40 all 7 angles new synthetic, 0 wrong; root raw recompute/API 3/3 +403 no consent | 5744983 |
| M4.3 | Protokol studi impulsivitas (dokumen saja) | - | DONE | Koordinator | 17.30 | 1 | docs/ai/IMPULSIVITY_STUDY_PROTOCOL.md | A6 independen: n=293.154→294; 368/group; consent, target, split | 573f87c |
| M5.1 | Model candidate & evidence, freeze, clean clone | M2.1,M2.2,M2.3,M3.3,M4.1,M4.2,M4.3 | RUNNING | Koordinator/A6 | 18.15 | 1 | docs/ai/MODEL_CARD_V5.md, RESULTS.md, ERROR_ANALYSIS.md, LIMITATIONS.md; research/v5/README.md | Gate2; artifact <10MB, p95 <50ms CPU, all tests, hashes, claims | - |
| M5.2 | Claude locked evaluation, keputusan rilis | M5.1 | WAITING | Claude/pemilik | - | 1 | docs/ai/RESULTS.md, CLAIMS.csv | SHA kandidat immutable, 120 kasus, 0/80 false expense, paired CI, recalls; no retuning | - |
