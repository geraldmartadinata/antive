# E3: ambang terpilih dari OOF, tanpa fit baru

Protokol beku SHA-256 `42975a1329a0190bcad4f7f071547e06fcd2c6e0af8b93b80f6cae15a5005b12`. Tepat 707 contoh pengembangan held-new (60 kalimat pengembangan manusia, 647 sintetis bahasa sehari-hari), 240 keluarga, lima fold. Tidak ada data human_val/locked pada pemilihan ini. E0/E1/E2 membandingkan ID/gold/family/fold yang sama, E0 label identik per baris dan prediksi E0 SHA sama. Semua 441 pasangan cutoff memenuhi batas FE <=6 pada data OOF ini. Ambang asli expense .55, purchase .70; source E1 terpilih berdasarkan expense recall, bukan hasil validasi.

| Model (HTTP OOF) | Benar | Expense recall | FE / nonexpense | Macro-F1 |
|---|---:|---:|---:|---:|
| E0 | 574/707 | 174/234 | 6/473 | .8172592957 |
| E1 asli | 591/707 | 175/234 | 6/473 | .8402145292 |
| E2 asli | 591/707 | 174/234 | 6/473 | .8400062550 |
| E3 cache | 598/707 | 175/234 | 6/473 | .8490167264 |

E3 memilih expense **.60**, purchase **.50**; T=1, tidak mengganti bobot. Batas FE Wilson 95% [0.005826,0.027395] untuk 6/473. ΔF1 E3−E0 +.03175743, CI95 paired family bootstrap [+.018503,+.046246], Δ expense recall +1/234 dengan CI [0,+.0132743], n=5.000 replikasi valid. Metrik ini merupakan pemilihan pada OOF, bukan bukti independen. Batas keras jumlah salah catat adalah biaya keputusan yang dipra-tetapkan, bukan matriks biaya baru. Kenaikan macro-F1 terutama karena recall purchase (201/235 vs E0 175/235), bukan kenaikan expense recall yang besar.

- [Ringkasan agregat](selection_summary.json), [grid lengkap gzip](selection.json.gz). Uncompressed SHA `075ec56be7764d37e41396c0281e31ad35c2576108f75d414edead5212388aaa`, gzip SHA `ba50512947b043170268ff7d235c108a221e5d35278243adacbf6149de9f29fd`. Tidak ada ID, teks atau prediksi individual dalam laporan.
- A5 melaporkan 707/707 direct HTTP parity pada semua fold E1 di ambang terpilih; receipt agregat SHA `1c092a5363686631d94677c7d3d18d43499938c8a11d1c3b3829c4175ccd3654` akan diarsipkan terpisah. Ringkasan seleksi dibuat sebelum parity, maka status pending adalah snapshot historis, tidak dipalsukan.
- [Receipt ekspor](export_receipt.json), exact model E1 hanya berubah literal threshold dan background `model_sha256`. Model E3 SHA `b3e330a76f92680829e4d4a6c521317eda5285f1cc848bbdca843cf87bf9ef69`, bg `7c258b7375b72a917870d08e47b480d5bf8b908d9922c4a39c1062b5c63881d3`, manifest `7ac3484fa293af6aa3a03a885370e61818fb801faae3961003044d32a7db10f9`. Semua fitur/IDF/koefisien/intercept/mean/fit hash identik; tidak ada fit baru. ZIP `a90fe78acbb0747c20b3058903c66f2c87d96ebe8ee7dfd80b3b4201fad4bdef` 1.400.785 B, tiga member; A6 audit independen strict diff dan ZIP 14/14 lulus; 36.870 vocabulary key yang sudah ada tetap identik dan pattern scan nol. [ZIP safe](safe_artifacts/final-safe.zip) berisi tiga member saja.
- A5 menyelesaikan validasi lima-set E3 sekali pada snapshot terpisah. E3 gagal batas rilis: human_val macro-F1 .754656 (Δ .03109, CI95 [−.01669,.09398]), expense recall .50 tetap, FE3>2 baseline, dan FE1>0 pada dev150 V5. Tidak memenuhi kenaikan recall 10 poin maupun no-increase FE. Seluruh kandidat ditolak; V4 dipertahankan. Tidak mengulang human_val, tidak retuning, tidak deploy. Saat proses E2 timing, ada kemungkinan overlap CPU ~3 detik dari selector A3 sebelum permintaan isolasi diterima; tidak melakukan ulang evaluasi E2. 

Reproduksi dari **metadata OOF privat yang tersedia pada evaluator** (bukan human_val/locked):
```bash
python -m research.v4c.select_e3 --protocol docs/ai/V4C_PROTOCOL.md \
  --e1-plan <E1-selection-plan> --e1-replay <E1-OOF-replay> --e1-provenance <E1-provenance> \
  --e2-plan <E2-selection-plan> --e2-replay <E2-OOF-replay> --e2-provenance <E2-provenance> \
  --output <new-output-folder>
python -m research.v4c.export_e3 --source <verified-E1-candidate-dir> \
  --selection-gzip research/v4c/results/E3/selection.json.gz \
  --output <new-E3-candidate-dir> --archive <new-final-safe.zip>
```
Wrapper select_e3 menjalankan kembali perhitungan deterministik OOF setelah semua timing selesai, exit0 dan hasil gzip byte-identik SHA ba50512947b043170268ff7d235c108a221e5d35278243adacbf6149de9f29fd. Ini pemeriksaan bukti OOF, bukan validasi manusia atau eksperimen tambahan. Selector 14/14 tes metadata lulus. A6 independen memeriksa 441 grid/441 FE dan rank exact, 14/14 strict diff/ZIP; bukti agregat/file audit tersimpan terpisah. Rujukan sumber dan kontrak: [threshold decision](../../THRESHOLD_DECISION.md).
