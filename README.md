# Antive

Antive membantu kamu **cek dampak belanja sebelum memutuskan**. Saldo yang cukup hari ini belum tentu berarti uangnya bebas dipakai: masih ada tagihan, setoran tabungan, dan kebutuhan sampai pemasukan berikutnya. Antive membandingkan pilihan itu; keputusan tetap di tangan kamu.

**[Coba Antive di browser](https://antive.vercel.app/)** · [Jalankan lokal](#jalankan-lokal) · [Dokumentasi AI dan evaluasi](docs/evaluasi-ai-antive.md)

## Cara mencoba

1. **Masuk atau coba tanpa akun.** Halaman pertama menawarkan **Masuk dengan Google** dan **Coba tanpa akun**. Tombol Google baru aktif setelah [database online](docs/database.md) dipasang. Setelah itu isi anggaran singkat: pemasukan mingguan atau bulanan, tanggal masuk berikutnya, saldo, dan batas belanja keinginan. Nama panggilan opsional.
2. **Lihat Beranda.** Periksa ruang belanja, tanggal pemasukan berikutnya, tagihan, dan setoran yang perlu disisihkan. Tambahkan tagihan dan tujuan tabungan, atau perbarui saldo, lewat **Profil**. Antive memakai tanggal hari ini: pemasukan, tagihan, dan setoran dihitung otomatis saat tanggalnya lewat.
3. **Buka Cek.** Coba ketik “Mau beli sepatu Rp275 ribu, bayar tunai”, atau isi formulir manual. Periksa barang, harga, dan apakah uangnya sudah keluar. Untuk cicilan, konfirmasi pembayaran per bulan, tenor, jatuh tempo pertama, dan biaya awal. Jika belum diketahui, jangan isi Rp0.
4. **Bandingkan Hasil.** Lihat dampak bayar tunai sekarang, menunggu pemasukan berikutnya, dan mencicil bila rinciannya lengkap. Periksa selisih anggaran dan tagihan atau target tabungan yang terdampak. Kartu refleksi menyertakan rujukan; kartu itu tidak menentukan apakah kamu boleh membeli.
5. **Putuskan atau beri jeda.** Simpan pilihan beli, tunda, atau tidak jadi. Buka kembali rencana di **Ditunda** dan cek keputusan atau pengeluaran yang dicatat di **Riwayat**. Antive tidak membeli barang, mengakses rekening, atau memindahkan uang.

Angka boleh dibulatkan. Jangan masukkan PIN, OTP, nomor rekening, nomor kartu, atau kata sandi. Bahasa antarmuka Indonesia/Inggris dan tema terang/gelap bisa diubah di **Pengaturan aplikasi**.

## Situs publik dan instalasi lokal

Halamannya sama di [Vercel](https://antive.vercel.app/) dan di lokal:

- **Penyimpanan:** anggaran, keputusan, pengeluaran, dan preferensi tersimpan di browser. Jika [database online](docs/database.md) aktif dan pengguna masuk dengan Google, data itu juga disimpan di akunnya dan bisa dibuka di perangkat lain. Tanpa akun, menghapus data situs menghapus semuanya.
- **Perhitungan:** saldo, ruang belanja, dan dampak pembelian dihitung di browser. Teks belanja, foto struk, dan pertanyaan panduan dikirim ke API untuk dibaca, jadi aplikasi tidak sepenuhnya offline.
- **Versi lokal** menambahkan artefak model yang tidak ada di Git, bila tersedia. API-nya masih punya profil fiktif dan SQLite (`data/antive.sqlite3`) untuk pengujian; halaman aplikasi tidak memakainya.

## Cara kerja

- **Antarmuka:** HTML, CSS, dan JavaScript di [`design/antive-v2/`](design/antive-v2/README.md). [`shell.js`](design/antive-v2/shell.js) menyimpan data dan menghubungkan halaman ke API; [`local-budget.js`](design/antive-v2/local-budget.js) menghitung anggaran di browser, dengan hasil yang diuji sama dengan mesin Python.
- **API dan anggaran:** [FastAPI](backend/README.md) melayani halaman dan API pada origin yang sama. [`antive/budget.py`](antive/budget.py) menghitung rupiah dan jadwal secara deterministik. Ruang belanja dibatasi oleh sisa batas fleksibel dan saldo setelah menyisihkan tagihan atau setoran sebelum pemasukan berikutnya. Nilainya bukan prediksi ML atau skor impulsivitas.
- **Pembacaan teks:** [Parser](antive/parser.py) dan [adaptor AI](antive/ai/drafts.py) menyiapkan draf yang bisa dikoreksi. Tanpa bobot V4, jalur bahasa Indonesia tetap bisa menyarankan isian berdasarkan aturan, tetapi meminta konfirmasi maksud. Jalur Inggris memakai aturan tersendiri untuk kalimat yang didukung. Draf tidak mencatat transaksi.
- **Retrieval dan panduan:** [Korpus terkurasi](antive/ai/rag/evidence.json) dan [retrieval lokal](antive/ai/rag/antive_guidance.py) tersedia dalam repo. Aplikasi menggunakan kartu/templat bersitasi, bukan jawaban generatif dalam alur standar. Peluncur Vercel dan lokal tidak membutuhkan API key atau layanan LLM pihak ketiga.

### Status model

Implementasi dan eksperimen adalah hal yang berbeda. **Bobot intent V4, latar SHAP, dan model risiko portabel tidak ikut clone Git biasa.** V4 dan SHAP linear membutuhkan artefak yang sesuai; SHAP menjelaskan kontribusi terhadap skor model intent, bukan motif seseorang atau kemampuan membayar. XGBoost + TreeSHAP adalah eksperimen dengan skenario fiktif dan tidak memberi skor risiko personal di aplikasi. Benchmark survei PayLater adalah studi terpisah dengan target per responden, bukan label impulsivitas transaksi. Untuk metode, hasil uji, dan keterbatasan, lihat [evaluasi AI](docs/evaluasi-ai-antive.md) dan [dokumen pelatihan (Word)](docs/Antive_Dokumentasi_Pelatihan_dan_Evaluasi.docx).

## Jalankan lokal

Gunakan **Python 3.13**, sesuai [versi proyek](.python-version). Jalankan dari root repo. Contoh PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv\Scripts\python.exe -m uvicorn antive.ai.local:app --host 127.0.0.1 --port 8000
```

Di macOS/Linux gunakan `.venv/bin/python` sebagai ganti `.\.venv\Scripts\python.exe`. Buka [aplikasi](http://127.0.0.1:8000/) atau [dokumen API interaktif](http://127.0.0.1:8000/docs). Untuk pengujian tanpa menyimpan ke disk, jalankan `$env:ANTIVE_DB = ':memory:'` di PowerShell sebelum memulai server. Hentikan server dengan **Ctrl+C**. Untuk mencoba lewat Wi-Fi yang sama, lihat [panduan ponsel](design/antive-v2/README.md#use-it-on-a-phone) dan [`run-phone.ps1`](run-phone.ps1).

### Uji dari root repo

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Tes parity perhitungan browser membutuhkan Node.js; tes model beku dilewati bila artefaknya belum tersedia. Untuk pengujian onboarding di Chromium, lihat petunjuk di [`tests/browser_onboarding.py`](tests/browser_onboarding.py). Jika hanya ingin meniru mode publik di lokal, gunakan target Uvicorn `app:app` alih-alih `antive.ai.local:app`. `GET /health` menunjukkan `profile_mode: browser_demo` untuk target publik atau `writable` untuk target lokal.

### Deploy preview Vercel

Pilih preset **FastAPI** dan **Root Directory** di root repo, bukan `design/antive-v2`. Entrypoint-nya [`app.py`](app.py). Setelah deploy, periksa `GET /health`, pilih **Coba tanpa akun**, dan jalankan satu cek belanja fiktif. Jangan menggunakan SQLite lokal untuk penyimpanan pengguna di Vercel.

## Baca lebih lanjut

- [Kebutuhan produk](docs/PRD.md) dan [proposal pengembangan](docs/proposal-pengembangan-antive.md). Proposal memuat rencana, bukan daftar fitur yang otomatis sudah rilis.
- [Panduan backend/API](backend/README.md), [panduan antarmuka dan aset model](design/antive-v2/README.md#local-ai-artifacts), serta [protokol pilot](research/pilot.md).
- [Evaluasi AI](docs/evaluasi-ai-antive.md), [data intent historis](research/intent-examples.csv), [skrip latih intent historis](research/train_intent.py), [evaluasi panduan](research/guidance-results.json), dan [benchmark survei PayLater](research/xgboost/survey-results.json). Skrip historis itu tidak menghasilkan bobot V4.
