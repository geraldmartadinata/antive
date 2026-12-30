# A6 · audit independen M0 (tanpa pelatihan)

**Baseline:** `0dce08a619627cc749bdd462251b762d2e6179aa`, yang membawa `main` `65cabdb553c9c162741453dcf3ae2f29c1e6fa25` dan dua commit audit/FX. Python 3.12.16, FastAPI 0.141.1, HTTPX 0.28.1, Pydantic 2.13.4, Node 24.24.0. Fixture historis sudah terbuka; bukan set terkunci baru. Semua permintaan HTTP lokal stateless menghasilkan draf dan tidak menulis transaksi. Tidak ada pelatihan, sumber pengguna nyata, atau akses set terkunci.

Hipotesis sebelum replay: hasil T2/T5/T7/T8/T9/T10 dapat direproduksi dari kode dan fixture publik. T3/T4 hasil model ulang menunggu G1; jangan melatih ulang sebelum G1. Interval proporsi Wilson dua sisi 95% (`z=1.959963984540054`); perbedaan macro-F1 di sini adalah deskriptif pada set terbuka, bukan klaim generalisasi. HTTP memakai tanggal 2026-12-26 dan referensi FX V4 18 Desember yang dibekukan; probe dolar memakai referensi cabang 24 Desember pada tanggal uji yang sama. Production smoke 30 Desember memakai kondisi live. Tidak mengubah jam atau FX production.

## Cara mereproduksi

```sh
python -m pip install -r backend/requirements.txt
PYTHONDONTWRITEBYTECODE=1 python -m research.v5.audit.replay_v4 > /tmp/replay-v4.json
node research/v5/audit/replay_regret.cjs > /tmp/replay-regret.json
PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -v
node --test tests/test_impulse_reflection.cjs tests/test_receipt_ocr.cjs
```

Jalankan skrip replay terhadap kode baseline, bukan versi setelah patch; kolom `base_commit` mencatat HEAD yang dijalankan (commit QA hanya menambah skrip dan dokumen sehingga logic baseline sama). JSON memuat setiap ID fixture, tahap dan prediksi, tidak memuat set terkunci. `PRODUCTION_SMOKE.json` berisi bukti tiga permintaan live terbatas, yang dapat diulang hanya menggunakan contoh fiktif. Perintah `git rev-list --objects HEAD` mencari exact nama artefak historis; tidak membuktikan semua arsip eksternal hilang.

| Temuan | Status | Bukti dan batas |
|---|---|---|
| T1 | TERVERIFIKASI terbatas repo | `git ls-files`, `git rev-list --objects HEAD`: tidak ada `fit.csv`, `predictions_dev.csv`, `intent.jsonl`, `train_v4.py`, `ocr_eval.py` pada reachable history checkout. Korpus lama 500/100/150 saja, SHA-256 `8cd2f7a48d880f0eb24d8d30a6eb1c1765887804965e5a86430037c845837a03`. V4 bobot `e8271d20c0f372944a4e50b33a3eea2444093e221257714a356b322007858032`; SHAP background `91fe00408f3dde689926de62dda0a59745e3a97db6439a718af96130995ce9b3`. A1 menelusuri arsip eksternal; kesimpulan hilang global masih TIDAK DIKETAHUI. |
| T2 | TERVERIFIKASI | 150 fixture terbuka: raw 138/150 F1 .919663; ambang 138/150 .920699; V4 gate saja 133/150 .887691; guard lengkap U3 langsung 132/150 .8800197; HTTP 126/150 .841037. Jangan menyamakan gate V4 dengan guard U3; guard sebelum FX memakai semua 150, trace HTTP U3 hanya 144 yang mencapai model. HTTP 0/100 salah expense; CI Wilson upper .0369935. |
| T3 | TERVERIFIKASI parsial | SHAP absolut per blok diukur dengan margin raw top versus runner-up pada 150 fixture: karakter 3.2793%, kata 4.3915%, ordered cue 25.5901%, konteks 24.2041%, event 42.5350%; tiga blok buatan tangan 92.3292%. Agregasi `sum(abs(phi_target_block - phi_foil_block))`, bagi jumlah seluruh blok. Bukan ablasi dan tidak membuktikan kausalitas. Eksperimen 500-row F1 .48/.93/.93 TIDAK DIKETAHUI sampai fit G1. Git `--follow`: fixture publik pertama tercatat e0adce5 2026-12-06, `signals.py` pertama tercatat 99475c5 2026-12-19. Ini membuktikan urutan publikasi, bukan apakah penulis melihat fixture sebelumnya, sehingga akses aktual TIDAK DIKETAHUI. |
| T4 | TIDAK DIKETAHUI angka tepat | Tidak melakukan fit. 750 row lama punya kolom `scenario`, beberapa baris per template. Random split berpotensi membagi turunan template; protokol V5 wajib family split. Reproduksi .99/.48 baru setelah G1. |
| T5 | TERVERIFIKASI | Raw score clarify: sneakers .955970; serum .993511; motor .981349; HTTP semuanya clarify. Softmax belum dikalibrasi; bukan confidence terukur. |
| T6 | TERVERIFIKASI parsial | Wilson upper 0/48 = .0741001, 0/100 = .0369935, 0/80 = .0458181. Selisih hit benar V4/V4b (61 vs 62 dari 72) tidak cukup untuk klaim unggul; angka historis belum dapat direplay tanpa artefak A1. |
| T7 | TERVERIFIKASI | 243 terminal paths sepatu tanpa promo, satu himpunan pertanyaan lima tujuan, dua urutan; 30/121 decision nodes multi-candidate = .2479339. `rank` menggunakan scoreFor tetapi `impulseBreakdown` menghitung jawaban dan bobot langsung, tanpa posterior. |
| T8 | TERVERIFIKASI parsial | Menahan semua jawaban selain urge: +43 untuk quiet→strong di 162/243 jalur non-urgent; +0 di 81 urgent. Indeks berbobot 3:2:1:1, maksimum urge 43 poin pada skenario ini. Mean historis 28,2→71,9 tidak direplay karena skenario laporan tidak lengkap; formula menjelaskan arah, bukan outcome manusia. |
| T9 | TERVERIFIKASI | Lima disagreement `expense` panel → `clarify` HTTP dari 150 fixture (144 punya panel): dua kasus transaksi campuran, tiga nota/lunas, termasuk helm. Skrip audit menyimpan ID dan bukti. |
| T10 | TERVERIFIKASI | Enam fixture `dong` terkendala FX dan contoh live synthetic masih clarify. `mau beli jaket 50 dolar` kehilangan item, FX ambiguous_currency (jangan berasumsi USD); `mau beli jaket USD 50` di production tanggal cek stale, `reference_out_of_date`, tidak boleh memaksa nominal. |

**Catatan:** T2 menggunakan label dan template lawas, bukan definisi label V5 yang baru. Jangan mencampur angka historis dengan hasil V5. Regret paths hanya pengujian program. Belum ada bukti model menurunkan belanja impulsif / risiko nyata.
