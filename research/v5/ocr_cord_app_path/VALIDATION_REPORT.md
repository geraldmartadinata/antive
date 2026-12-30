# CORD-v2 — evaluasi sekunder prapemrosesan browser (validasi)

**Post-hoc, diagnostik pengembangan saja.** Evaluasi ini mengikuti AMENDMENT 2 setelah agregat uji primer sudah tersedia; bukan evaluasi uji CORD baru, bukan rekonstruksi 200 gambar sintetis lama, dan tidak mengganti syarat rilis primer. Tidak ada pengujian split test oleh A2 dalam tahap ini. Model OCR, API dan batas unggahan 4MiB tidak diubah. Ukuran berikut adalah prediksi total pada `draft.price` API setelah **alur frontend yang sebenarnya** (pilih file, preview, consent, resize/crop, JPEG), bukan keputusan pembelian pengguna.

## Bukti operasi

- Exact main `176eb5332d204e23765d06d79ebf6f3573d43a84`; JS asli SHA256 `a212a8664926c826f49192ef7aad9221fcceafdaac158f0eb23ea0950c949280`.
- Headless Chromium 151.0.7922.34, Playwright1.62.0, bukti release resmi dan binary hash pada `browser_install_receipt.json`. Browser actual versi diperiksa. Wrapper A1 asli melarang egress, ORT telemetry dimatikan sebelum inisialisasi, route browser ditangani lokal tanpa server/third-party.
- Smoke gambar fiktif: total Rp12.345 tepat, HTTP200, satu POST setelah consent; JPEG yang benar-benar dikirim 23.852 byte. Negatif sintetik >12MiB ditolak pada preview sebelum POST, 0 request. Exit0. Tidak ada data CORD di smoke.
- Source-only harness dibekukan di commit lokal `31ac133c88442e72afe3455cd71df22c64d1dd1f` sebelum inference. A6 review pra-inference lulus. Satu pemindaian serial, 100/100 unit validation selesai, tidak diulang, no test.

## Hasil validation subset yang ditetapkan sebelumnya

20 struk dari validation resmi (ordinal fixed seed), 5 kondisi per struk, seluruh 20 memiliki anotasi total yang memenuhi kriteria primer. Tidak merepresentasikan seluruh 100 validation. Denominator 20 per kondisi; kegagalan app atau API tetap masuk denominator sebagai kosong dan dicatat terpisah.

| Kondisi | Benar | Kosong | Salah | Benar (Wilson95%) |
|---|---:|---:|---:|---|
| Asli | 11 | 8 | 1 | 55% (34,2–74,2%) |
| Resolusi 40% | 12 | 8 | 0 | 60% (38,7–78,1%) |
| Buram | 13 | 6 | 1 | 65% (43,3–81,9%) |
| Miring +5° | 12 | 6 | 2 | 60% (38,7–78,1%) |
| Simulasi foto | 14 | 5 | 1 | 70% (48,1–85,5%) |
| Gabungan | 62 | 33 | 5 | 62% (43–81%; bootstrap cluster) |

Tidak ada app rejection, API rejection, error runtime, atau duplikat SHA gambar asli pada subset validation ini. Lima prediksi salah berasal dari jalur model/aturan, bukan penolakan transport. Interval gabungan menggunakan 5.000 bootstrap dengan unit struk (lima kondisi bersama-sama), bukan mengasumsikan 100 struk independen. Ketidakpastian besar; jangan menarik simpulan keunggulan dari angka kelompok kecil.

Hash agregat validation `19da3015a1180f4777b979138b266fe796f131ca372cddf979b70f1b89bfca5b`. Lihat `VALIDATION_AGGREGATE.json` untuk metrik lengkap, bootstrap95 dan provenance. Hasil uji sekunder baseline+candidate **belum dijalankan**; wajib menunggu parser kandidat primer dibekukan dan persetujuan koordinator terpisah. 

## Diagnostik berpasangan raw API dan browser→API (validation saja)

A4 menyelesaikan 500 unit validation raw API asli; hanya 100 status dan hash transformasi dari subset tetap yang digunakan secara privat untuk perbandingan ini. Semua 100 transform SHA256, mask eligible, commit aplikasi, SHA kode OCR, 11 dependensi, dan tiga model ONNX cocok. Empat pin dependensi yang belum dicantumkan pada metadata awal A4 dilengkapi dari pemeriksaan `importlib.metadata` atas runtime beku yang sama, tanpa menjalankan OCR lagi. Metadata awal SHA256 `73e163497a90f51eb924cb1049694a521efc738dbc508fac78b79f16a6eb72fe`; metadata normalisasi `d551edccce4ae2bc005184cd57fdc81b195255b2364f7f3923529ce793b0da38`, tersedia sebagai `VALIDATION_RAW_PROVENANCE.json`. Status per unit tetap privat; hash proyeksi `43ebb14f5904b378b2f7475cbe3f612758f5c4df098be5c517bfad789589c40f`.

| Kondisi | Benar raw API | Benar browser→API | Selisih browser−raw (CI95 paired) |
|---|---:|---:|---:|
| Asli | 13/20 | 11/20 | −10 pp (−25–0) |
| Resolusi 40% | 12/20 | 12/20 | 0 pp (−15–15) |
| Buram | 14/20 | 13/20 | −5 pp (−15–0) |
| Miring +5° | 12/20 | 12/20 | 0 pp (−15–15) |
| Simulasi foto | 14/20 | 14/20 | 0 pp (0–0) |
| Gabungan | 65/100 | 62/100 | −3 pp (−13–4) |

Raw→browser: kosong 29→33 (+4 pp, CI −3–14), salah 6→5 (−1 pp, CI −3–0). Selisih keseluruhan masih mencakup nol; subset kecil ini tidak membuktikan bahwa prapemrosesan browser meningkatkan atau menurunkan akurasi di populasi. Tidak ada perubahan parser, model, ambang, atau keputusan rilis berdasarkan diagnostik ini. A4 tidak menerima metrik browser. Hasil `VALIDATION_PAIRED_DIAGNOSTIC.json` SHA256 `5f67fc44fa711e49a22f8e48b38b5a386a378a7ed52b3529cdfb7b972efd76bf`. Reproduksi dengan `compare_validation_diagnostic.py`, namespace offline dan dua jurnal status validation privat pada lingkungan beku; skrip menolak pasangan atau provenance yang tidak cocok dan hanya menulis agregat.
