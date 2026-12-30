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

## Pemulihan akhir M0.1

- `v4/training/`: 11 file asli dari Antive_ID_Lab.zip; `v4/antive_intent/`: runtime kandidat dan bobot V3 asli (2.603.818 byte, SHA a73048f4f1a5c48f173842a0e6038d363a7c662a2af962c18512559698c7fd26). Runtime V4 identik model publik; money/amounts salinan archive, tidak mengubah production. `v4/ORIGINAL_README.md` catatan kandidat asli; `v4/tests/` tes lama.
- `replay/` menyediakan tata letak evaluator `research.evaluate_parse_v4 --handoff research/v5/wip/archive/replay --output /tmp/v4-replay.json --check`; U3 120 (40 per kelas) SHA c3e6992...; dev 466 SHA 1ccdc1d9...; keduanya **regresi yang sudah dibuka**, bukan set V5 terkunci.
- 97 skenario XGBoost lama di `xgboost/` (41 spontan/56 dipertimbangkan), authoring sintetis tertulis di dokumentasi asli, SHA e86d73bd...; hasil/parameter, kode, dua bobot ditemukan dan diarsipkan sebagai eksperimen **nonproduksi**. Tidak melatih ulang.
- A3 audit independen: 11 hash tepat; normalized/group overlap 0; 6 fits ×20 threshold =120 kombinasi; objective terpilih 0.953768. Data dev tuning, bukan holdout.
- Pencarian artefak T1: Git branch dan `git log --all --name-only` (scan exit Git=0, grep=1 tidak ada path cocok), Library judul Antive/V4/fit, pencarian riwayat DM V4b/4.089/72, 7 arsip historis diperiksa. **72 uji lama (termasuk label harga/tenor), tambahan 240 V4b, bobot/latar V4b, skrip + fixture OCR rotasi 40×5: TIDAK DITEMUKAN dalam scope ini**, tidak membuktikan tak ada di simpanan orang lain. Catatan V4b hash source di docs/evaluasi-ai-antive.md. OCR terpisah 48 fixture Tesseract.js ditemukan (Antive_OCR_Nama_Struk_Riset.zip SHA e8b89d31e5ca51ba03617842aa94429633e5d48922d2e5df0c6be674425fa74c), bukan eksperimen rotasi laporan. V3 archive SHA cfedf1e3728387eb9308f6a50bd73f0a45ac4ae44371a9192203b77eaa485227 cocok sumber V4; bukti V3 divalidasi pada metadata.
- Tidak ada email, telepon, kredensial atau struk pribadi dalam data baru yang dipublikasikan. Scan pola telepon pada JSON hasil model memberi 11 hit float pecahan, ditinjau bukan nomor. Arsip ZIP asli tetap privat. 

### Hash member tambahan (SHA-256)

| Path (relatif archive/) | Byte | SHA-256 |
|---|---:|---|
| replay/experiments/u3/blind3/intent.jsonl | 17519 | c3e6992d8e32898cd258166bff6d8ff4d37f3145a2b699fb970475a6b841f4c5 |
| replay/experiments/u3/blind3/protocol.md | 1403 | 41366a55af7ba3b8fd97ca21c2e0b08bbdf4232fa304d7b39c9513b759c6e3d2 |
| replay/experiments/u3/blind3/results.json | 70536 | c4c2f28c70ee45f761f4bf4b6520b4f0a16e8ed9cce6454b92da7b3c7be4cd81 |
| xgboost/scenarios.tsv | 7014 | e86d73bd9ae98d11c7e4989f924d864ad37e609cf842bacba438ab14f7836d30 |
| xgboost/train.py | 7674 | a172253faa593af723c7abe8afb4a670436754fa2f93a45af957db7bf89872bd |
| xgboost/evaluation.json | 43139 | 831b50f8b0ed53f9d67ade27009a8319efbd23312f7b6a897115a286b72e1c57 |
| xgboost/xgb_model.json | 14064 | e3d59d298bf99f4f2f4ee2bbd028666bf1e3b6a8a2f6b088f2194bb34788ed53 |
| xgboost/portable.json | 57183 | 22b74978988aeaa27aff22e4fd3a7268dee35c7c3f289b107786fc15ef07d471 |
| v4/antive_intent/money.py | 3881 | f9ba43a51e5ce6d9e1c692c9fe24f8900c790871847b52507a4b5304e3c4d11f |
| v4/antive_intent/v3/amounts.py | 7169 | 6ae2e685e86416205f656d9df18043a9338e5fb90d56dab7d84dd3d0ca1b1e48 |
| v4/ORIGINAL_README.md | 7670 | fa016f0788f41dcedb1780c0587f8173f4c81e5f2237c4168ff641657729ac6e |
| v4/SHA256_RUNTIME.txt | 819 | 00da86705b1ff017bd91a40b8aee9985bd565cced4e2e9d24976ad7e84826362 |
| v4/tests/legacy_regression.csv | 15968 | 1f39354c606a6c1a13075a4d6d91ac357d14200544939c73243a57ec6ecddc81 |
| v4/tests/test_candidate.py | 5172 | 003d4c5b6e4cf781f086935a03a755960fa89482fdb378f0495812a23d93655c |

Jangan menjalankan train.py historis sampai G1. Jalur sumber: `cd research/v5/wip/archive/v4`; `python -B -m unittest discover -s tests -p 'test_*.py'` untuk uji runtime tanpa training; setelah G1 `python -B training/train.py /tmp/v4-reproduced-new` memakai venv dengan requirements asli. Untuk replay HTTP gunakan perintah di atas dari root clone. Hasil akhir belum diuji ulang dari clone bersih dan harus diperiksa A6; angka historis tidak otomatis valid untuk V5.
