# Audit akhir V4c E3 — hasil negatif, stop

**PASS audit angka dan artefak; seluruh kandidat E1/E2/E3 ditolak.** Tidak ada kandidat V4c dibekukan untuk rilis, tidak ada evaluasi akhir Claude, tidak ada eksperimen kelima. V4 tetap model produksi; PR v4-fixes aplikasi adalah keputusan pengguna terpisah.

## E3 parent dan grid (OOF only)

- Parent E1 dipilih dari FE sama6/473, expense175/234 vs E2 174/234, sesuai aturan pra-fit. Empat belas pemeriksaan parent/matriks/pin/hash/struktur agregat lulus. E1/E2 OOF tidak memasukkan legacy in-sample atau human_val.
- 441/441 grid cells direkomputasi dari confusion urutan clarify,expense,purchase menggunakan Fraction macro-F1, FE ceiling 6, dan tie break expense recall → F1 → threshold expense lebih tinggi → purchase lebih tinggi. 441 feasible. Exact best expense=.60, purchase=.50; OOF 598/707, F1 .849017, FE6/473, expense175/234, 240 keluarga. SHA full grid `075ec56be7764d37e41396c0281e31ad35c2576108f75d414edead5212388aaa`, gzip `ba50512947b043170268ff7d235c108a221e5d35278243adacbf6149de9f29fd` cocok. Tidak terdapat row fields.
- Receipt direct A5 full HTTP threshold parity 707/707, lima fold 140/141/143/140/143; 27 pemeriksaan receipt sum/identity/runtime/pins/threshold lulus. SHA aggregate direct `1c092a5363686631d94677c7d3d18d43499938c8a11d1c3b3829c4175ccd3654`. Tidak mengulang inferensi private row, hanya receipt metadata. Training OOF tidak menjamin human_val.

## Threshold-only model

14/14 strict diffs/ZIP PASS. E1→E3 hanya threshold expense .55→.60, purchase .70→.50 serta background.model_sha256 relink. Structural equality dan byte inverse/forward persis, fit SHA/metadata dan bentuk arrays sama, **tanpa fit baru**. 36.870 vocab keys identik, scan metadata/vocab pola PII/secret nol. Model b3e330a76f92680829e4d4a6c521317eda5285f1cc848bbdca843cf87bf9ef69, bg7c258b7375b72a917870d08e47b480d5bf8b908d9922c4a39c1062b5c63881d3, manifest7ac3484fa293af6aa3a03a885370e61818fb801faae3961003044d32a7db10f9. Model+bg 4.597.196 B. Safe ZIP a90fe78acbb0747c20b3058903c66f2c87d96ebe8ee7dfd80b3b4201fad4bdef (1.400.785 B), tepat model/background/manifest, CRC dan byte identity cocok, tidak ada traversal/symlink. A5 eval adapter manifest berbeda karena runtime pin; candidate aggregate model/bg hashes cocok.

## Rekap semua eksperimen (HTTP, pengembangan)

| Set | E0 benar/F1/FE | E1 benar/F1/FE | E2 benar/F1/FE | E3 benar/F1/FE |
|---|---|---|---|---|
| old150 (n=150) | 132 / 0.880020 / 0 | 132 / 0.880020 / 0 | 131 / 0.873440 / 0 | 131 / 0.872977 / 0 |
| recovered466 (n=466) | 416 / 0.893865 / 0 | 416 / 0.893955 / 0 | 415 / 0.891841 / 0 | 412 / 0.885358 / 0 |
| u3_120 (n=120) | 118 / 0.983332 / 0 | 118 / 0.983332 / 0 | 118 / 0.983332 / 0 | 117 / 0.974992 / 0 |
| new_dev150 (n=150) | 111 / 0.746394 / 0 | 113 / 0.758833 / 1 | 117 / 0.786138 / 0 | 116 / 0.779716 / 1 |
| human_val (n=60) | 44 / 0.723563 / 2 | 44 / 0.724691 / 3 | 44 / 0.724691 / 3 | 46 / 0.754656 / 3 |

E3 audit 604/604 aggregate arithmetic, slots annotated-only, Wilson, confusion, paired point delta/transitions, identity E0/cache aggregate and started/complete receipts, all numeric gates match. SHA agregat `e6f2b54f5672d67abb3cbeebac8cecedcf6f470f6d189ec42d6ac653121f5bb2`. Human_val E3 46/60, F1 .754656 vs E0 .723563, delta +.031093 CI95 [-.016686,.093978] dilaporkan A5; **hasilnya lebih tinggi, tetapi belum pasti**. FE3/42 >2/42, expense recall9/18 tetap di bawah target11/18, new_dev150 FE1/100 >0. Seluruh other gates dan operasional lulus; acceptance konjungtif gagal. E1/E2 juga gagal, sehingga tidak memilih berdasarkan F1 saja. E0 p95 baseline >50 bukan kandidat; E3 model/latency <50ms/SHAP lulus, tidak mengubah kriteria keselamatan.

Hasil akhir hanya angka pengembangan dari 60 kalimat uji yang ditulis manusia, satu penulis; seluruh 120 set lama kini pengembangan, tidak holdout independen. Pengujian dengan penulis di luar tim adalah langkah berikutnya. Tidak mengakses human_val atau private per-row cache, tidak mengevaluasi ulang, tidak fit model. Bootstrap interval paired memerlukan pasangan row; audit hanya titik/range dan metadata dilaporkan, bukan reproduksi independen CI. Bukti `E3_FINAL_REVIEW.json`. Jangan menambahkan model lain untuk mencari hasil positif.
