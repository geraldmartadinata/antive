# Regret Lab: simulasi keputusan algoritmik

Lihat [protokol sebelum eksperimen](PROTOCOL.md). Jalankan dari root repo:

```sh
node research/v5/regret/simulate.cjs /tmp/regret-audit
gzip -n -c /tmp/regret-audit/sessions.csv > /tmp/regret-audit/sessions.csv.gz
sha256sum /tmp/regret-audit/{results.json,summary.csv,sensitivity.csv,sessions.csv.gz}
```

`results.json`: parameter, hash JS aktual, semua 24 sel, statistik per
strategi, per responden, dan enumerasi tepat. `summary.csv`: grafik jumlah
pertanyaan/entropi/MAE dengan interval deskriptif 95% Monte Carlo.
`sensitivity.csv`: hasil enumerasi eksak (tidak perlu interval sampling).
`sessions.csv.gz`: semua 28.800 sesi, berisi ID skenario fiktif, bukan
jawaban mentah atau profil pengguna. Dapat dibuka dengan `gzip -dc`.
Tidak ada data dari set uji terkunci atau pengguna sungguhan.

## Keputusan

Temuan negatif dipertahankan. Produksi tidak menghemat satu pertanyaan:
pada responden matched mean pertanyaan 5,3400 vs fixed 5,3175; shifted
5,3508 vs 5,3300; uniform 5,3842 vs 5,3712 (n=2.400 per kondisi/strategi).
MAE produksi 3,1283 / 3,1267 / 3,6763 poin terhadap referensi algoritmik.
Semua kondisi gagal syarat penghematan >=1 meski MAE <5 secara agregat.
Jangan klaim efisiensi: sebut **urutan pertanyaan berbasis perolehan
informasi**, bukan pertanyaan adaptif yang terbukti lebih efisien.

T7 terkonfirmasi: untuk sepatu tanpa promo, 243 jalur final = satu himpunan
pertanyaan; 30/121 simpul keputusan (24,7934%) memiliki >1 kandidat.
Untuk 5.346 jalur dari delapan skenario, sensitivitas perubahan kategori
berkisar 6,1541–12,8694% setelah mengubah satu bobot +/-1. T8 merupakan
konsekuensi rumus, bukan validasi terhadap perilaku pengguna.

Batas: peluang matched dan shifted berasal dari tabel buatan pada app;
uniform independen juga simulasi, bukan populasi nyata. Referensi
menjawab semua pertanyaan yang memenuhi prasyarat dan eksklusi pada
urutan tetap; bukan gold label. Entropi adalah keyakinan model internal,
bukan kemampuan mendiagnosis orang. Interval deskriptif 95% merupakan
mean ±1,96 standard error antar penjawab sintetis dalam sel tetap; bukan
interval generalisasi ke pengguna nyata. Tidak ada perubahan app.

Artefak dari Node v24.24.0:
- SHA-256 raw sessions CSV: `e4f867f2765e385c5079e4e4b6f00b31d88400a488f5da49003794d523bd009f`
- SHA-256 gzip 298.484 byte: `3158961981d03a4fcdcff34453b3ba385abfe296ab7994aff696cd5192fa2410`
- SHA-256 results: `d2ba94316eca2d220857ec362e817a2d15ee52aa7abf955b3035a13a55880dea`
