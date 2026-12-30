# A1 handoff — pemulihan dan provenance
- Baseline 0dce08a; branch A1 sahaja. Main tidak diubah.
- Fit asli 4089 + dev 466 + 9 file training/hasil historis dipush, hash sumber ada di RECOVERY.md. Model card V4 dan TRAINING_HISTORY memuat status T1, data/fit, grid dan ketidakpastian.
- TERVERIFIKASI: perhitungan ulang dari prediksi dev 428/466 macro-F1 0.91932874; normalized string overlap 0, literal group overlap 0; contoh inferensi + SHAP cocok. Ini bukan training ulang atau benchmark independen.
- Belum ditemukan: 72 uji lama, V4b 240/bobot/latar, skrip OCR 40×5; catatan sumber masing-masing ditandai. OCR 48 lama berbeda metode.
- Langkah berikut: tambahkan kode/runtime pendamping historis dan fixture regresi terverifikasi yang aman; setelah G1, replay evaluator dan audit dari clone bersih. Jangan train sebelum G1.
