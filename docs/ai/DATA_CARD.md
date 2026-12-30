# Data card Antive V5 — WIP (sebelum pelatihan)

Status TERVERIFIKASI: panduan label berasal dari keputusan pemilik M1. Tidak ada pelatihan V5 maupun akses ke set terkunci pada checkpoint ini.

## Sumber dan keputusan

Korpus baru akan dibuat sepenuhnya fiktif (teks sintetis oleh agent A2, author_type `synthetic_ai`, source `a2_synthetic_v1`). Tidak memakai pengguna nyata, percakapan, laporan pribadi, resep lama model V4, atau contoh set terkunci. Korpus dibuat berdasarkan LABEL_GUIDE; seluruh parafrasa satu keluarga mendapat family_id yang sama. Artefak sumber berisi skenario dan teks mentah, bukan prompt pihak luar. 
Status asal-usul V4: **TIDAK DIKETAHUI** hingga audit A1 selesai; dokumen ini bukan rekonstruksi data V4 dan tidak mengklaim reproduksi training V4.

- Referensi primer metode split: [scikit-learn StratifiedGroupKFold](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.StratifiedGroupKFold.html), [grouped cross-validation](https://scikit-learn.org/stable/modules/cross_validation.html#cross-validation-iterators-for-grouped-data). Satu kelompok tidak boleh melintasi lipatan; proporsi kelas didekatkan. Split acak per kalimat tidak dipakai.
- Data yang dibuat pengguna/relawan tidak akan dipublikasikan tanpa otorisasi. Tidak ada lisensi pihak ketiga yang diterapkan pada teks sintetis baru; status lisensi distribusi mengikuti kebijakan repo/pemilik (belum dipastikan).
- Rencana: 300+ keluarga peristiwa/templat berbeda, 1.500+ kalimat, split berbasis keluarga, audit duplicate dan token Jaccard ≥0,8 setelah menyamarkan angka dan barang, audit label 100 baris secara independen oleh A6.
- Batasan: satu keluarga parafrasa bukan lima bukti independen; tubuh data sintetis mencerminkan bias penulis. Evaluasi per keluarga mengurangi, tidak menghilangkan, bias tersebut. Tidak bisa mengklaim akurasi populasi atau validasi perilaku nyata.

## Langkah berikut
Commit data dan generator/checker; audit label A6 dan hash protokol sebelum pelatihan.
