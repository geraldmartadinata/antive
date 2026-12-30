# Patch parser terpisah — setelah eksperimen V4c

**Belum diterapkan pada production, PR #8, atau runtime E0–E3.** Patch aplikasi bersumber dari exact V4-fixes `c359c31559994da42b400b2b0e9afc6de024addc` dan siap direview setelah eksperimen. Tidak melatih model, tidak mengubah bobot/ambang, tidak memakai human_val atau uji terkunci. Hasil pada patch ini bukan hasil E0–E3.

Tiga perbaikan yang diminta pemilik:
- Kalimat "uang gua tinggal 210 ribu, bantuin gua buat planning dong" → klarifikasi, nama kosong, harga kosong, alasan `saldo_bukan_harga`. Dana tersisa bukan harga barang; bila penawaran berbeda jelas, mis. saldo 210rb dan tas 120rb, hanya 120rb menjadi harga.
- "baterai 74rb masuk daftar beli minggu depan" → item **Baterai**, harga Rp74.000; waktu pembelian bukan nama barang.
- "beliin gua kopi 20rb dong" → item **Kopi**, harga Rp20.000; kata ganti penerima bukan nama barang. Tidak mempromosikan status ambigu menjadi pengeluaran.

Parser hanya memisahkan frasa saldo yang langsung bersebelahan dengan nominal dan konteks daftar setelah harga; menghapus kata ganti penerima hanya pada verba benefaktif. Draf tetap meminta konfirmasi, tak menulis transaksi. Perbaikan saldo juga berlaku ketika pemuat model gagal; panel SHAP V4 mencatat alasan kebijakan draf dan label final konsisten.

## Bukti

- Enam tes kontrak HTTP baru lulus: contoh pemilik + kontracontoh sintetis, harga penawaran terpisah, pembelian biasa, tanpa nama, fallback model, dan SHAP.
- Python: **115 lulus + 1 skip opsional demo XGBoost**, 116 total, exit0; Node **22/22**.
- Empat set pengembangan/historis aktual, **886 baris / 1.772 HTTP**. Tidak ada perubahan label, harga atau penambahan false-expense. Seluruh SHAP 886/886 sesuai label dan aditif. Tujuh item berubah (enam pada old150, satu recovered466): audit manual terhadap tujuh perubahan terbuka mengonfirmasi penghilangan frasa waktu atau pelaku dari nama barang; tidak ada perubahan harga. Bukan skor slot keseluruhan karena anotasi slot tidak lengkap.

| Set | Correct sebelum/sesudah | Macro-F1 sebelum/sesudah | False-expense sebelum/sesudah | Item berubah | Price berubah |
|---|---:|---:|---:|---:|---:|
| old150 | 132/150 → 132/150 | .8800 → .8800 | 0/100 → 0/100 | 6 | 0 |
| recovered466 | 416/466 → 416/466 | .8939 → .8939 | 0/311 → 0/311 | 1 | 0 |
| U3 120 | 118/120 → 118/120 | .9833 → .9833 | 0/80 → 0/80 | 0 | 0 |
| new dev150 | 111/150 → 111/150 | .7464 → .7464 | 0/100 → 0/100 | 0 | 0 |

Model SHA-256 `e8271d20c0f372944a4e50b33a3eea2444093e221257714a356b322007858032`; background `91fe00408f3dde689926de62dda0a59745e3a97db6439a718af96130995ce9b3` dan ambang expense .55/purchase .70 identik. Pin V4 asli pada source extractor tidak berubah; tes HTTP menggunakan pemuat model asli tanpa overlay. Tidak ada deployment.

## Reproduksi

Gunakan repo dengan commit sumber data terbuka `6f01b7cc611e564c0064b6a7cf629c8bd0623781`. Ambil patch dari branch penelitian ini, bukan dari branch production.

```bash
git fetch origin ml-v5 ml-v5-a4 v4-fixes
git worktree add --detach /tmp/antive-parser-base c359c31559994da42b400b2b0e9afc6de024addc
git worktree add --detach /tmp/antive-parser-patch c359c31559994da42b400b2b0e9afc6de024addc
git show origin/ml-v5-a4:research/v4c/parser_fixes/application.patch >/tmp/antive-parser.patch
git show origin/ml-v5-a4:research/v4c/parser_fixes/open_replay.py >/tmp/antive-parser-replay.py
cd /tmp/antive-parser-patch
git apply --check /tmp/antive-parser.patch
git apply /tmp/antive-parser.patch
python -m unittest discover -s tests -v
node --test tests/*.cjs
python /tmp/antive-parser-replay.py --base /tmp/antive-parser-base --fixed /tmp/antive-parser-patch --output /tmp/antive-parser-aggregate.json
```

Patch SHA-256 `6df9452a91065f38491fd6399c624be5ad8ef5034ee438ff1cf219a5af796e66`; clean exact base application and byte equality verified. Agregat [open_aggregate.json](open_aggregate.json) berisi identitas fixture dan hitungan, tanpa teks atau prediksi per baris. Jangan merge atau gunakan patch untuk mengubah hasil E0–E3; review aplikasi terpisah setelah eksperimen.
