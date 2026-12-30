# Perbaikan aplikasi V4: bukti sebelum/sesudah

**Perbaikan siap ditinjau, bukan izin rilis.** Kandidat aplikasi yang diuji: `76a2bdbfd07fba73a2394f55c48d8952074669e5`; pembanding produksi: `65cabdb553c9c162741453dcf3ae2f29c1e6fa25`. Tidak melatih ulang, tidak membawa V5, tidak mengubah model V4, ambang, FX snapshot, atau logika tenor.

Perubahan:
- Partikel percakapan "dong" bukan mata uang VND. Angka polos yang berdampingan dengan dong, VND eksplisit atau Vietnam tetap meminta konfirmasi.
- Nama barang dipisahkan dari interjeksi dan pendahulu pembiayaan; dalam draf FX yang belum aman hanya frasa barang eksplisit digunakan, bukan harga atau transaksi yang ditebak.
- Panel SHAP memakai input normalisasi yang sama dan mengembalikan jejak ambang, V4, U1, U2, U3, keputusan draf. SHAP linear hanya menjelaskan margin model; kebijakan sesudah model dicatat sebagai aturan, bukan SHAP. Jalur tanpa model tidak membuat SHAP.
- OCR meluruskan koordinat untuk pengelompokan baris dari sudut tepi teks yang konsisten, mempertahankan geometrinya di layar; tidak mengubah OCR recognition. Dua gambar demo sintetis mengganti contoh sebelumnya dan diberi penanda fiktif.

## Uji intent dengan endpoint HTTP aktual

Empat set terbuka, total 886 kalimat (1.772 permintaan berpasangan); bukan holdout, bukan evaluasi baru bahasa manusia. Fixture dibaca dari Git object sumber `6f01b7cc611e564c0064b6a7cf629c8bd0623781`, dicocokkan dengan SHA-256, urutan dan jumlah kelas. Tanggal evaluasi 26 Desember 2026, FX snapshot 18 Desember 2026 tetap sama pada kedua sisi; kurs kedaluwarsa harus meminta konfirmasi. Client ASGI lokal, soket/DNS dinonaktifkan. Seluruh draf meminta konfirmasi dan tidak menulis transaksi.

| Set | Akurasi sebelum → sesudah | Macro-F1 sebelum → sesudah | Recall pengeluaran | Salah jadi pengeluaran sebelum → sesudah | Membaik / memburuk |
|---|---|---|---|---|---|
| Lama (150) | 126/150 → 132/150 | 0,8410 → 0,8800 | 64,0% → 70,0% | 0/100 → 0/100 | 6 / 0 |
| Dev pulih (466) | 410/466 → 416/466 | 0,8817 → 0,8939 | 82,6% → 83,2% | 0/311 → 0/311 | 6 / 0 |
| U3 (120) | 117/120 → 118/120 | 0,9751 → 0,9833 | 97,5% → 97,5% | 0/80 → 0/80 | 1 / 0 |
| Dev V5 (150) | 111/150 → 111/150 | 0,7464 → 0,7464 | 68,0% → 68,0% | 0/100 → 0/100 | 0 / 0 |

| Set | Recall rencana sebelum → sesudah | Recall klarifikasi sebelum → sesudah | SHAP label sesuai/skor model sebelum → sesudah |
|---|---|---|---|
| Lama | 88,0% → 94,0% | 100% → 100% | 139/144 → 150/150 |
| Dev pulih | 89,7% → 92,9% | 91,7% → 91,7% | 447/460 → 466/466 |
| U3 | 97,5% → 100% | 97,5% → 97,5% | 114/118 → 120/120 |
| Dev V5 | 60,0% → 60,0% | 94,0% → 94,0% | 145/150 → 150/150 |

Semua set lulus batas jumlah kesalahan pengeluaran; 13 jawaban membaik, nol memburuk, 873 label identik, nol salah menjadi salah berbeda. SHAP aditif dan cocok dengan keputusan HTTP pada 886/886 draf akhir. Sebelum perbaikan 872/872 aditif tetapi hanya 845/872 label cocok. Perubahan FX status: 6+6+2+0, tidak ada perubahan label salah selain 13 perbaikan di atas. Tidak ada bukti dari sini bahwa model menggeneralisasi ke pengguna nyata.

**Konflik panduan label:** set lama tidak diubah. Contoh keluarga label pengeluaran lama dengan status lunas lewat transfer namun tanpa pihak pembayar terverifikasi mempunyai potensi konflik dengan panduan V5 (clarify jika pemilik uang tidak jelas); tiga baris lama berlabel expense dengan pola tersebut. Set dev pulih memiliki beberapa kalimat dengan riwayat batal/gagal dan tindakan selanjutnya eksplisit; pembacaan satu peristiwa terakhir versus peristiwa campuran dapat berbeda. Semua skor memakai label historis tanpa relabel. Ini catatan konflik, bukan adjudikasi ulang semua set.

## Artefak dan tes

- V4 `antive/ai/ml/antive_intent/model_v4.json` SHA-256 `e8271d20c0f372944a4e50b33a3eea2444093e221257714a356b322007858032` identik.
- Background SHAP `antive/ai/explain/background.json` SHA-256 `91fe00408f3dde689926de62dda0a59745e3a97db6439a718af96130995ce9b3` identik.
- Ambang `expense=0.55; purchase=0.7` identik.
- Python 3.13.5: 110 tes, 109 lulus, 1 skip bawaan (artefak demo XGBoost opsional belum terpasang), exit 0. Suite hanya aplikasi; tes penelitian V5 tidak ikut branch ini.
- Node: 22/22, exit 0. Uji OCR koordinat sintetis mencakup 0°, ±2°, ±5°, ±10°, geometri display asli, dan abstain bila bukti tidak konsisten.
- RapidOCR 3.10.1, ONNX Runtime 1.32.0, Pillow 12.3.0: tiga uji HTTP invoice fiktif nyata, 3/3 total benar, dua item demo cocok, `cache-control: no-store`; tanpa consent 403. Bukan klaim akurasi struk nyata. Hash kedua JPEG cocok dengan generator fiktif, tidak ada struk pribadi baru; sejarah lama tidak ditulis ulang.

## Reproduksi

Dari clone yang mempunyai commit sumber di atas (fetch `origin ml-v5` bila belum ada), buat checkout bersih produksi dan kandidat tepat. Contoh dari clone kandidat:

```bash
git fetch origin ml-v5 v4-fixes
git worktree add --detach /tmp/antive-v4-baseline 65cabdb553c9c162741453dcf3ae2f29c1e6fa25
python -m unittest discover -s tests -v
node --test tests/*.cjs
python research/evaluate_v4fix.py --repo . --baseline /tmp/antive-v4-baseline --fixes . --output /tmp/v4fix-open-regression.json
python -m research.smoke_v4fix_ocr
```

Hasil JSON agregat: [open_regression.json](../../research/v4fix_results/open_regression.json), [ocr_smoke.json](../../research/v4fix_results/ocr_smoke.json). Tidak ada teks uji manusia, baris prediksi, data latihan/model V5, atau kredensial dalam branch ini. `main` dibiarkan pada commit produksi. Tidak ada pemanggilan deployment/promosi manual. Integrasi Git Vercel dapat membuat preview otomatis; status GitHub Vercel pada commit aplikasi sukses tetapi endpoint Vercel project belum terjangkau (404), sehingga target preview tidak diverifikasi mandiri. PR harus tetap tidak di-merge sampai pemilik menyetujui.
