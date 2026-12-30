# Protokol sebelum simulasi Regret Lab (M4.1)

Hipotesis: strategi adaptif produksi cenderung mengubah urutan, bukan
himpunan, karena prioritas kategori dan pertanyaan wajib. Tolak klaim
efisiensi jika tidak menghemat rata-rata >=1 pertanyaan pada comparator
urutan tetap sambil MAE indeks terhadap referensi <=5 poin; nilai per
model responden dan konteks dicatat, hasil negatif tidak dibuang.

Dasar: Shannon (1948),
[A Mathematical Theory of Communication](https://people.math.harvard.edu/~ctm/home/text/others/shannon/entropy/entropy.pdf)
untuk entropi basis 2. Information gain ialah selisih entropi ekspektasi
sebelum/sesudah jawaban, bukan ketepatan terhadap perilaku aktual.
Distribusi likelihood di aplikasi merupakan angka buatan, bukan observasi.

Eksperimen tidak mengubah app. VM memuat sumber JS apa adanya dengan satu
hook audit di penutup IIFE; strategi produksi memakai next/answer/finish.
Bandingkan:
- current: algoritme asli.
- fixed: kandidat strata yang sama, urutan bank tetap; batas dan stop sama.
- random: kandidat strata yang sama, dipilih random deterministik; batas/stop sama.
- full_adaptive: semua eligible tanpa strata prioritas kategori, diurutkan IG;
  tetap replacement pertama bila ada, guard dan planning/urge wajib, batas 7,
  ketergantungan dan eksklusi struktural yang sama. Ini bukan fitur rilis.

Referensi semua pertanyaan eligible: urutan bank deterministik tanpa batas
7, dengan replacement didahulukan dan eksklusi/prasyarat asli. Karena
need/first_use dan trend_survives/promo_persists saling eksklusif,
referensi bukan satu-satunya himpunan yang mungkin. Gunakan rumus skor
produksi termasuk pembulatan, tanpa mengubah jawaban. Indeks referensi
adalah pembanding algoritmik, bukan ground truth.

Delapan skenario fiktif dari suite regresi (sepatu/no promo & promo,
buku/no promo & promo, iPhone/cicilan & promo+gap+cicilan, tumbler
Stanley/no promo, tumbler/promo). Tiap skenario 300 penjawab per
responder/cell, seed 1216. Latent practical/pressure/mixed seragam.
Setiap penjawab memiliki jawaban potensial yang sama untuk semua strategi:
(1) likelihood internal (matched), (2) likelihood dikalikan alternatif
tertentu +/-25% kemudian normalisasi (shifted, aturan tetap per posisi),
(3) uniform independen dari latent. Posterior dihitung dengan likelihood
aplikasi di semua eksperimen; entropy rendah bukan validasi latent.

Metrik: mean jumlah pertanyaan, entropi akhir, jumlah himpunan unik
(urutan diabaikan), fraksi pilihan lebih dari 1 kandidat, mean absolute
error skor vs referensi, persentase strategi berbeda himpunan vs current.
Laporkan per skenario dan responden serta agregat (95% CI bila dipakai di
laporan; interval deskriptif, skenario bukan sampel dunia nyata).
Enumerasi penuh jalur current tanpa pembobotan untuk uji sensitivitas
bobot 3:2:1:1, masing-masing +1/-1 (bobot 0 berarti komponen hilang).
Hitung perubahan kategori <=30 / <=60 / >60, gunakan pembulatan asli.
