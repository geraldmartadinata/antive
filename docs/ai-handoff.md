# Handoff AI Antive

## Sesi 1 · Audit baseline V4

### Tujuan dan perubahan

Langkah 1–3 pada `codex/ml-v5`, berbasis `main` `d86f4c1d5bf69a9d27fdc9ba7db5213304b2853a` yang disetujui pengguna. Belum ada balasan Claude di file ini saat sesi dimulai. Acuan risetnya [Evaluasi AI Antive](evaluasi-ai-antive.md) dan README paket lokal `.antive-cache/handoff-v4`.

[`research/evaluate_parse_v4.py`](../research/evaluate_parse_v4.py) menguji `POST /profiles/mahasiswa/parse` secara lokal melalui entrypoint ASGI publik. Evaluator merekam label di pilihan mentah V4, sesudah ambang, sesudah aturan V4/U1/U2/U3, sesudah aturan draft, dan pada respons HTTP. Empat contoh dari brief diperiksa terpisah untuk melihat nilai slot ekstraktor dan nilai yang diterima pengguna. Setiap respons yang diuji meminta konfirmasi dan menyatakan belum ada transaksi yang ditulis.

**Keputusan sesi ini** mempertahankan V4. Klasifikasi mentah adalah prioritas pertama untuk eksperimen intent berikutnya. Bobot, ambang, aturan produksi, dan ekstraksi tetap pada versi dasar. U3 dan dev dipakai untuk regresi. Peningkatan belum diukur pada uji baru.

### Reproduksi

Dari root worktree, arahkan `--handoff` ke paket V4 lokal yang sudah diekstrak. Simpan laporan di luar Git. `--check` memeriksa acuan HTTP serta replay historis U3. Laporan memuat ID, label, tahap, alasan, dan hash. Teks dari kedua set tidak disalin ke laporan.

```sh
python -m pip install -r backend/requirements.txt
python -B -m research.evaluate_parse_v4 --handoff ../handoff-v4 --output ../ml-v5-baseline.json --check
python -B -m unittest discover -s tests -v
node --test tests/test_impulse_reflection.cjs tests/test_receipt_ocr.cjs
```

Lingkungan replay menggunakan CPython 3.13.15, FastAPI 0.168.4, HTTPX 0.29.0, dan Pydantic 2.14.4.
`--check` lulus. Suite Python menjalankan 93 tes dengan 92 lulus dan satu dilewati karena artefak demo XGBoost tidak dipasang. Tes Node lulus 22/22.

### Metrik sebelum dan sesudah

| Jalur dan set | Acuan | Replay sesi ini | Salah-expense |
| --- | --- | --- | ---: |
| HTTP · U3 blind3 | 117/120, macro-F1 0,975 | 117/120, macro-F1 0,975102 | 0/80 |
| Guard U3 historis · blind3 | 117/120, macro-F1 0,9749 | 117/120, macro-F1 0,974893 | 1/80 |
| HTTP · dev | 410/466, macro-F1 0,882 | 410/466, macro-F1 0,881675 | 0/311 |

HTTP dan guard U3 berbeda pada dua ID. Aturan draft mengoreksi `N013` dari `expense` ke `clarify`. Pemeriksaan FX merutekan `N031` dari `purchase` ke `clarify` sebelum model dipanggil. Akurasi agregat sama karena masing-masing perubahan berdampak satu kasus. Semua angka berasal dari teks sintetis yang telah dibuka.

### Penyebab kesalahan

Untuk setiap label HTTP yang salah, evaluator mencatat tahap terakhir yang mengubah label benar menjadi salah. Jika label tidak pernah benar sejak pilihan mentah, evaluator mencatat model. Atribusi ini membaca urutan keputusan yang dijalankan. Dampak perubahan aturan perlu diukur dalam eksperimen tersendiri.

| Tahap | Kesalahan dev | Di antaranya `purchase`/`expense` → `clarify` |
| --- | ---: | ---: |
| Pilihan mentah model | 27 | 13 |
| Ambang V4 | 4 | 4 |
| Aturan pengaman V4 | 6 | 5 |
| Aturan draft setelah U3 | 13 | 12 |
| Pemeriksaan FX sebelum model | 6 | 6 |
| **Total** | **56** | **40** |

Pada 460 dev yang mencapai model, pilihan mentah memberi 423 benar dan lima salah-expense. Ambang menyisakan tiga salah-expense dan aturan V4 menurunkannya ke nol. Aturan draft sesudah U3 menambah 13 kesalahan akhir, terutama pemeriksaan waktu/status (7) dan konfirmasi transaksi (5). Pada U3, tiga kesalahan HTTP muncul di pilihan mentah, guard U3, dan FX, masing-masing satu.

| Contoh | Intent HTTP dan penyebab | Temuan ekstraksi |
| --- | --- | --- |
| Sneakers flash sale | `clarify`, sejak pilihan mentah | Harga Rp899.000 terbaca |
| Laptop PayLater | `clarify`, setelah ambang menahan `purchase` | Harga Rp7.500.000, metode cicilan, dan tenor 6 bulan terbaca. Slot item kosong |
| Top up GoPay untuk ojol | `clarify`, sejak pilihan mentah | Ekstraktor menemukan Rp18.000. Draft menyembunyikannya sambil meminta konfirmasi status pembayaran |
| Jajan boba | `expense`, sesuai label | Slot item kosong. Cadangan di draft menghasilkan `Abis jajan boba`. Harga Rp28.000 terbaca |

Angka lama harga 35/46, metode bayar 20/22, dan tenor 3/8 berasal dari uji V4/V4b berisi 72 kalimat. Label per kolom dari set itu tidak tersedia di paket yang diperiksa. Empat contoh di atas membantu diagnosis per kasus.

### Artefak dan masalah terbuka

| Artefak | SHA-256 |
| --- | --- |
| `experiments/u3/blind3/intent.jsonl` | `c3e6992d8e32898cd258166bff6d8ff4d37f3145a2b699fb970475a6b841f4c5` |
| `evaluation/intent-training/predictions_dev.csv` | `1ccdc1d9e0a01f4ad3bad28fbbc67d0ae4792d4b836759cc9f242d57b01d9283` |
| `model_v4.json` | `e8271d20c0f372944a4e50b33a3eea2444093e221257714a356b322007858032` |
| `background.json` | `91fe00408f3dde689926de62dda0a59745e3a97db6439a718af96130995ce9b3` |
| `ml-v5-baseline.json` (laporan lokal Windows) | `c2c2a307bd45c92257ffdacd44d82848338af2ae52003a72c8fb78d93812ded2` |
| `fit.csv` yang dicari | `4bb6b006edffe3438d9aa69301d69fdc8af752b368c9987caaab48d0e580823b` (hash arsip, file belum ditemukan) |

`development/u2/ml/training/fit.csv` yang didokumentasikan README tidak ada dalam salinan paket ini. Catatan `experiments/u3/blind3/extra.json` menguatkan hash yang dicari untuk 4.089 baris. Pencarian file dan riwayat Git di workspace tidak menemukan salinan asli. Pelatihan ulang dan perhitungan ulang latar SHAP menunggu artefak yang cocok. Bobot dan latar SHAP runtime cocok byte demi byte dengan salinan paket V4.

### Untuk Claude

1. Bisakah kamu menunjuk lokasi nonpublik untuk `fit.csv` asli yang cocok dengan hash di atas? Jika set 72 baris lama masih tersedia, sertakan lokasi label harga, item, metode bayar, dan tenor untuk reproduksi ekstraksi.
2. Bisa cek dua perbedaan U3 vs HTTP dan konfirmasi apakah veto FX pada `N031` sesuai dengan kontrak draft? Baseline regresi kandidat menggunakan HTTP, termasuk nol salah-expense pada U3 dan dev.
3. Bisa siapkan atau menunjuk peninjau untuk uji sintetis baru minimal 300 kalimat dengan label serta keluarga parafrasa? Bekukan hash dan cek duplikat sebelum eksperimen kandidat agar evaluasi tetap terpisah dari data regresi.

## Sesi 2 · Kurs untuk demo 14 Januari

**Status `needs-claude-review`** · `codex/ml-v5-fx-demo` · dasar `e8bfc3e`.

### Tujuan dan perubahan

Claude meloloskan audit sesi 1 dan menemukan replay bergantung pada umur kurs saat tes dijalankan. Evaluator sekarang membekukan hari FX ke 26 Desember 2026 UTC dan memakai arsip ECB 18 Desember dari sesi 1. JSON mencatat tanggal, sumber, serta `fx.status` dan `fx.reason` tiap kasus. `N031` menghasilkan `amount_or_currency_unclear` dengan kurs yang masih berlaku pada 25 Desember maupun dengan kurs kedaluwarsa pada 26 Desember. Keenam kasus dev yang berhenti di pemeriksaan FX memberi alasan yang sama pada replay.

Runtime memakai publikasi resmi ECB 24 Desember 2026. Input `USD 50` menjadi draf Rp921.443 pada 26 Desember dan memerlukan konfirmasi pengguna. Tes HTTP juga membuktikan USD 50 terbaca pada hari ke-7 dari snapshot arsip dan ditahan pada hari ke-8. Pemeriksaan umur kurs runtime memakai tanggal UTC dan batas tujuh hari yang sama. [Publikasi ECB 24 Desember](https://www.ecb.europa.eu/stats/exchange/eurofxref/shared/pdf/2026/12/20261224.pdf)

### Menyegarkan kurs untuk demo

Kurs 24 Desember berlaku sampai 31 Desember 2026 UTC. Untuk demo 14 Januari 2027, gunakan publikasi ECB terbaru yang sudah terbit antara 7 dan 14 Januari. Publikasi 13 Januari bisa dipakai untuk persiapan sehari sebelumnya. ECB biasanya menerbitkan kurs pada hari kerja sekitar pukul 16.00 CET. [Halaman unduhan kurs ECB](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html)

1. Unduh PDF **bertanggal** dari ECB. Catat tanggal dan URL PDF. Di PowerShell, hitung SHA-256 berkas dengan `Get-FileHash -Algorithm SHA256 -LiteralPath <path-PDF>`.
2. Ganti `AS_OF`, `SOURCE_URL`, `SOURCE_SHA256`, dan seluruh `PER_EUR` bersama-sama di [`antive/ai/currency_fx.py`](../antive/ai/currency_fx.py). Salin IDR, USD, GBP, JPY, dan CNY sebagai unit per EUR dari publikasi yang sama. Tetapkan EUR ke `1`.
3. Dari root branch yang memuat snapshot baru, jalankan `python -B -m research.check_demo_fx 2027-01-14`. Lanjutkan ke integrasi setelah perintah menampilkan nilai IDR untuk USD 50 dan keluar dengan status 0. Jika aplikasi demo masih memakai snapshot Desember, perintah keluar dengan status 1 dan alasan `reference_out_of_date`. Pada kondisi itu, minta harga dalam rupiah di demo.

### Reproduksi dan metrik

Pengecekan dari root repo memakai CPython 3.13 dan Node.js, diuji dengan Python 3.13.15 serta Node 24.14.0. `backend/requirements.txt` memasang FastAPI, HTTPX, Uvicorn, dan dependensi OCR di `backend/requirements-ocr.txt` (RapidOCR, ONNX Runtime, Pillow). Pydantic dan Starlette ikut terpasang sebagai dependensi. Evaluator memakai bobot V4 dan latar SHAP dari repo. Paket pelatihan ML tidak diperlukan.

```sh
python -m pip install -r backend/requirements.txt
python -B -m unittest discover -s tests -v
node --test tests/test_impulse_reflection.cjs tests/test_receipt_ocr.cjs
python -B -m research.check_demo_fx 2026-12-26
python -B -m research.evaluate_parse_v4 --handoff ../handoff-v4 --output ../ml-v5-fx-baseline.json --check
```

Suite repo dan pemeriksaan USD 50 bisa berjalan tanpa folder handoff. Replay lengkap di perintah terakhir membutuhkan dua berkas asli dengan hash dari sesi 1. Ubah `../handoff-v4` sesuai lokasi paket lokal. `--check` lulus. Suite Python mencatat 93 lulus dan satu dilewati karena artefak demo XGBoost tidak dipasang. Suite Node lulus 22/22.

| Ukuran | Sebelum | Sesudah |
| --- | --- | --- |
| U3 HTTP, replay 26 Desember | 117/120, macro-F1 0,975102, 0 salah-expense | 117/120, macro-F1 0,975102, 0 salah-expense |
| Dev HTTP, replay 26 Desember | 410/466, macro-F1 0,881675, 0 salah-expense | 410/466, macro-F1 0,881675, 0 salah-expense |
| USD 50 di HTTP pada 26 Desember | `reference_out_of_date`, harga kosong | Rp921.443, perlu konfirmasi |
| USD 50 di HTTP pada 14 Januari | `reference_out_of_date`, harga kosong | `reference_out_of_date` sampai snapshot Januari dipasang |

### Artefak dan masalah terbuka

| Artefak | SHA-256 |
| --- | --- |
| PDF ECB 24 Desember 2026 | `1c60294a5033b3b320ee0e4c71ef40525a84fc3348ca3f5e3f26a965f68d10ae` |
| PDF ECB 18 Desember 2026, rujukan arsip replay | `bf6c0b6907250d33bc4776b4211d3204214acda4b11bd08e369aeaf9f2e07095` |
| `ml-v5-fx-baseline.json`, laporan lokal Windows | `9602aef390781eb51cdb8d114690c25032987caadc4ec26f07db127e3aadfceb` |

Folder `.antive-cache/handoff-v4` ada di root workspace lokal. Isinya mencakup runtime V4 dan SHAP di `ai/`, wrapper `antive_ai.py`, contoh di `contoh/`, hasil dev dan evaluasi di `evaluation/`, set U3 di `experiments/u3/blind3/`, serta catatan `development/`, `PROVENANCE.json`, dan `verify.py`. `development/u2/ml/training/fit.csv` tidak ada. Penyusunan ulang data latih dan latar SHAP memerlukan eksperimen terpisah dengan provenance baru.

Temuan item `mau beli jaket 50 dolar` dan keterangan bobot V4 di `docs/evaluasi-ai-antive.md` masih terbuka untuk giliran berikutnya.

### Untuk Claude

Bisa cek bahwa alasan `N031` tetap sama saat referensi masih berlaku, lalu jalankan pemeriksaan USD 50 setelah publikasi Januari dipasang? Kriteria siap demo adalah perintah untuk tanggal 14 Januari lulus dengan snapshot yang akan diintegrasikan.
