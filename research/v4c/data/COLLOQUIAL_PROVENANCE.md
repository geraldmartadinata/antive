# Korpus bahasa sehari-hari V4c — checkpoint sebelum fit E1

**Korpus AI 647 kalimat, 239 family; 216 purchase, 216 expense, 215 clarify.** 540 kalimat membentuk 180 keluarga kontras skenario baru (masing-masing ketiga label); 107 variasi ditulis AI dari 59 keluarga human_dev. Penulis AI membuat setiap kalimat satu per satu, bukan Cartesian product template; variasi menjaga makna status, pelaku dan sumber uang atau sengaja mengubah label untuk kontras. Tidak memakai human_val untuk ide, fitur, korpus atau pemilihan model.

| Komponen tambahan ke fit 4.089 historis | n | Penulis | Peran |
|---|---:|---|---|
| human_dev | 60 | Manusia | fit baru, OOF |
| colloquial_train.csv | 647 | AI | fit baru, OOF |
| total tambahan | 707 | 60 manusia + 647 AI | 240 keluarga baru (turunan terhubung) |
| human_val | 60 | Manusia | validasi pengembangan saja oleh A5, bukan fit |

Draft awal 649 AI, 240 keluarga. Satu keluarga turunan (2 baris) karantina karena duplikat normalisasi V4 pada data pengembangan; tidak ada karantina terkait val atau data historis. Hanya sumber AI yang diterima disimpan. Hash draft asli ada di laporan; tidak menyimpan draft yang dikarantina. Build deterministik dari PSV diterima menghasilkan **CSV persis** SHA-256 `e317539405374e62242ff8e8cac0d028a43550bd7c67a74899b9d802234b8569` (86.790 byte); audit replay akan menyebut 647 draft, bukan 649, karena sumbernya telah dikarantina. Bukti `cmp` exit 0 dan hash sama sudah diperiksa. 
- Maks Jaccard token disamarkan terhadap human_val .4167, historis .5556, antar keluarga baru .625; semua <.8. Zero exact/near overlap historical dan val; zero duplikat V4 normalization pada combined training. Satu family source tetap utuh pada setiap fold.
- `colloquial_privacy_audit.json`: zero teks manusia verbatim atau substring kalimat nontrivial (>=12 karakter), termasuk PSV; zero pola PII/kredensial per-field. Semua id keluarga buatan, tidak ada kolom teks asli manusia. Pemeriksaan pola bukan bukti universal privasi.
- `colloquial_audit.json`: distribusi tiap phenomenon, sumber historical dan SHA, audit deterministik, hash CSV. `colloquial_scenarios.psv` dan `colloquial_derived.psv`: sumber AI **yang diterima**. `build_colloquial.py` hanya membaca data untuk audit metadata/deduplikasi buta; tidak mencetak atau mengirim human_val. 
- Keterbatasan: contrast pair dan model AI penulis yang sama masih dapat menghasilkan style bias; tidak ada klaim representatif. Pengujian dengan penulis di luar tim adalah langkah berikutnya.

## Reproduksi

Dengan file pemisahan data yang sudah divalidasi oleh impor:
```bash
python -B research/v4c/data/build_colloquial.py --repo . --data research/v4c/data \
  --output /tmp/v4c-colloquial-replay \
  --scenarios research/v4c/data/colloquial_scenarios.psv \
  --derived research/v4c/data/colloquial_derived.psv
cmp research/v4c/data/colloquial_train.csv /tmp/v4c-colloquial-replay/colloquial_train.csv
python -B research/v4c/data/verify_public_colloquial.py --data research/v4c/data --synthetic research/v4c/data
```
Jika file manusia hanya disediakan privat, gunakan folder `--data` lokal yang memiliki kedua split dengan hash pin; korpus sintetis ini tidak memerlukan data manusia pada runtime. Jangan jalankan evaluasi val di luar A5. 
