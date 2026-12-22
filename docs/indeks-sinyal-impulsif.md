# Indeks sinyal impulsif

Indeks di halaman hasil sekarang memakai semua jawaban Regret Lab yang berkaitan dengan belanja impulsif, bukan hanya "Seberapa ingin kamu beli sekarang?". Kodenya ada di `impulseBreakdown` pada `design/antive-v2/regret-lab.js`.

## Masalah sebelumnya

Pada versi 2, indeks langsung mengikuti satu jawaban: tidak terlalu ingin = 0%, cukup ingin = 50%, sangat ingin = 100%. Sepatu yang baru terpikir hari ini tetap mendapat 0% kalau pengguna memilih "Tidak terlalu ingin".

## Dasar dari penelitian

- Belanja impulsif punya dua unsur inti: kurangnya rencana dan pertimbangan, serta reaksi emosional seperti dorongan kuat untuk membeli. [Verplanken dan Herabadi 2001](https://doi.org/10.1002/per.423) (tidak dibaca penuh). Karena itu dorongan dan rencana mendapat bobot terbesar, dan salah satunya saja tidak cukup untuk nilai tinggi.
- Meta-analisis atas 231 sampel menemukan rangsangan harga berhubungan dengan belanja impulsif (r = 0,27). [Iyer dkk. 2019](https://doi.org/10.1007/s11747-019-00670-w). Karena itu tekanan promo atau tren ikut dihitung.
- Meta-analisis yang sama menemukan ketersediaan waktu dan uang juga berhubungan positif (r = 0,28). Harga mahal atau dana yang kurang bukan tanda impulsif, jadi keduanya tetap di hitungan anggaran.
- Motif utilitarian juga berhubungan positif (r = 0,36). Kebutuhan bukan bukti bahwa pembelian tidak impulsif, jadi bobot bagian kegunaan kecil.
- Untuk gabungan beberapa indikator, bobot sederhana dengan arah yang benar biasanya cukup baik ketika belum ada data untuk melatih bobot. [Dawes 1979](https://doi.org/10.1037/0003-066X.34.7.571).

Penelitian ini mendukung **apa yang dihitung dan arahnya**. Angka bobotnya sendiri adalah keputusan tim, mengikuti perbandingan dorongan : rencana = 3 : 2 pada indeks versi 1. Bobot ini belum diuji pada pengguna nyata.

## Cara menghitung

| Bagian | Bobot | Pertanyaan |
| --- | ---: | --- |
| Seberapa ingin membeli | 3 | `urge` |
| Rencana sebelumnya | 2 | `planning` |
| Kegunaan dan perbandingan | 1 | `device_condition`, `productivity`, `first_use`, `need`, `existing_alternative`, `identity`, `alternatives` |
| Tekanan promo atau tren | 1 | `trend_survives`, `promo_persists`, `deadline` |

1. Setiap jawaban bernilai 0, 0,5, atau 1. Makin tinggi, makin impulsif.
2. Kalau satu bagian punya beberapa pertanyaan, nilainya dirata-rata.
3. Indeks = jumlah (bobot × nilai) ÷ jumlah bobot dari bagian yang ditanyakan × 100. Poin tiap bagian dibulatkan supaya jumlahnya selalu sama dengan indeks.

Bagian yang tidak ditanyakan tidak dihitung, jadi tidak menaikkan atau menurunkan indeks. `funding` dan `payment` tidak masuk indeks.

Batas kategori tidak berubah: rendah sampai 30, sedang sampai 60, tinggi di atas 60.

## Kebutuhan mendesak

Pembelian yang tidak direncanakan belum tentu impulsif, misalnya sepatu yang rusak hari itu. Karena itu Regret Lab selalu mulai dengan pertanyaan `replacement`: "Apakah ... untuk mengganti yang rusak atau hilang?"

- **Ya, dan tidak punya pengganti:** dorongan dan rencana tidak menambah poin, dan hasilnya ditandai "Kebutuhan mendesak". Tekanan promo, kegunaan, dan perbandingan tetap dihitung, jadi indeksnya paling tinggi 28%.
- **Ya, tapi masih ada yang bisa dipakai**, atau **Bukan:** dihitung seperti biasa.

Untuk ponsel, pertanyaan ini tidak diajukan karena kondisi ponsel sudah ditanyakan. Ponsel dianggap kebutuhan mendesak kalau rusak, terganggu, atau belum ada, dan dibutuhkan untuk tugas penting.

Jawaban ini berdasarkan kejujuran pengguna dan tidak diverifikasi.

## Contoh untuk sepatu

| Dorongan | Jawaban lain | Dulu | Sekarang |
| --- | --- | ---: | ---: |
| Sangat ingin | Direncanakan, ada jadwal pakai, sudah membandingkan | 100% | 43% |
| Sangat ingin | Sama, tapi baru terpikir hari ini | 100% | 72% |
| Sangat ingin | Sepatu rusak hari ini, tidak ada pengganti, ada jadwal pakai | 100% | 0% (Kebutuhan mendesak) |
| Sangat ingin | Semua jawaban impulsif | 100% | 100% |
| Tidak terlalu ingin | Semua jawaban lain impulsif | 0% | 57% |
| Tidak terlalu ingin | Semua jawaban lain tenang | 0% | 0% |

Tes memeriksa semua jalur pertanyaan yang mungkin untuk delapan contoh pembelian: di luar kebutuhan mendesak, "Sangat ingin" saja tidak pernah menghasilkan kategori rendah, dan "Tidak terlalu ingin" tidak pernah menghasilkan kategori tinggi.

## Data lama

Pemeriksaan yang sudah tersimpan (versi 1 dan 2) tetap menampilkan indeks aslinya. Rumus baru hanya dipakai untuk pemeriksaan baru (versi 3).

Indeks ini merangkum jawaban pengguna. Ini bukan prediksi, diagnosis, atau hasil model V4.
