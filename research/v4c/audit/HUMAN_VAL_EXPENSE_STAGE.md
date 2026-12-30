# Audit recall pengeluaran HUMAN_VAL (V4c, hasil yang tersimpan)

**Ruang lingkup:** 60 kalimat validasi pengembangan, termasuk **18 gold expense**. Audit pascaeksperimen menggunakan agregat yang tersimpan dan cache inferensi E0 yang diotorisasi; tidak ada pelatihan, panggilan model, pembacaan teks input, atau evaluasi ulang. SHA-256 input `74a2305b4c113720d4ce7ca0148b7f226257735baaf7fa6aeff47ee2808fe045`; protokol `42975a1329a0190bcad4f7f071547e06fcd2c6e0af8b93b80f6cae15a5005b12`.

| Tahap (prediksi expense dari 18 gold expense) | E0 | E1 | E2 | E3 |
|---|---:|---:|---:|---:|
| Raw argmax | 12 | ND | ND | ND |
| Setelah threshold | 11 | ND | ND | ND |
| Setelah guard V4 | 9 | ND | ND | ND |
| U1 | 9 | ND | ND | ND |
| U2 | 9 | ND | ND | ND |
| U3 | 9 | ND | ND | ND |
| Ekstraksi | 9 | ND | ND | ND |
| Final HTTP | 9 | 9 | 9 | 9 |

ND = jejak tahap tidak tersimpan, **bukan nol dan bukan bypass**. Keempat eksperimen mencatat 60/60 masukan melalui model. Matriks kebingungan HTTP pada setiap eksperimen memberi distribusi gold expense yang sama: 9 expense, 7 clarify, 2 purchase (recall 50%). Kesamaan distribusi marginal tidak membuktikan bahwa kalimat yang benar/salah sama.

## Di mana penurunan terjadi pada E0?

| Tahap E0 | Expense | Clarify | Purchase | Expense → kelas lain | Kelas lain → expense |
|---|---:|---:|---:|---:|---:|
| Raw | 12 | 4 | 2 | — | — |
| Threshold | 11 | 5 | 2 | 1 | 0 |
| Guard V4 | 9 | 7 | 2 | 2 | 0 |
| U1 | 9 | 7 | 2 | 0 | 0 |
| U2 | 9 | 7 | 2 | 0 | 0 |
| U3 | 9 | 7 | 2 | 0 | 0 |
| Ekstraksi | 9 | 7 | 2 | 0 | 0 |
| HTTP | 9 | 7 | 2 | 0 | 0 |

Semua penyebut dan pasangan E0 adalah 18; tidak ada stage kosong/bypass. Enam dari sembilan kesalahan final sudah muncul pada klasifikasi mentah, satu pengeluaran tambahan menjadi clarify pada threshold, dan dua tambahan menjadi clarify pada guard V4. Tidak ada perubahan label setelah guard V4 pada 18 kasus itu. Jadi masalah terbesar yang **teramati pada E0** sudah ada sebelum threshold; guard V4 menyumbang penurunan terbesar di antara tahap downstream. Ini bukan pembuktian penyebab linguistik atau bug aturan tertentu. Untuk E1–E3, angka tahap antara tidak dapat disimpulkan dari kesamaan recall final atau dari OOF training.

## Bukti dan batas pemulihan

- Agregat HTTP asli: [E0](../../../research/v4c/results/E0/aggregate.json), [E1](../../../research/v4c/results/E1/evaluation/development.aggregate.json), [E2](../../../research/v4c/results/E2/evaluation/development.aggregate.json), [E3](../../../research/v4c/results/E3/evaluation/development.aggregate.json), commit `7ae5ba5b62ac5fe3c727550c1b03ddea16fcbd4a`.
- Cache E0 privat: SHA-256 `d8d65b5eb6fae97909ad276e95fd7b0ee029de92b8763a1671e695698c99a046` sesuai receipt E0. Backup terenkripsi diautentikasi, hash cache cocok, didekripsi dalam memori; keluaran hanya agregat kelas per tahap dan jumlah transisi.
- Implementasi evaluator pada commit yang sama: `research/v4c/evaluate_locked.py:391,394–406` membawa jejak per baris di stdout worker yang ditangkap di memori; `research/v4c/evaluate_development.py:55–61` menghapus rows dari summary dan menyimpan metrics.http saja; baris 163–185 membentuk agregat dan menulis cache hanya untuk E0 (baseline is None), bukan E1–E3.
- Dua arsip kandidat terenkripsi telah diautentikasi dan direktori anggota arsip diperiksa tanpa mengekstrak isinya. Isinya hanya bundle runtime/manifes dan tabel OOF latihan held-new beserta provenance, tidak ada cache jejak validasi kandidat. Angka raw/threshold/guard E1–E3 tidak direkam pada bukti yang tersimpan. Tidak dilakukan pengukuran ulang.
