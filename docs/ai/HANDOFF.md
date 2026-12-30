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

## A3 checkpoint pra-training
EVAL_PROTOCOL.md dibuat (metrik, split, kalibrasi, cost, frozen runtime, FX dan aturan rilis); evaluator mulai dikerjakan. Belum training atau akses locked. Perintah setelah evaluator selesai: python -m research.v5.evaluate_locked --input <development.csv> --systems v4 --output <hasil.json>.

## A3 evaluator source checkpoint
Evaluator HTTP locked dan metrics/paired bootstrap ada. Jalankan `python -B -m unittest discover -s tests -p test_v5_eval.py -v`; 8/8 lulus (5.207 detik) dalam checkout terpisah dengan fixture sintetis 6 row termasuk FX/English, epoch 30 Des, V4 production detached. `python -B -m research.v5.evaluate_locked --input <file> --systems v4,v5 --output <result>` fail closed sebelum input bila V5 belum beku. Belum ada training, candidate, set terkunci, atau klaim hasil Locked. Hasil smoke bukan evaluasi model; A6/koordinator harus melakukan tes independen dari fresh clone. Langkah selanjutnya: kandidat mengimplementasi kontrak runtime dan manifest; setelah Gerbang 1 jalankan calibration/threshold dari development OOF saja.

Fresh public clone HEAD and ls-remote match evaluator source dc7f30e3cdc9abf728b7ede22143fc8ff7bd9e61; 8/8 PASS 16.079s, CLI output recorded at research/v5/src/eval_smoke_result.json (6 rows, HTTP 5/6 because historical FX stale, model-scored 4/4; synthetic smoke only). A6 independent review still pending.

A6 audit hardening: V5 and shared evaluator now execute from a clean detached candidate SHA; worker Python `-I`. Input captured once as bytes; SHA and parse use same snapshot. Added tests detached clone excludes untracked source and source file changed during real V4 ASGI still yields original digest/results; 11/11 PASS (10.846s) in local isolated checkout. No training/locked use. A6 independent rerun requested.

A3 independent archive audit at research/v5/src/eval_archive_audit.md: 11/11 hashes, fit/dev serialization byte-identical, labels/groups and unique 120 selection verified; no fit. Git confirms old intent examples precede first signals commit (actual author viewing/writing unknown). Calibration contract research/v5/src/eval_calibration_contract.md only design before G1; A1/A5 given OOF/manifest contract. Manifest now requires model_path/background_path distinct, both hashed/tracked model_bytes; + retained in safe intent_source code. 12/12 tests PASS 14.870s in isolated checkout. A6 recheck needed; no locked set or model training.

A3 pre-G1 pure calibration module + fabricated tests: `python -B -m unittest discover -s tests -p test_v5_calibration.py -v` 12/12 PASS 0.760s. Group memberships verified against plan id_family; exact tie clarify>purchase>expense approved/coordinated; T/threshold fit only inner OOF, outer metrics independent, paired CI seed1216, reliability/risk CSV and resume hash checks; final crossfit helper + scaled artifact/background rebind. All tests use invented logits and synthetic temp files only, no Antive corpus/classifier fit/locked data. Wait explicit G1 prior to actual OOF work.

G1 710dc60 explicitly approved; preflight from clean integrated 111f62d, corpus dd23e638…, protocol 49bc19df…, independently generated fold plan SHA5357b97d… and all group membership passes (no fit). Exporter now enforces runtime schema antive-id-v4.0, labels clarify/expense/purchase, means 0..1, rejects double scaling; 12/12 fabricated tests PASS 0.934s. Actual calibration starts from A1/A2 committed/raw checkpoint OOF only; next per-fold files will be results/calibration/<system>/outer_k.json and CSVs. No locked set or main change.

Post-G1 fold1 B2/L1/L2 calibrated from exact verified raw checkpoints and common plan 5357b97d… (L3 awaiting). Durable deterministic archives under results/calibration/checkpoints, byte-exact restore verified. `python -m research.v5.src.calibration_archive restore-all`; regenerate scaled files using `python -m research.v5.src.calibration_checkpoint --source <restored raw fold> --plan <plan> --system B2|L1|L2 --fold 1 --output-dir research/v5/results/calibration --artifact-dir <temp>`; raw artifact + calibration hashes reproduce scaled model/background. B2 threshold macro-F1.792601, L1.875571, L2.856822 vs raw .813381/.880568/.866823; each 0/200 false-expense at threshold. Outer NLL decreased B2 but rose L1/L2; no overclaim. A5 full HTTP independently underway. No locked set, no main. Continue each completed raw fold and aggregate after all five.

Additional calibrated fold archives: B2 fold2: raw 0.9012 -> threshold 0.9019, false-expense 12->1/200, NLL 0.3419->0.2395; L1 fold2: raw 0.9666 -> threshold 0.8893, false-expense 3->0/200, NLL 0.1353->0.1460; L2 fold2: raw 0.9169 -> threshold 0.8827, false-expense 3->0/200, NLL 0.2248->0.1883; L2 fold3: raw 0.8931 -> threshold 0.8663, false-expense 9->2/200, NLL 0.3020->0.2959; L2 fold4: raw 0.8673 -> threshold 0.8598, false-expense 8->3/200, NLL 0.3846->0.3685. Preserve all, including failures; no filtering. Reconstruct scaled weights on demand with calibration_checkpoint; A5 notified. Continue all remaining folds and pooled paired family CI.
