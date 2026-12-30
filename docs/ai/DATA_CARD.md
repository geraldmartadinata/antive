# Data card — Antive V5 intent corpus

Status **TERVERIFIKASI** untuk data V5 dan audit mekanis di bawah. Ini adalah **korpus sintetis baru**, bukan rekonstruksi V4 atau data pengujian independen. Belum ada fit/model V5. Audit label independen A6 awal 98/100; dua ketidakcocokan diperbaiki dan diperiksa ulang; 100/100 pada sampel yang sama diterima. Penguncian protokol G1 wajib sebelum fit.

## Asal, penulis, dan label

- `a2_synthetic_v1`; author_type `synthetic_ai` (agent A2 dalam sesi Dot pada 30 Desember 2026). Identitas nama/versi model runtime yang tepat **TIDAK DIKETAHUI**. Bukan tulisan peserta atau pesan pengguna nyata. Tidak mengambil teks/profil dari laporan, chat, web, struk, atau korpus lama, dan tidak melihat atau mencoba merekonstruksi set terkunci Claude.
- **Prompt/brief penciptaan baru:** “Buat keluarga skenario belanja fiktif dalam bahasa Indonesia dengan status pembayaran jelas atau sengaja ambigu sesuai LABEL_GUIDE. Variasikan cara tutur, barang/jasa, konteks promo/FOMO, cicilan, negasi, slang/typo, tanpa kata kerja, pembayaran gagal, pihak ketiga dan topik lain; satu keluarga adalah satu kejadian dan tiga ungkapan yang berbeda secara leksikal, bukan turunan yang hanya mengganti nama barang/harga. Untuk label expense uang pengguna sudah keluar; purchase adalah niat pertimbangan membeli tanpa pembayaran; clarify untuk sisanya. Tambahkan subalasan klarifikasi. Jangan mengambil contoh historis dan jangan meniru set terkunci.” Ini adalah brief authorship ringkas **TERVERIFIKASI** dari implementasi, bukan kutipan prompt internal model.
- A2 menulis 371 definisi keluarga skenario berisi 3 ungkapan authored tiap keluarga. Penyaringan 41 keluarga (alasan per ID dalam `family_selection.json`) menyisakan 330. Sebagian ditolak karena status gagal/niat sebelumnya bercampur, patungan belum dibayar, templat harga-saja mirip, atau untuk balance.
- Per keluarga: 3 ungkapan authored + 2 augmentasi deterministik dari dua ungkapan pertama. Augmentasi mengganti hingga dua ejaan/kosakata populer yang maknanya sama dan menambah penanda percakapan netral dari daftar bersama semua kelas; nama barang tidak diganti. Tidak mengubah waktu, kepemilikan pembayaran, atau kejadian. **990 authored, 660 augmented**; varian tambahan tidak dianggap observasi independen. A6 telah memberi label independen pada 100 teks yang disampel seed 1216 tanpa gold; 98/100 cocok sebelum koreksi.
- Siapa melabeli: A2 sesuai panduan label yang ditetapkan pemilik proyek. Gold ditetapkan dari skenario, bukan hasil model, threshold, atau aturan aktual V4. Peninjau kedua A6 menyelesaikan review awal (98/100, dua ketidakcocokan dikoreksi); status manifest `PENDING_INDEPENDENT_A6` adalah status saat generator menulis file; review final terpisah di [GATE1_QA.md](../../research/v5/audit/GATE1_QA.md), 100/100 pada sampel sama, bukan akurasi model. Panduan label: [LABEL_GUIDE.md](LABEL_GUIDE.md).
- Semua kolom: `id,text,label,sub_reason,family_id,source,author_type,slice,split`. Label kode `purchase,expense,clarify`; hanya clarify punya sub_reason. Nama produk/jasa fiktif generik; tidak ada identitas/alamat/nomor telepon aktual. Teks dibuat khusus untuk repo ini; tidak ada data pihak ketiga. Tidak ada lisensi pihak ketiga yang diterapkan; kebijakan lisensi distribusi mengikuti repo/pemilik (status izin lisensi eksplisit **TIDAK DIKETAHUI**, izin publikasi korpus sintetis proyek diberikan).
- Sumber asal-usul historis V4 terpisah, lihat [MODEL_CARD_V4.md](MODEL_CARD_V4.md) dan [TRAINING_HISTORY.md](TRAINING_HISTORY.md). Koordinator melaporkan A1 menemukan fit historis 4.089 (clarify 1378, expense 1356, purchase 1355) dan dev466 (156/155/155), 487/177 grup literal, unik normalized dan nol overlap; verifikasi sumber dan hash dirujuk ke A1. Prompt asli/identitas LLM historis tidak diketahui menurut hasil audit. **Tidak satupun baris tersebut dipakai dalam korpus baru ini.**

## Kuantitas dan splits

| Set | purchase | expense | clarify | Total baris | Keluarga |
|---|---:|---:|---:|---:|---:|
| train | 500 | 500 | 500 | 1500 | 300 |
| dev (terbuka, bukan holdout final) | 50 | 50 | 50 | 150 | 30 |
| Total | 550 | 550 | 550 | 1650 | 330 |

Family_id merepresentasikan skenario/templat khusus; seluruh 5 varian tetap bersama. Skenario berbeda dapat memiliki kategori produk yang sama dan label berbeda; ini disengaja agar barang tidak menentukan label. Keluarga ditata dengan ranking SHA-256 atas `20261230|split|<ID keluarga sumber>` per kelas. Pilih peringkat terbaik pada tiap slice, urutkan wakil mendahulukan slice wajib dan ranking, sisihkan maksimal 10 keluarga dev, lalu isi kekurangan dari ranking keseluruhan tanpa duplikasi. 100 keluarga sisanya train. Desain ini menggantikan FNV urutan ID (A6 menemukan seluruh 50 dev expense berasal dari pembayaran biasa). Semua slice wajib kini ada dalam dev agregat; expense memiliki 8 slice, purchase 7, clarify 10. Tidak ada label gold yang berubah atau family_id yang berpindah sebagian; SHA korpus berubah sebelum training. Nested StratifiedGroupKFold wajib memakai family_id, jangan per baris. Inner/outer tuning hanya data train kecuali protokol menentukan operasi dev terbuka; set dev di sini tidak independen dari proses authorship.

### Slice (seluruh 1650)

| Slice | N |
|---|---:|
| ambigu | 40 |
| biaya_jasa | 50 |
| di_luar_topik | 80 |
| negasi | 150 |
| paylater/cicilan | 150 |
| pembayaran | 200 |
| pembayaran_gagal | 60 |
| perencanaan | 255 |
| pihak_ketiga | 145 |
| promo/FOMO | 150 |
| slang/typo | 150 |
| tanpa_kata_kerja | 115 |
| tanya_informasi | 45 |
| transaksi_campuran | 60 |

Subreason clarify: ambigu 275; di_luar_topik 95; tanya_informasi 110; transaksi_campuran 70. Kategori “ambigu” juga dipakai untuk kondisi transaksi pribadi tidak dapat dinyatakan final (orang lain, gagal/refund, belum bayar) meski penyebabnya diketahui. Tidak mengklaim validasi subreason secara independen sampai review.

## Audit kebocoran & reproduksi

- 0 exact duplicates; juga 0 duplikat setelah NFKC, lowercase, whitespace. 0 family_id lintas split.
- Semua pasangan data (1.360.425) dibandingkan dengan token Jaccard setelah menyamarkan nama item yang dinyatakan di definisi keluarga, digit dan unit uang/angka, serta kata jumlah umum. Skor dihitung atas himpunan token tanpa tanda baca. 94 pasangan ≥0,8 seluruhnya berada dalam keluarga yang sama dan ditandai reviewed/grouped. **0 lintas family, 0 lintas split**. Waktu authorship sebelum finalisasi, satu cross-family (E041-3/E043-1, Jaccard 5/6 = .8333) adalah templat catatan pendek yang hampir sama setelah masking. E043-1 ditulis ulang dengan konteks debit toko buku dan jumlah tetap 75rb; audit ulang menghasilkan 0 pasangan lintas keluarga. File laporan penuh `near_duplicate_pairs.csv`; `family_manifest.csv` memetakan setiap keluarga ke item yang disamarkan dan baris sumber. Pemetaan item eksplisit; tidak mengklaim deteksi sinonim universal.
- Audit sintaks menolak ID duplikat, kolom/label/subreason tak sesuai, teks >500, format nomor panjang dan alamat email. Ini pemeriksaan sederhana, bukan de-identification statistik; semua data diciptakan baru sebagai fiksi.
- Seluruh artefak dibuat ulang menggunakan stdlib Python (dijalankan CPython 3.12.16 in-memory); tidak memerlukan layanan eksternal. Dari root repo: `python -m research.v5.src.data_build --check` memeriksa byte-for-byte terhadap `corpus_manifest.json`; tanpa --check menulis ulang 5 output. Generator sendiri tidak melatih model. Hash SHA-256 corpus UTF-8: `dd23e638b6809d978b5cfb85a00129f8fd1bc29ce54024a8da05f806c894e878`.

| Artefak | SHA-256 |
|---|---|
| family_manifest.csv | `f5b5d66047f0afb205343c03a27b43d19152d912643ff3e667af5adc0173cf7f` |
| intent_corpus.csv | `dd23e638b6809d978b5cfb85a00129f8fd1bc29ce54024a8da05f806c894e878` |
| label_review_sample.csv | `a189e9cae2a0d2a49f076fc844373c25d92c1aca79b1b0147be91173a86b3cc9` |
| near_duplicate_pairs.csv | `47dbc3e15aad1f16abb7af9143111158ac532f0355b412b828adfdcced39deac` |

Hash sumber ada di `corpus_manifest.json`. Seed sampling 100 baris untuk pemeriksa: urut SHA-256 “20261230|label-review|id”, pilih 100 pertama. `label_review_sample.csv` hanya id,text tanpa gold. A6 menggunakan seed alternatif 1216 untuk random sampling 100 baris tanpa gold (independen). Hasil awal 98/100 cocok. Dua koreksi sebelum G1: E025-2 dari “pembayaran set sarung bantal telah berhasil” menjadi “aku sudah bayar set sarung bantal dari uangku” karena payer tidak eksplisit; P066-1 dari “Mau siapkan karung tidur” menjadi “Mau beli karung tidur” karena menyiapkan belum berarti membeli. Varian turunan E025-5 dan P066-4 juga berubah. Seluruh ID, urutan, family_id dan gold tetap. A6 memeriksa ulang kalimat yang berubah. Seed 20261230 pada file sample cadangan menghasilkan daftar ID/teks yang tidak berubah. Jika ada perbaikan label/teks, regenerasi byte, audit dan hash baru; jangan melonggarkan tes.

## Keputusan metode dan batasan

Sumber primer: [scikit-learn StratifiedGroupKFold](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.StratifiedGroupKFold.html) dan [grouped cross-validation](https://scikit-learn.org/stable/modules/cross_validation.html#cross-validation-iterators-for-grouped-data). Satu grup berada dalam satu lipatan agar paraphrase tidak mendapat test leakage; stratifikasi menekan perbedaan komposisi kelas. Random row split ditolak karena skor mudah terinflasi. Ukuran efektif unit evaluasi 300 train/30 dev keluarga, bukan 1650 orang.
- Satu author sintetis, gaya berulang, kata pembayaran eksplisit pada banyak baris expense, variasi typo buatan, pembagian kelas seimbang tidak sama dengan populasi dunia nyata. Jaccard token hanya heuristik, tidak membuktikan semua kemiripan semantik terdeteksi. Family-specific semantic scenario dan masking mencegah pola identik yang diuji, bukan jaminan bebas semua bias.
- Teks dev juga authored oleh A2 dan tersedia publik; hanya untuk development/regresi. Tidak menjamin generalisasi pengguna. Set uji terkunci V5 telah dievaluasi; hasil resmi menggunakan 120 kalimat uji yang ditulis manusia (40 per kelas). Kalimat ditulis manual oleh anggota tim berdasarkan skenario yang disusun dengan bantuan AI. Set ini kini berstatus data pengembangan khusus V4c dengan split human_dev 60 dan human_val 60; tidak boleh disebut holdout kembali. Hasil V5 tidak dihitung ulang. Tidak ada klaim penurunan belanja impulsif atau ketepatan risiko individu.

### Distribusi dev setelah perbaikan slice
| Slice | Dev N | Train N |
|---|---:|---:|
| ambigu | 0 | 40 |
| biaya_jasa | 5 | 45 |
| di_luar_topik | 5 | 75 |
| negasi | 15 | 135 |
| paylater/cicilan | 25 | 125 |
| pembayaran | 10 | 190 |
| pembayaran_gagal | 5 | 55 |
| perencanaan | 10 | 245 |
| pihak_ketiga | 15 | 130 |
| promo/FOMO | 20 | 130 |
| slang/typo | 15 | 135 |
| tanpa_kata_kerja | 15 | 100 |
| tanya_informasi | 5 | 40 |
| transaksi_campuran | 5 | 55 |

## V4c — data pengembangan
120 kalimat uji yang ditulis manusia kini 60 human_dev dan 60 human_val (19 purchase, 18 expense, 23 clarify masing-masing); tujuh label diselaraskan tanpa menghitung ulang V5. Fit penuh E1/E2 4.796 baris: 4.089 V4 +60 human_dev +647 AI (239 keluarga; 107 variasi dari 59 keluarga human_dev). Lihat [kartu data V4c](../../research/v4c/data/DATA_CARD_V4C.md) dan [ringkasan data](../../research/v4c/data/REPORT_DATA_SUMMARY.md). Human_val tidak dilatih, hanya validasi pengembangan. OOF baru 707 baris/240 keluarga, lima fold tetap, legacy fixed. 60 kalimat uji baru V4c belum digunakan karena tidak ada kandidat yang lulus.
