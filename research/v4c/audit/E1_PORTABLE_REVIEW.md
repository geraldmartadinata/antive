# Audit E1 artifact privacy dan provenance (A6)

**PASS**: 126/126 pemeriksaan model/background/manifest pada 5 fold + final (exit0), 6/6 rekonstruksi fit subset SHA dan label counts exact, 18/18 smoke portable formula dari tiga kalimat fiktif baru. Tidak membaca human_val atau private predictions, tidak fit/eval ulang.

| Artefak | Train / held | Fitur | Model+BG (B) | Portable parity n (dilaporkan) |
|---|---:|---:|---:|---:|
| final | 4796/0 | 36870 | 4597197 | 4796 |
| fold-1 | 4656/140 | 35491 | 4428132 | 140 |
| fold-2 | 4655/141 | 35490 | 4425936 | 141 |
| fold-3 | 4653/143 | 35353 | 4412984 | 143 |
| fold-4 | 4656/140 | 35460 | 4423028 | 140 |
| fold-5 | 4653/143 | 35511 | 4431389 | 143 |

Seluruh **214.175 key vocab** dipindai (maksimum panjang 41), metadata manifest/model/bg dipindai: 0 pola email, nomor telepon, NIM/identifier berlabel, kredensial, alamat, 10 digit, kartu, URL auth. Tidak menampilkan key atau contoh teks. Model hanya schema/intercept/5 vocab blocks/labels/thresholds; background hanya hash model/fit, n, means; setiap IDF positif, bobot/intercept/means finite, shape/feature alignment cocok. Setiap artifact model+background <10MB. Skema V4 dan threshold .55/.70, protocol/runtime/core/signals/model/background prior pin, fold plan semua sama.

Final SHA model `330ec584ebdd6b5e6844c0be2e3f94cf0527424c9d7c483df609f966e4dba349`; background `9bdaf0f7afd6ba1252f63621f7c3171c1f1d5247eda6824ce71c62131193b09f`; manifest `d653c5c75fb0018a6e1154db41168b9a49265796ea70f0a863b8780a6d293067`, 4.597.197 B gabungan model+bg. Semua ukuran/hash fold tercantum dalam JSON audit; max parity sklearn→portable dilaporkan 1.665e-15 (final), bukan hasil refit A6. A6 menjalankan 6 artifact ×3 kalimat fiktif baru manual NumPy block TF-IDF/L2/logit/softmax vs runtime score; max delta 2.220446e-16 dan semua distribusi finite/normalisasi satu. Bukan pengukuran akurasi.

Dari ketiga sumber yang diizinkan trainer (legacy fit, human_dev, colloquial), rekonstruksi deterministic plan dan canonical subset menunjukkan fit SHA, n serta label counts persis pada keenam manifest. Tidak membuka file val. Ini memperkuat lineage dan provenance, bukan bukti universal bahwa proses manusia tak pernah melihat val.

**Aman untuk batch yang disetujui pemilik** terbatas pada `model_v4c.json`, `background_v4c.json`, `manifest.json` tiap fold/final. Fold manifest mencantumkan hash/ukuran `predictions.csv` asli untuk provenance; file privat itu sengaja tidak disertakan, tidak dibaca atau diterbitkan. Jangan mengklaim restore seluruh manifest jika file itu tidak tersedia. Pattern scan tidak menjamin semua kemungkinan data pribadi; data sumber yang diberi izin tetap dibatasi. Bukti arsip setelah kompresi perlu allowlist + hash verify.

Reproduksi aggregate artifact scan saja:
```
python -B research/v4c/audit/audit_portable.py --experiment-dir research/v4c/results/E1
```
Lihat `E1_PORTABLE_REVIEW.json`. Belum ada keputusan kandidat atau hasil human_val; A5 mengevaluasi sekali sesuai protokol, A6 mengaudit agregat kemudian.
