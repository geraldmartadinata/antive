# Audit independen agregat M5.2 (30 Desember 2026)

Status: **PASS untuk aritmetika, identitas artefak, dan format publik. Gagal untuk rilis V5.** Audit ini membaca berkas agregat dan ringkasan pemilik/Claude, bukan CSV privat atau prediksi per baris. Tidak menjalankan evaluator pada set terkunci. Tidak melatih model.

## Identitas dan integritas

- V4: `65cabdb553c9c162741453dcf3ae2f29c1e6fa25`, V5 L2: `a8e31058d46e6037a48500130e80051fa8a37393`, sesuai commit main dan freeze yang telah dipublikasikan.
- SHA-256 evaluator dihitung ulang dari byte blob GitHub pada commit frozen: `94ac43b12a8633cfa3ed0bbda52cff6a7b480c0d0cf37ddcbdfc2ce4480b36e5` (26.955 byte).
- SHA-256 manifest dihitung ulang dari byte blob frozen: `3a6e79dc509e69aa064e80521e93a944cc32b80d1e63fba0745c4f0e810360e7` (9.861 byte). **64/64** entri SHA-256 yang dilaporkan cocok dengan manifest; **64/64** ukuran cocok dengan tree GitHub; semua blob manifest dan 64 pin identik antara freeze dan integrasi sebelum penutupan (`6f01b7cc611e564c0064b6a7cf629c8bd0623781`). Model/background V4 identik dengan blob main. Audit ini tidak menghitung ulang SHA-256 seluruh 64 file, tetapi audit A6 sebelum freeze telah melakukannya (lihat FROZEN_SYNTHETIC_SMOKE.json).
- Kalibrasi L2 diperiksa dari blob asli: T=.8096070778971628, ambang purchase=.60, expense=.85; model+background 207.678+44.877=252.555 byte; hash model/background cocok dengan manifest dan laporan.
- Jumlah 120, 40 per label, `locked_shape=true`, `locked_invocation=true`; input SHA-256 `e98de26214a1817079e6f065422c08365cf5f0fd8843505600493b136381e461` **dilaporkan oleh pemilik/Claude**, tidak dihitung dari input privat oleh A6. SHA rencana analisis (dilaporkan): `ca5222d699af89d3de7ad62274555174366d7efd722376f9d15c5acd0acbe034`.
- Dokumen eksternal menyebut pemilik menulis dari 120 skenario Claude, satu label direvisi sebelum uji, 0 duplikat persis dan 0 kemiripan ≥.8 terhadap 9 file repo. Provenance, timestamp rencana, perubahan label, dan pemeriksaan overlap tersebut adalah laporan pemilik/Claude, bukan audit ulang A6.

## Hitung ulang dari matriks

Urutan label: purchase, expense, clarify; baris = gold, kolom = prediksi.

| Metrik HTTP penuh | V4 | V5 L2 |
|---|---:|---:|
| Confusion matrix | `[[27,0,13],[2,18,20],[0,3,37]]` | `[[27,0,13],[2,12,26],[0,2,38]]` |
| Benar | 82/120 | 77/120 |
| Accuracy | .683333 | .641667 |
| Macro-F1 | .681833 | .625542 |
| Recall purchase | .675 | .675 |
| Recall expense | .45 | .30 |
| Recall clarify | .925 | .95 |
| False-expense (nonexpense) | 3/80 | 2/80 |
| FE Wilson CI95 | [.012835,.104547] | [.006883,.086644] |
| Coverage (bukan clarify) | .416667 | .358333 |
| Selective risk | .100000 | .093023 |

**425/425 pemeriksaan aritmetika cocok**: 20 matriks (8 tahap + HTTP non-FX dan model-scored per sistem), jumlah per kelas, precision/recall/F1, n/benar, accuracy, macro-F1, false-expense/rate, Wilson CI95 untuk accuracy/FE, coverage/selective risk, 5 paired point differences. CI bootstrap berpasangan memerlukan pasangan per baris; A6 hanya memeriksa titik selisih, bukan membentuk ulang bootstrap dari data privat. CI dilaporkan menggunakan 5.000 replikasi, seed 1216, gold-stratified row (berbeda dengan family bootstrap pengembangan sintetis).

L2 raw recall expense .75 (30/40), threshold .375 (15/40), HTTP .30 (12/40). Raw false-expense 14/80. Perubahan raw→threshold: 18 benar menjadi salah, 9 salah menjadi benar; mengurangi ambang saja tidak menjamin keselamatan. Ringkasan SHAP: V4 116 panel model-scored, 116 aditif, **115/116 label akhir cocok**; V5 120 panel, 120 aditif dan 120/120 label akhir cocok. Jangan menyebut V4 120/120; 4 FX bypass tidak model-scored.

## Gate check

| Kriteria | Hasil |
|---|---|
| Locked FE 0/80 | FAIL (2/80) |
| F1 lebih tinggi dari V4 | FAIL (-.056291) |
| Batas bawah paired CI > -.03 | FAIL (-.123667) |
| Recall tidak turun >5 poin | FAIL (expense -15 poin) |
| Ukuran <10MB dan predictor warm p95<50 ms | PASS (252.555 byte; 4.303688 ms, 120 observasi, CPU lokal, bukan total jaringan) |
| SHAP aditif dan label HTTP cocok | PASS (V5 120/120) |

Kriteria open-regression juga gagal sebelum lock: L1 historical 2/311 + dev 2/100; L2 historical 1/311 + dev 2/100; V4 0 pada seluruh open-set. Keputusan rilis tetap REJECTED. V4 produksi, tidak ada merge/deploy. Model L1/L3 tidak diuji pada set pemilik.

## Analisis sensitivitas (dilaporkan, bukan direkomputasi dari agregat)

| Analisis | n | F1 V4 | F1 V5 | Selisih 95% CI |
|---|---:|---:|---:|---|
| Utama | 120 | .682 | .626 | -.056 [-.124,.007] |
| Label asli pemilik | 120 | .675 | .619 | -.056 [-.124,.006] |
| Eksklusi tujuh kasus ambigu | 113 | .715 | .647 | -.068 [-.137,-.003] |

Angka sensitivitas berasal dari Markdown pendamping; agregat JSON tidak memuat matriks atau pasangan sensitivitas. Kesimpulan yang dilaporkan konsisten, tetapi tidak dapat direproduksi secara independen tanpa melanggar batas privat. Nilai +.025 V4 dengan parser baru (85/120; F1 .707) adalah analisis tambahan setelah uji, eksploratif, bukan gate utama dan bukan bukti promosi.

## Privasi dan batas

Seluruh JSON diparse sebagai objek, mencakup 2 sistem, metrik matriks/agregat, transisi agregat, hash, lingkungan dan metadata. Tidak ada key teks/kalimat/raw row/ID prediksi/telepon/NIM/email/token/credential yang terdeteksi. Data slot tidak disertakan (gold barang tidak dianotasi). Tidak ada akses ke raw CSV, ID individu, hasil per baris, struk asli, atau laporan privat; hash input/full report bukan bukti independen isi yang tidak diakses. Audit nama key bukan jaminan semua informasi rahasia, dan tidak menyisir sejarah Git. Tidak membuat inferensi isi per baris.

**Set terkunci sudah dikonsumsi.** Jangan gunakan lagi sebagai holdout; jangan memilih model, retune, atau mengedit guard/bobot berdasarkan hasil ini. Jika ada V4-fixes, validasi hanya pada set regresi terbuka yang telah disetujui; V6 memerlukan set manusia baru, pemilik lain dan protokol preregistrasi.
