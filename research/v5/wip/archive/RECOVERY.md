# A1 — pemulihan arsip V4 (checkpoint)
Tanggal audit: 30 Desember 2026. Semua arsip berikut sudah ada sebelum V5; tidak satu pun dibangun ulang atau diubah. Bukti di bawah adalah hash SHA-256 atas byte member ZIP asli, dihitung dengan Python `zipfile` + `hashlib`. **T1: `fit.csv` bukan hilang.** Ditemukan di lima arsip model-generated berkas historis Antive yang terpisah. Ini tidak berarti pernah ada di Git; arsip asli sebelumnya berada di penyimpanan pribadi proyek. Jangan unggah ZIP asli atau laporan pribadi.

| Member historis | Ukuran byte | SHA-256 | Status |
|---|---:|---|---|
| fit.csv | 397508 | 4bb6b006edffe3438d9aa69301d69fdc8af752b368c9987caaab48d0e580823b | TERVERIFIKASI, 4089 |
| development.csv | 48091 | 3878e07b8118ebab69ded214bf361f8afa9bcc9cd333e11af8d44975a2b2e0d7 | TERVERIFIKASI, 466 |
| train.py | 7397 | bb92263cf1b99a60ec828461bb6284e8eea85d04c08d334f81372a6b953f9dbf | TERVERIFIKASI |
| requirements.txt | 82 | f2872d684d500097760266c5eb6598e21c65178b1afe15bf3443d4bc31f37c03 | TERVERIFIKASI |
| v3_train.csv | 376949 | 28e00a827fff91c0f4be85485848beb654d13e3bc491883817ce1329b2340472 | TERVERIFIKASI, 3891 |
| v3_dev.csv | 42154 | d11c70d94483d20631c1f6e8b353bcb314cb49412bd890ac0e0edad724c00398 | TERVERIFIKASI, 406 |
| extra_train.psv | 11243 | 7bcf691951f4559686e4b320200598add6bf4e0de19db036cd13c626b8e7c00d | TERVERIFIKASI |
| extra_dev.psv | 3075 | 1d932eb6741545fa328223eb2ed6053d55ffbb3b0b178d14954250e586a4d1d7 | TERVERIFIKASI |
| predictions_dev.csv | 59786 | 1ccdc1d9e0a01f4ad3bad28fbbc67d0ae4792d4b836759cc9f242d57b01d9283 | TERVERIFIKASI, 466 |
| dev_metrics.json | 7184 | 20fc7882d6ec0a89717ee27344276758da92ffe298fcf79dee42aac3de066048 | TERVERIFIKASI, arsip hasil historis |
| grid.csv | 9718 | eb5a98816824f66d439c46f5f1b7e520095d57e357fdd5d69ab244bcb4fd015e | TERVERIFIKASI |
| U3 intent.jsonl | 17519 | c3e6992d8e32898cd258166bff6d8ff4d37f3145a2b699fb970475a6b841f4c5 | TERVERIFIKASI, 120 lama/regresi (bukan set terkunci V5) |
| XGBoost 97 skenario, scenarios.tsv | 7014 | e86d73bd9ae98d11c7e4989f924d864ad37e609cf842bacba438ab14f7836d30 | Member ditemukan, jumlah akan dicek |
| model_v4.json | 2835853 | e8271d20c0f372944a4e50b33a3eea2444093e221257714a356b322007858032 | TERVERIFIKASI cocok Git |
| background.json | 657212 | 91fe00408f3dde689926de62dda0a59745e3a97db6439a718af96130995ce9b3 | TERVERIFIKASI, menyimpan n=4089 + fit_sha cocok |

Arsip `Antive_AI_Handoff.zip` SHA `15e586a538c5a935c88ba3af0510e2f23c5ba628324530c1827e0bd975d647d1`; sumber utama member `Antive_AI_Handoff/development/u2/ml/training/`, duplikat di `experiments/u3/ml/training/`. `Antive_ID_Lab.zip` SHA `fccea57d1611f11dd8ef0badbe9ca40fc235b1892c8a61f80f52031b4f9dc355` member `ml/candidate/training/` memiliki seluruh data di atas termasuk metrik dan grid. Tiga arsip lainnya juga memiliki fit dan dev identik: `Antive_Audit_U2.zip` (0ba84984309f90b18598157dee21d38f0f572664b96448e2e67ed90458ebff22), `Antive_Universal_ML_SHAP_Retrieval.zip` (34f8f50c7e8111974c88323718c78551a7e02ee85958ae83465c2a8192bb9914), `Antive_ML_U3_Addendum.zip` (0c06eeed308294d7fa064b7d11e2434c7c3e86a79c408336de9404bca5f34df7).

Pemeriksaan awal 5 tabel CSV: nol email/nomor HP/rangkaian digit 10+/format API key; kata rekening hanyalah kalimat skenario tanpa nomor. README kandidat menyatakan data fiktif, bukan ucapan responden. Kolom fit `id,group,source,label,text`, 487 nilai group, semua 4089 teks unik mentah; kelompok historis **tidak** otomatis memenuhi family split V5. Jangan gunakan pada pelatihan V5 sebelum relabel dan pemeriksaan kelompok. Exact model/prompt pengarang masih tidak diketahui. Artefak evaluasi 72 dan V4b 240 baris serta tes OCR masih dalam pencarian. Tidak ada training dijalankan sebelum Gerbang 1.
