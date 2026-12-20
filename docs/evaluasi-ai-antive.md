# Evaluasi AI Antive

[Dokumen pelatihan, evaluasi, dan bahan presentasi (Word)](./Antive_Dokumentasi_Pelatihan_dan_Evaluasi.docx)

## Apa yang masuk branch review ini

- Parser menawarkan isian yang bisa diedit. Rentang harga tidak diubah menjadi satu nominal; menolak PayLater tidak otomatis dianggap tunai. Dalam cicilan, biaya awal yang belum diketahui berbeda dari Rp0. Biaya awal gabungan tidak diasumsikan sebagai biaya tambahan yang terpisah.
- Kartu refleksi membedakan rincian cicilan yang belum lengkap, kebutuhan mendesak, tagihan, tujuan tabungan, dan tekanan promo. Tautan OJK mendukung konteks edukasi, bukan keputusan individu. Pencarian bebas RAG lokal tetap terpisah dari pemilihan kartu refleksi.
- API memakai parser draft yang sama dan mempertahankan konfirmasi sebelum pencatatan. Tidak ada perubahan frontend, pengaturan Vercel, anggaran, model produksi, atau kebijakan aktivasi XGBoost. Jalur review tidak memasukkan layanan atau token baru.
- Repo ini tidak menambahkan bobot V4/V4b, latar SHAP, korpus, survei mentah, atau paket preview. Pada checkout tanpa bobot yang cocok, fitur intent/SHAP menahan saran dan menawarkan isian manual. Catatan hasil bukan bukti model sudah aktif di Vercel.

## Perbandingan V4 dan V4b

Model bahasa adalah regresi logistik multikelas (klarifikasi, pengeluaran, rencana pembelian) dengan lima blok fitur TF-IDF. Semua teks untuk *fit* adalah sintetis. V4: 4.089 kalimat. V4b: 4.089 + 240 kalimat karangan dalam 80 kelompok kontras, 80 kalimat baru per kelas. Tidak ada dataset Kaggle, survei BNPL, percakapan privat, atau API LLM untuk melatih model bahasa. Ambang pengeluaran 0,55 dan pembelian 0,70 tidak berubah.

| Pemeriksaan | V4 | V4b |
|---|---:|---:|
| Uji buta sintetis baru: macro-F1 mentah | 0,9027 | 0,9305 |
| Uji buta sintetis baru: macro-F1 setelah aturan | 0,8499 | 0,8632 |
| Uji buta: label akhir benar (dari 72) | 61 | 62 |
| Uji buta: kasus salah dirutekan sebagai pengeluaran (dari 48) | 0 | 0 |
| Dev lama: macro-F1 setelah aturan V4 historis | 0,9193 | 0,9151 |
| Dev lama: salah dirutekan sebagai pengeluaran | 0 | 1 |

**Keputusan: pertahankan V4.** Peningkatan satu label di uji buta tidak menebus regresi di set pengembangan lama: rencana memesan setelah restock justru berubah menjadi saran pengeluaran. Set dev dipakai saat memilih konfigurasi lama, bukan uji buta. Kedua set sintetis bukan sampel representatif orang Indonesia. Pada uji buta, keterbacaan harga 35/46, metode bayar 20/22, dan tenor 3/8 tidak membaik karena penambahan contoh intent saja.

**SHAP:** kontribusi fitur menjumlah ke logit model bahasa, bukan sebab perilaku atau bukti kemampuan membayar. Acuan V4b menggunakan 4.329 vektor fit; galat aditivitas tertinggi 1,78 × 10⁻¹⁵ pada 466 dev. **XGBoost:** hasil eksperimental dipisah dari aplikasi; 66/97 pada skenario fiktif versus 80/97 untuk regresi logistik. Benchmark survei BNPL memakai target berbeda (rata-rata respons Likert per responden): MAE ridge 0,5285 dan XGBoost 0,5452, bukan skor risiko per transaksi. Tidak ada rilis skor impulsivitas personal.

## Cara mereproduksi dan memeriksa

**Suite kode branch** dari root repo:

```sh
python -m pip install -r backend/requirements.txt
python -m unittest discover -s tests -p 'test_*.py'
python -m unittest discover -s tests -p 'test_ai_review.py'
```

Untuk pelatihan penuh, diperlukan artefak fit/dev yang cocok; branch ini tidak membuat korpus eksperimen atau holdout independen tersedia publik. Konfigurasi V4b menggunakan CPython 3.12.16, NumPy 2.3.5, SciPy 1.17.0 dan scikit-learn 1.8.0; fitur dengan frekuensi dokumen ≥2; TF-IDF sublinear dengan normalisasi L2 per blok; skala 0,70/0,95/1,30/1,05/1,15; regresi `lbfgs`, C=2, toleransi 1e-5, maksimum 500 iterasi dan seed 1216. Bobot per contoh: 3 untuk 198 contoh konteks Indonesia lama, 1 untuk sisanya. Latar SHAP memakai bobot rata per baris. Uji independen dan set dev dipisah; angka di atas memang tidak menjawab performa pengguna produksi.

| Artefak eksperimen | SHA-256 |
|---|---|
| Tambahan fit sintetis | `c9f432fa979436ba5a67f993cb9ac8598c15a4fc9b57fd25102c81e38291c9ab` |
| Bobot V4b (tidak dipasang) | `67e8235c826570d16bf21e709623dcabe2dd17b0f11113671771046dae8148e3` |
| Acuan SHAP V4b | `fe430d2f2d822a01575842c0d85bacd918a6eca93010324118a0877ea9a50193` |

Rujukan lokal: [hasil intent historis](../research/intent-results.json), [evaluasi RAG](../research/rag-results.json), [benchmark survei](../research/xgboost/survey-results.json).
