# Kartu data V4c — pengembangan

## Asal data dan perubahan status

**120 kalimat uji yang ditulis manusia.** Kalimat ditulis manual oleh anggota tim berdasarkan skenario yang disusun dengan bantuan AI. Pemilik secara eksplisit mengizinkan penyimpanan CSV sumber dan kedua split di repositori publik. Set ini sebelumnya dipakai pada evaluasi terkunci V5; untuk V4c statusnya **data pengembangan**, bukan holdout. Tujuh label disesuaikan dengan panduan label (3 di dev, 4 di val); label lama dan alasan perubahan dipertahankan. Hasil resmi V5 (120, 40 per kelas saat uji) dan hash input pada waktu itu tetap tidak berubah dan tidak dihitung ulang. Jumlah label asli di CSV versi baru (40 purchase, 41 expense, 39 clarify) bukan pembagian resmi hasil V5.

## Komposisi dan penggunaan

| Sumber | Baris | Purchase | Expense | Clarify | Peran |
|---|---:|---:|---:|---:|---|
| Fit V4 asli | 4.089 | 1.355 | 1.356 | 1.378 | Tetap pada setiap fit E1/E2 |
| `human_dev.csv` | 60 | 19 | 18 | 23 | Fit, desain fitur/korpus, OOF |
| `colloquial_train.csv` | 647 | 216 | 216 | 215 | Fit, OOF |
| Tambahan baru | 707 | 235 | 234 | 238 | 240 keluarga baru |
| **Fit penuh E1/E2** | **4.796** | **1.590** | **1.590** | **1.616** | 4.089 lama + 707 baru |
| `human_val.csv` | 60 | 19 | 18 | 23 | Validasi pengembangan, bukan fit; satu penilaian per eksperimen oleh A5 |
| `kalimat-manusia-120.csv` | 120 | 38 | 36 | 46 | Arsip byte persis, bukan input trainer |

Baris tambahan tidak dihitung sebagai orang yang berbeda. Korpus informal berisi 647 kalimat AI dari 239 keluarga: 540 contoh kontras dari 180 keluarga skenario baru (3 label per keluarga), ditambah 107 variasi dari 59 keluarga `human_dev` dengan family_id dan label asal tetap. `human_dev` sendiri memiliki 60 keluarga, sehingga gabungan tambahan berisi 240 keluarga unik. Draft awal 649 kalimat AI, satu keluarga turunan (2 baris) dikarantina karena duplikat normalisasi V4. Bukan karantina berdasarkan kemiripan val. Rincian sumber dan reproduksi: [COLLOQUIAL_PROVENANCE.md](COLLOQUIAL_PROVENANCE.md). Tidak ada kalimat atau hasil per baris human_val dalam dokumen ini.

Penamaan data manusia: skema `id,text,label,label_original,label_note,slice,split,family_id,price,payment_method,months`. Kolom item tidak tersedia. Slot hanya dinilai bila anotasi tersedia. Trainer tidak memuat CSV sumber penuh atau human_val. OOF menahan seluruh keluarga tambahan utuh; 4.089 contoh lama selalu masuk fit, tidak dihitung sebagai held-new OOF. E0 tanpa fit; E3 hanya mengubah ambang dari keputusan OOF menurut [V4C_PROTOCOL.md](../../../docs/ai/V4C_PROTOCOL.md). Human_val tidak digunakan untuk menyusun contoh, melatih, mengembangkan fitur atau memilih ambang; A5 mengembalikan agregat satu kali per eksperimen. Pemilihan kandidat hanya menurut kriteria yang telah ditetapkan. Semua label historis tetap.

## Integritas dan audit

| Bukti | SHA-256 |
|---|---|
| Sumber manusia 120 | `c7b9eff2f8dfc284d8c2ee7cee70e979fb3af6efc45385bfd9597310dcbb5b0c` |
| human_dev | `5edac08e83d4fb96f165e3d20c5139ee61d1f73d35b35bae09e8f13379af04ee` |
| human_val | `74a2305b4c113720d4ce7ca0148b7f226257735baaf7fa6aeff47ee2808fe045` |
| Fit asli V4 | `4bb6b006edffe3438d9aa69301d69fdc8af752b368c9987caaab48d0e580823b` |
| Korpus AI 647 | `e317539405374e62242ff8e8cac0d028a43550bd7c67a74899b9d802234b8569` |
| Audit impor manusia | `6722b7be9345740819b35326d46a222d899fbf099bf9bf6b8fddbe32d44fdc9d` |
| Audit korpus A2 | `7c99b9e4d4ad9a736b80babb66e2509eafa6710c4b8ee93bd4449c047ea1ee8b` |
| Audit korpus independen A6 | `d96ecb423fbdfc2ed67e58788b554ff923ce9a35b967fdfbd28aeb09e3d61d12` |
| Protokol final | `42975a1329a0190bcad4f7f071547e06fcd2c6e0af8b93b80f6cae15a5005b12` |

[Audit impor](human_import_audit.json): 120 teks ternormalisasi dan keluarga unik; nol keluarga/duplikat persis/near (masked token Jaccard ≥.8) lintas split, max .555556. Nol exact/near terhadap sembilan berkas historis. [Audit A2 korpus](colloquial_audit.json): nol exact atau near ≥.8 terhadap val/historis dan lintas keluarga baru; max masing-masing .416667/.555556/.625. [Audit A6 16/16](../audit/COLLOQUIAL_REVIEW.md) secara independen memeriksa 248.876 pasang lintas keluarga baru, 7.563.430 pasang dengan sumber historis, normalisasi aktual V4, 59 lineage dan 4/4 SHA artefak. A6 tidak membuka human_val pada audit korpus; overlap val dan pemeriksaan teks verbatim berasal dari audit agregat A2, bukan pengukuran ulang A6. [Audit publikasi sintetis](colloquial_privacy_audit.json): tidak ditemukan teks manusia verbatim, substring kalimat nontrivial (≥12 karakter), atau pola informasi pribadi/kredensial yang diperiksa; pemeriksaan heuristik, bukan jaminan statistik. Pemeriksaan ulang awal data manusia oleh A6: [PRETRAIN_DATA_REVIEW.md](../audit/PRETRAIN_DATA_REVIEW.md).

Sumber korpus diterima dapat membangun ulang CSV identik (cmp exit 0); hash/jumlah draft dan karantina disimpan sebagai bukti prapenyaringan terpisah, tidak dapat direka ulang dari PSV yang telah disaring. Label disusun dari panduan; audit 16/16 memverifikasi integritas/lineage, bukan akurasi penentuan label semua 647 kalimat.

## Reproduksi dan batasan

```bash
python -B research/v4c/data/import_human.py research/v4c/data/kalimat-manusia-120.csv /tmp/v4c-import-replay --repo .
python -B research/v4c/data/verify_public_colloquial.py --data research/v4c/data --synthetic research/v4c/data
```

Korpus AI mengandung gaya penulis dan skenario berkelompok; pembagian label tidak menyatakan distribusi pengguna nyata. Human_val hanya validasi pengembangan; bukan bukti akhir atau bukti populasi. Pengujian dengan penulis di luar tim adalah langkah berikutnya.
