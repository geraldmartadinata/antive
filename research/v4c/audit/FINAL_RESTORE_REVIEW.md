# V4c: verifikasi akhir arsip publik dan rekap independen

**PASS restore/reaggregate. Semua kandidat E1/E2/E3 tetap ditolak.** Pemeriksaan tidak menilai ulang human_val, tidak melatih ulang, tidak membuka private per-row cache; tidak menerbitkan source data atau model baru.

Clone dangkal terpisah, detached dan sparse checkout hanya daftar path arsip/aggregate yang diizinkan:

| Exact commit | Cakupan | Hasil |
|---|---|---|
| `d6794e56f8d9750c02d0d235b45e354de5363c52` (A1) | E1 dan E2 safe_archives | 12 ZIP, 36 members exact hash, CRC, size, model/bg/manifest identity |
| `f697e17261ff6d3588e310019d6efa0a179ffef3` (A3) | E3 final-safe ZIP dan grid | 1 ZIP, 3 members exact; gzip/full grid hash cocok |
| `7ae5ba5b62ac5fe3c727550c1b03ddea16fcbd4a` (A5) | E0–E3 aggregate/OOF/direct parity | 8/8 SHA sama agregat lokal audit sebelumnya; reaggregate 20 matriks |

Setiap checkout clean, path manusia raw source/dev/val tidak ada di working tree. Model/bg/manifest dipulihkan dari ZIP ke memori, path aman tanpa symlink/traversal, hash dan ukuran cocok dengan SAFE_ARTIFACTS index/receipt dan audit A6 sebelumnya. Total **13 ZIP, 39 member**; prediksi privat memang tidak termasuk. Ini restore exact portable artifacts, bukan restore semua checkpoint privat atau refit.

Semua angka benar/n, F1, FE/nonexpense dan recall expense dihitung ulang langsung dari confusion, semua SHA agregat publik persis. E0 cached aggregate yang dimuat pada tiap eksperimen identik, direct threshold parity E3 707/707 cocok. Hasil human_val pengembangan terkonfirmasi:

| Sistem | Benar/N | F1 | FE/42 | Recall expense |
|---|---:|---:|---:|---:|
| E0 | 44/60 | 0.723563 | 2/42 | 9/18 |
| E1 | 44/60 | 0.724691 | 3/42 | 9/18 |
| E2 | 44/60 | 0.724691 | 3/42 | 9/18 |
| E3 | 46/60 | 0.754656 | 3/42 | 9/18 |

E1/E2/E3 semuanya gagal, expense recall tetap dan FE meningkat vs baseline; E3 F1 lebih tinggi namun CI delta mencakup nol. Tidak ada kandidat untuk release freeze atau ujian terkunci Claude. Tidak melakukan eksperimen tambahan. V4 dan jalur perbaikan aplikasi v4-fixes tetap terpisah, pemilik menentukan merge/deploy. Pengujian dengan penulis di luar tim adalah langkah berikutnya.

Detail setiap member/hash dan matriks partial reaggregation di `FINAL_RESTORE_REVIEW.json`. Reproduksi kembali fit mahal tidak dilakukan; audit full evidence yang benar-benar dijalankan adalah restore arsip dan hitung ulang agregat. Empat set legacy E0 PR sudah diuji ulang HTTP independen sebelum, kandidat E1–E3 hanya audit aggregate karena seluruhnya gagal gerbang dan tidak layak rilis. Tidak menganggap interval bootstrap paired independen tanpa row pair.
