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
| M3.3 | Analisis slice, SHAP kesetiaan/kestabilan | M3.1,M3.2,G1,M2.1 | DONE | A4/A5 | 18.14 | 1 | research/v5/slots/, shap/ | 50 distinct errors manually reviewed, 50 pairs/jenis each candidate, all SHAP exact; safety fail documented | c903b8e +239878c |
| M4.1 | Regret Lab empat strategi dan sensitivitas | M3.2 | DONE | A5 | 17.26 | 1 | research/v5/regret/ | Root replay 4 hashes identik; klaim efisiensi gagal, dicatat | 9a7a540 |
| M4.2 | OCR deskew, fixture fiktif, generator + evaluator | M0.2 | DONE | A6 | 17.35 | 1 | antive/ocr.py, backend/receipts.py bila perlu, research/v5/ocr/, tests/test_v5_ocr*, design/antive-v2/ocr/demo/ | 40/40 all 7 angles new synthetic, 0 wrong; root raw recompute/API 3/3 +403 no consent | 5744983 |
| M4.3 | Protokol studi impulsivitas (dokumen saja) | - | DONE | Koordinator | 17.30 | 1 | docs/ai/IMPULSIVITY_STUDY_PROTOCOL.md | A6 independen: n=293.154→294; 368/group; consent, target, split | 573f87c |
| M5.1 | Model candidate & evidence, freeze, clean clone | M2.1,M2.2,M2.3,M3.3,M4.1,M4.2,M4.3 | DONE | Koordinator/A6 | 18.15 | 1 | docs/ai/MODEL_CARD_V5.md, RESULTS.md, ERROR_ANALYSIS.md, LIMITATIONS.md; research/v5/README.md | Research-only exact freeze a8e31058, strict43 PASS, smoke6 exit0, Python156 pass1 skip,Node22; release rejected | ba4080ca |
| M5.2 | Claude locked evaluation, keputusan rilis | M5.1 | DONE | Claude/pemilik + koordinator | 20.20 | 1 | docs/ai/RESULTS.md, CLAIMS.csv; research/v5/results/locked/hasil-uji-terkunci-agregat.json | Agregat owner_locked 120 diterima; 4 syarat mutu FAIL; holdout terpakai; keep V4 | freeze a8e31058; SHA input e98de262…; aggregate archived |

## V4c — E0–E3 maksimum, tanpa merge main

| ID | Tugas | Bergantung pada | Status | Agent | Mulai WIB | Percobaan | File milik | Syarat selesai | Bukti |
|---|---|---|---|---|---|---|---|---|---|
| V4F | Perbaikan V4 dan PR tanpa merge | M5.2 | DONE | A4 | 20.25 | 1 | branch v4-fixes | Bobot/ambang sama, FE tidak naik di 4 set, tes lengkap, PR | PR #8 c359c315; regression PASS; not merged |
| C0 | Data manusia split dan protokol | M5.2 | DONE | A2 | 20.25 | 1 | research/v4c/data; docs/ai/V4C_PROTOCOL.md | SHA, privasi, 60/60, sumber primer, pretrain protocol | 3496efd; final protocol 42975a13, explicit owner public CSV approval 20.46 |
| C1 | Korpus informal 600+ / 200+ keluarga | C0 | DONE | A2 | 20.25 | 1 | research/v4c/data | >=200/kelas, pola kontras, provenance, no leakage | fdb4c6b synthetic corpus 647, 239 families and independent audit |
| C2 | Runner E0/E1 dan OOF | C0 | DONE | A1 | 20.25 | 1 | research/v4c/src | Source/tests only until G-C0; no human_val | 2c6a539 baseline and runner PASS |
| C3 | Selektor E3 OOF | C0 | DONE | A3 | 20.25 | 1 | research/v4c/thresholds.py, select_e3.py | HTTP FE<=E0; recall lalu F1; tie deterministic | f697e172; grid441/441, direct707/707, A6 49d41309 |
| C4 | Evaluator, slot annotation & SHAP | C0 | DONE | A5 | 20.25 | 1 | research/v4c/evaluate_locked.py; eval source/tests | 60/20 locked, aggregate only, sole human_val scorer | f40791d synthetic unit and HTTP parity PASS |
| C5 | Audit independen | C0 | DONE | A6 | 20.25 | 1 | research/v4c/audit | Audit protokol, SHA, split dan nanti clean clone | 8b3adffa final restore 13 ZIP/39 members, 8/8 SHA, 20 matrices PASS |
| G-C0 | Bekukan protokol dan laporkan A–C + V4F | C0,C5,V4F | DONE | Koordinator | — | 0 | DECISIONS; HANDOFF | Commit hash protokol sebelum fit; PR & tabel terkirim | 2dddd0c protocol pinned, PR #8 and report delivered; raw integration separate |
| E0 | V4 asli + parser fix | G-C0,C4 | DONE | A1/A5 | 20.36 | 1 | research/v4c/results | Benchmark semua set, satu human_val eval | A1 no-fit, A5 aggregate/OOF, A6 audit323/323 |
| E1 | E0 + human_dev + korpus | E0,C1,C2 | DONE | A1/A5 | 20.43 | 1 | research/v4c/results | grouped OOF/refit; satu human_val eval | 9139adc + 75316ad, FE/recall gates FAIL |
| E2 | E1 + fitur informal | E1,V4F | DONE | A4/A5 | 20.54 | 1 | research/v4c/results | fitur umum, kontra dan test; satu human_val eval | d6794e5 + A5 final evidence; FE/recall FAIL |
| E3 | Ambang OOF kandidat terbaik | E1,E2,C3 | DONE | A3/A5 | 21.00 | 1 | research/v4c/results | pilih berdasarkan OOF; satu human_val eval | f697e172 + A5 aggregate e6f2b54f; no fit, FAIL |
| G-C1 | Freeze atau hentikan | E0,E1,E2,E3,C5 | DONE | Koordinator | — | 0 | docs/ai/MODEL_CARD_V4C.md; RESULTS; CLAIMS | Gates persis prompt; <=3 Jan 2027; no fifth experiment | all E1–E3 rejected; stop as preregistered |
| G-C2 | Ujian baru Claude (60) | G-C1 | DONE | Pemilik/Claude | — | 0 | agregat saja | hanya jika kandidat lulus; no main without owner | not applicable/no candidate; no locked test |
| C6 | Tes regresi parser saldo, waktu, kata ganti | D08, owner 20.46 | DONE | A4 | 20.46 | 1 | research/v4c/parser_fixes | Post-experiment patch, no protocol runtime changes, no PR #8 change | 6b5d167 patch and 886 paired regression PASS; separate |
