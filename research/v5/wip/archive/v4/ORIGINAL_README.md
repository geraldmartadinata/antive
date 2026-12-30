# Antive Intent ID V4.0 | Kandidat lokal

**Untuk evaluasi terawasi, bukan otomatisasi keuangan atau peluncuran publik.** Pengguna tetap menentukan apakah ada uang yang keluar. Modul tidak menulis ke ledger, menilai kemampuan membeli, mendiagnosis impulsivitas, atau memutuskan kredit. Input manual tetap tersedia. Jangan memasukkan identitas, kredensial, nomor rekening, atau data transaksi nyata ke paket uji.

## Coba dari folder ini

Python 3.12 (runtime tanpa instalasi paket, tanpa unduhan). Dalam PowerShell:

```powershell
'{"text":"gue mau beli sepatu 2jt karena ikut tren"}' | python -B predict.py
'{"text":"tadi gue patungan 120rb bertiga"}' | python -B predict.py
'{"text":"tadi gue patungan 120rb bertiga"}' | python -B predict.py --baseline
python -B tests/test_candidate.py -v
```

Atau dari Python:

```python
from antive_intent import predict_intent, predict_v3
preview = predict_intent("gue baru bayar DP 2jt buat hp, sisanya nyicil 24 bulan")
assert preview['intent'] == 'expense' and preview['amount_idr'] is None
assert preview['requires_confirmation'] and not preview['transaction_written']
```

- `predict_intent(text)` mengembalikan **dict**, berbeda dengan fungsi V3 lama yang menghasilkan string. `predict_v3(text)` memakai bobot dan logika V3 asli untuk perbandingan label serta parser nominal lama. Pertanyaan UI diseragamkan di adapter, bukan salinan byte seluruh respons API. Batasi 500 karakter. Jalur JSONL membaca satu objek UTF-8 per baris (maksimum 4096 byte).
- `purchase`: niat membayar, termasuk mempertimbangkan barang, langganan, atau layanan. Evaluasi harga tunai dan syarat cicilan secara terpisah. `expense`: kandidat pembayaran pribadi yang sudah terjadi; termasuk DP yang benar-benar dibayar atau konsumsi yang kuat tersirat menurut label V3. Bila `inferred=true`, tanyakan siapa yang membayar, jangan langsung menganggap pengguna pembayar. `clarify`: ambigu, dibayari pihak lain, uang masuk, kejadian tertunda, atau di luar cakupan. Bukan catatan transaksi.
- `amount_idr`: jumlah bulat yang bisa dikoreksi, atau null. `clarify` tidak mengisi nominal, meskipun parser mengenali angka. Nominal DP, cicilan, pinjol, beberapa harga, jumlah kelompok, taksiran, biaya tambahan, merek/tipe dan sejumlah skenario rumit bisa dikosongkan; minta jumlah pribadi yang benar. Jangan bagi otomatis; jangan mengisi ulang lewat parser lama ketika nilai null. `parse_amount` hanya alat uji nominal, **bukan** API untuk formulir. Judul bersifat heuristik, tetap bisa keliru.
- `explicit_cues`: potongan kata yang cocok dengan frasa sosial eksplisit dalam rencana berbahasa orang pertama. Misalnya "karena gengsi" atau "ikut tren". Kosong bila tidak terdeteksi. Ini pencocokan heuristik, bukan klasifikasi motif; dapat keliru pada kutipan/negasi kompleks. Jangan simpan atau tampilkan sebagai label pengguna. Bila diperlukan, tanyakan secara opsional: "Kalau tidak sedang ramai, apa kamu tetap ingin membeli barang ini?" Tidak ada pengaruh pada hitungan, saldo, skor risiko atau aturan pembelian. Nama produk saja bukan bukti motif.
- `requires_confirmation=true` dan `transaction_written=false` selalu. Untuk implementasi FE/BE, buat draf yang dapat disunting, lindungi dari klik ganda, validasi nominal, dan pisahkan evaluasi dari konfirmasi tulis. Bila `model_ready=false`, pakai input manual. Jangan kirim hasil ini ke endpoint pencatatan sebagai persetujuan.

## Data, pelatihan, dan batas bukti

Sumber dasar: paket Antive_ML_RAG_V3.zip SHA-256 `cfedf1e3728387eb9308f6a50bd73f0a45ac4ae44371a9192203b77eaa485227`. Berkas baseline terpilih diverifikasi terhadap daftar SHA dalam arsip. CSV aktual V3 memuat **3.891** baris latih dan 406 dev. V4 menambah **198 baris sintetis** dalam 66 kelompok kontras (33 mahasiswa uang saku, 33 pekerja awal karier bergaji; satu contoh per kelas per kelompok), jadi **4.089** baris fit. Data pengembangan bertambah **60** baris dalam 20 kelompok (10 per segmen) menjadi **466**. File PSV: segmen | grup | purchase | expense | clarify. Angka dan teks fiktif, bukan ucapan responden, tidak mewakili distribusi bahasa atau daya beli Indonesia. Kelompok baru meliputi kuliah, kos, QRIS, kerja, penggantian biaya, pembayaran kelompok dan keputusan berutang. Sebagian data lama berasal dari perluasan pola; tidak setara dengan 4.089 penutur independen. Tidak ada tumpang tindih string setelah normalisasi V3 antara fit dan dev; kemiripan semantik masih mungkin dan penulis sintetis sama. Fitur tidak menerima segmen sebagai input.

Lima kanal TF-IDF: karakter, kata, urutan tanda transaksi, bukti V3 dan interaksi peristiwa V4. Regresi logistik multikelas dilatih ulang dengan bobot 3 untuk baris ID baru dan 1 untuk baris lama. Ekspor JSON dapat dijalankan dengan pustaka standar Python. Ini **bukan** fine-tuning LLM/encoder. Tiga konfigurasi bobot kanal × dua C × 20 pasangan ambang = 120 kombinasi akhir. Prioritas seleksi: FPR pengeluaran ≤5% dan recall pengeluaran ≥70% di setiap subset *dev*, lalu F1 tertimbang dikurangi penalti. Itu aturan seleksi, bukan syarat lolos uji independen. Terpilih C=2, ambang expense 0,55 dan purchase 0,70. Skor tidak terkalibrasi. Sesudah keputusan model, aturan memeriksa pelaku, status, arah, dan ambiguitas; dapat mengalihkan ke klarifikasi atau mengubah dugaan pengeluaran menjadi rencana dengan bukti niat kuat. Ekstraksi nominal dan penanda sosial terpisah dari model.

| Hasil dev saja | V3 | V3 + guard | V4 |
|---|---:|---:|---:|
| Macro-F1 466 | 0,8872 | 0,8751 | 0,9193 |
| Akurasi 466 | 88,63% | 87,34% | 91,85% |
| Salah saran pengeluaran | 0/311 | 0/311 | 0/311 |
| Pengeluaran dikenali | 125/155 | 122/155 | 140/155 |
| Benar, mahasiswa baru | 29/30 | 29/30 | 30/30 |
| Benar, pekerja baru | 28/30 | 29/30 | 30/30 |

Hasil tinggi pada subset kecil di atas adalah **dev yang diketahui dan digunakan saat pemilihan model**, bukan pengujian buta atau akurasi pengguna Indonesia. Kebijakan dikembangkan secara iteratif memakai kasus yang sudah dibuka. 156 contoh lama V3 di `tests/legacy_regression.csv` dipakai untuk regresi yang diketahui, bukan dipakai sebagai baris latih atau bukti independen. Jangan menyetarakan hasil dev, regresi, dan hasil uji baru. Nilai di sini untuk tiga kelas intent saja, bukan keakuratan nominal, pemeriksaan anggaran, deteksi motivasi, atau perilaku pengguna. Lihat `training/dev_metrics.json`, `training/grid.csv`, dan `training/predictions_dev.csv` untuk matriks (urutan clarify, expense, purchase), ablation dan kesalahan tiap baris. SHA256_RUNTIME.txt mengikat runtime sebelum evaluasi independen.

## Reproduksi opsional

Gunakan Python 3.12 dalam virtual environment baru jika ingin melatih ulang. Di folder ini jalankan `python -m pip install -r training/requirements.txt` lalu `python -B training/train.py hasil_baru`. Folder tujuan harus belum ada. Skrip tidak mengubah bobot beku; membandingkan probabilitas ekspor dan label pada seluruh dev. Perbedaan pustaka numerik dapat mengubah hash. Pengujian runtime dan JSONL tidak memerlukan dependensi pelatihan.

## Batas operasional

Bahasa daerah, transaksi berganda, pembatalan parsial, perpindahan uang antarakun, biaya, negasi kompleks, nominal campuran dan pembicara lain tetap berisiko. Beberapa kosakata ambigu dapat membuat model terlalu sering meminta klarifikasi; jangan menyimpulkan pengguna tidak punya uang. Lakukan uji terpisah pada mahasiswa dan pekerja yang setuju memberikan contoh anonim: bandingkan form manual dan draf teks untuk sesi serupa, termasuk waktu perbaikan, saran bayar yang salah, dan transaksi yang benar-benar ditulis. Ukur proporsi nominal kosong dan salah secara terpisah. Jangan klaim siap produksi berdasarkan data sintetis.
