# Pemeriksaan independen assignment OOF V4c E1

**PASS 19/19** sebelum fitting. Skema `StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=1216)` direkonstruksi dengan sklearn 1.8.0 dari hanya fit V4 historis + human_dev + korpus AI. Tidak mencetak atau memublikasikan plan rows, data manusia mentah, maupun prediksi; tidak memanggil model fit.

- Byte-identical full plan SHA `4764a69abfa79b49f3f49e927d1a9ea87635e92b00648d25d4c6c9336aed8a75`, selection plan SHA `e6d4bbbb2a2723a61d749f0c134f2614224b357c8aabe9d07f9af9bf72df4b4b`.
- Canonical fit SHA `95d8727e34e20eac6b28aa45d3766cc78571b1bbbd78cde9d3d7ceb13af56252`, manifest SHA `a74a0547770921b344ef463798d5c682cefe83dd900096c6d0e0bbc7300f2c6b`. Semua source hash cocok, termasuk legacy4.089, 60 dev, 647 AI. Runner source hash, protocol SHA, runtime exact commit `c359c31559994da42b400b2b0e9afc6de024addc`, core/signals/model/background SHA cocok.
- 4.796 fit penuh, 707 baris baru / 240 family. Setiap family baru utuh pada tepat satu fold. Seluruh legacy 4.089 fold0 tetap train di semua fold. Semua row ID unik; hanya row baru held-out menjadi selection plan, tidak memasukkan skor in-sample legacy.
- Pada checkout pelatih, tidak ada `human_val.csv` atau combined raw source `kalimat-manusia-120.csv`; kode `checked_csv` memaksa whitelist tiga sumber dan SHA, menolak symlink. Data manusia tidak terbit dalam audit ini.

| Fold | Held purchase | Held expense | Held clarify | Held n | Train n (termasuk legacy) |
|---|---:|---:|---:|---:|---:|
| 1 | 48 | 45 | 47 | 140 | 4656 |
| 2 | 47 | 47 | 47 | 141 | 4655 |
| 3 | 46 | 49 | 48 | 143 | 4653 |
| 4 | 47 | 45 | 48 | 140 | 4656 |
| 5 | 47 | 48 | 48 | 143 | 4653 |

Lulus kriteria rencana prefit; fitting hanya atas otorisasi koordinator. Ini bukan evaluasi atau bukti kualitas model. E2 harus reuse assignment exact, hanya perubahan fitur yang dipin. Ulangi pemeriksaan hash per fold, lalu A5 secara terpisah mengukur HTTP OOF; human_val tetap A5 satu kali per eksperimen.
