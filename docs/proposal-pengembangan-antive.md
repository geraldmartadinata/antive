# Proposal pengembangan Antive

Antive membantu mahasiswa dan pekerja muda memutuskan pembelian sebelum uang keluar. Pengguna bisa melihat dampaknya pada tagihan dan tabungan, menemukan pilihan yang memenuhi kebutuhannya, lalu kembali mengecek keputusan ketika harga atau anggarannya berubah.

Audit awal menemukan bahwa Hasil menampilkan contoh HP Rp1.500.000 setelah pengguna mengonfirmasi sepatu Rp275.000. Fondasi V2 memakai hasil perhitungan untuk barang yang dikonfirmasi dan menyimpan keputusan di backend. Ringkasan backend menghitung harga belanja yang batal sebagai `money_kept`. Grafik tabungan memerlukan catatan setoran tersendiri agar angka yang tampil sesuai dengan tindakan pengguna. [PRD Antive](PRD.md) · [Layar Hasil](../design/antive-v2/hasil.html) · [API Antive](../backend/app.py)

## Rujukan produk menurut kecocokan

Urutan ini mempertimbangkan seberapa dekat pola produknya dengan keputusan belanja, seberapa mudah diterapkan pada Antive, dan apakah pengguna punya alasan untuk kembali. Dokumentasi publik menjadi rujukan perilaku fitur. Ketersediaan data harga Indonesia perlu diuji tersendiri.

| Urutan | Produk dan perilaku yang terlihat | Penerapan di Antive |
| --- | --- | --- |
| 1 | PocketGuard menampilkan sisa uang setelah tagihan, anggaran, target, dan utang. [Leftover](https://pocketguard.com/help/leftover/) | Jadikan **Ruang belanja hari ini** angka utama. Perlihatkan kewajiban yang membentuknya dan tanggal ketika nilainya bisa berubah. |
| 2 | YNAB memindahkan sebagian barang dari daftar keinginan ke target yang aktif didanai. [Wish Farm](https://www.ynab.com/blog/wish-lists) | Barang yang ditunda bisa dipilih menjadi target dengan nominal dan jadwal setoran. |
| 3 | Kimovil membandingkan ponsel berdasarkan harga dan spesifikasi. [Compare smartphones](https://www.kimovil.com/en/compare-smartphones) | Mulai dari fungsi yang wajib, seperti kamera, penyimpanan, atau kompatibilitas aplikasi, lalu bandingkan dua kandidat di batas harga. |
| 4 | Swappa mempublikasikan data harga ponsel bekas dari pasarnya. [Metode data harga iPhone](https://swappa.com/blog/iphone-pricing-data/) | Gunakan pembanding transaksi sejenis untuk nilai jual kembali. Catat pasar, kondisi, dan periode pengamatan. |
| 5 | idealo menyediakan histori harga dan pemberitahuan saat harga target tercapai. [Price Alerts](https://www.idealo.co.uk/services/useful-tools/price-alert) | Pengguna menetapkan harga incaran. Saat tercapai, Antive menghitung ulang ruang belanja hari itu. |
| 6 | Jenius memungkinkan pengguna menetapkan target, tanggal, dan periode setoran. [Dream Saver](https://www.jenius.com/id/app/save/dream-saver) | Penggeser setoran bulanan memperbarui perkiraan waktu tercapai. |
| 7 | Back Market menjelaskan grade kondisi perangkat. [The Back Market Promise](https://www.backmarket.com/en-us/quality) | Tampilkan kondisi, kesehatan baterai jika ada, garansi, dan retur bersama harga bekas. |
| 8 | ProjectionLab membandingkan beberapa skenario keuangan dalam satu tampilan. [Compare](https://projectionlab.com/help/compare) | Bandingkan menyisihkan dana, mensimulasikan investasi, dan membeli pada tanggal pembanding yang sama. |
| 9 | Monarch menautkan titik dan ringkasan grafik ke transaksi di baliknya. [Using Reports](https://help.monarch.com/hc/en-us/articles/21846787088916-Using-Reports) | Saat pengguna membuka titik pada grafik tabungan, tampilkan setoran yang membentuk angka itu. |
| 10 | Reverb memperkirakan nilai berdasarkan barang yang benar-benar terjual dengan kondisi sejenis. [Price Guide](https://reverb.com/price-guide/) | Tampilkan median, rentang, dan jumlah transaksi pembanding ketika tersedia. |
| 11 | one sec memberi jeda sebelum pengguna meneruskan tindakan. [one sec](https://one-sec.app/) | Sediakan pilihan jeda dengan tujuan jelas, misalnya cek ulang setelah gajian, dan izinkan pengguna melanjutkan. |
| 12 | MoneySavingExpert menawarkan pertanyaan singkat sebelum membeli, termasuk apakah barang dibutuhkan dan apakah harganya sudah dibandingkan. [Money Mantras](https://www.moneysavingexpert.com/shopping/money-mantras/) | Ajukan satu pertanyaan tentang fungsi atau kompromi yang paling memengaruhi keputusan saat itu. |

PocketGuard dan one sec menjadi acuan untuk ruang belanja serta jeda yang bisa dicek ulang pada fondasi. YNAB dan Jenius memperjelas target dan jadwal menabung pada usulan 5 dan 10. ProjectionLab menjadi acuan skenario pada usulan 15 dan 22. Contoh Monarch mengarahkan grafik yang dapat ditelusuri ke setoran dan ringkasan keputusan pada usulan 14 dan 27.

## 32 usulan, dari yang paling cocok

Kecocokan utama adalah dampaknya pada keputusan sebelum beli. Pada manfaat yang sebanding, fitur dengan data dan alur yang sudah tersedia mendapat urutan lebih tinggi. Urutan pengerjaan bisa berbeda untuk pekerjaan yang dapat berjalan paralel, seperti mulai mencatat harga.

| # | Usulan | Yang diterima pengguna | Tahap |
| ---: | --- | --- | --- |
| 1 | Hasil dari transaksi yang dikonfirmasi | Layar menampilkan harga, cicilan, dan dampak yang dihitung untuk barang yang baru diisi. | Fondasi |
| 2 | Alternatif sesuai fungsi | Pilihan lebih murah disaring dengan fungsi wajib dan anggaran. Setiap kandidat menunjukkan komprominya. | Demo |
| 3 | Ruang belanja yang bisa dijelaskan | Angka uang yang tersedia hari ini disertai tagihan, setoran, dan batas belanja yang memengaruhinya. | Fondasi |
| 4 | Keputusan tersimpan dan bisa dibuka lagi | Beli, tunda, atau batal tercatat sekali. Saat pengguna membuka rencana tertunda, hasil dihitung ulang. | Fondasi |
| 5 | Waktu mencapai target belanja | Pengguna mencoba nominal setoran dan melihat perkiraan bulan pembelian. | Demo |
| 6 | Barang yang sama dalam kondisi bekas | Varian, kondisi, garansi, dan harga bisa dibandingkan dengan penawaran baru. | Demo |
| 7 | Dampak bayar sekarang, gajian, atau cicilan | Pengguna melihat kewajiban yang terdampak di masing-masing tanggal dan total cicilan yang harus dibayar. | Fondasi |
| 8 | Konfirmasi hasil baca AI yang jelas | Harga promo, biaya awal, dan status transaksi yang ambigu ditanyakan di bagian yang perlu dikoreksi. | Fondasi |
| 9 | Beranda, Ditunda, dan Riwayat terhubung | Layar memakai anggaran dan keputusan yang sama, termasuk setelah halaman dimuat ulang. | Fondasi |
| 10 | Catat uang yang betul-betul disisihkan | Seusai batal, pengguna bisa mencatat setoran ke tujuannya. Dana yang batal dibelanjakan tetap bisa dilihat sebagai metrik terpisah. | Demo |
| 11 | Bandingkan dua alternatif | Tabel singkat menonjolkan harga total, fungsi wajib, kondisi, dan satu sebab memilih masing-masing opsi. | Demo |
| 12 | Identitas visual dan logo Antive | Ikon app, wordmark, dan titik fokus pada angka yang membantu keputusan. | Demo |
| 13 | Pratinjau Ponsel dan Desktop | Satu demo bisa dipresentasikan dalam dua komposisi layar dengan profil dan transaksi yang sama. | Demo |
| 14 | Grafik tabungan tercatat | Garis putih utuh dan rincian setoran membuat perubahan tabungan bisa ditelusuri. | Demo |
| 15 | Simulasi jika dana diinvestasikan | Garis hijau putus-putus memperlihatkan skenario berbasis setoran dan asumsi yang dapat diubah. | Demo |
| 16 | Cek ulang saat pemasukan masuk | Rencana tertunda muncul kembali pada tanggal yang dipilih dengan ruang belanja terbaru. | Demo |
| 17 | Biaya pemilikan | Harga, ongkir, biaya cicilan, aksesori wajib, dan biaya perawatan yang diketahui ditampilkan dalam satu total. | Pilot |
| 18 | Perbaiki, pinjam, atau sewa | Alternatif ditawarkan ketika memberi fungsi yang sama untuk kebutuhan sementara. | Pilot |
| 19 | Harga pembanding per varian dan kondisi | Penawaran bertanggal membantu pengguna menilai apakah harga incaran masuk akal. | Pilot |
| 20 | Harga target dan pemberitahuan | Pengguna memilih harga yang cukup rendah untuk mengecek ulang, lalu meninjau kembali biaya dan anggaran. | Pilot |
| 21 | Riwayat harga sebelum promo | Klaim diskon dapat dibandingkan dengan pengamatan untuk varian dan kondisi yang sama. | Pilot |
| 22 | Grafik nilai jual kembali | Garis merah putus-putus memperlihatkan perubahan nilai barang, dengan jumlah pembanding dan rentang jika tersedia. | Pilot |
| 23 | Checklist singkat barang bekas | Bukti kondisi, baterai, garansi, retur, dan biaya tambahan bisa diperiksa sebelum memilih. | Pilot |
| 24 | Masukkan tautan produk atau harga manual | Pengguna dapat mulai dari penawaran yang sedang dilihat dan tetap mengonfirmasi data yang dibaca. | Pilot |
| 25 | Skenario pemasukan tidak tetap | Pengguna mencoba tanggal atau jumlah pendapatan yang berbeda untuk menilai pembelian yang bisa menunggu. | Pilot |
| 26 | Biaya per pemakaian | Pengguna memasukkan frekuensi yang ia perkirakan dan melihat opsi mana yang lebih masuk akal dalam pola pakainya. | Pilot |
| 27 | Tinjauan rutin atas keputusan | Ringkasan singkat menunjukkan rencana yang berubah, keputusan yang masih tertunda, dan setoran yang tercatat. | Pilot |
| 28 | Kartu hasil yang bisa dibagikan | Pengguna memilih rincian yang ingin dibagikan, dengan nominal saldo disembunyikan secara bawaan. | Pilot |
| 29 | Impor pengeluaran dari CSV | Pengguna meninjau dan mengonfirmasi baris sebelum masuk anggaran. | Setelah pilot |
| 30 | Perluasan katalog ke kategori lain | Headphone, smartwatch, konsol, atau kamera diberi kriteria fungsi, harga, dan kondisi yang sesuai setelah pilot ponsel. | Setelah pilot |
| 31 | Anggaran pembelian bersama | Dua orang memakai rencana dan akses yang disetujui untuk keputusan rumah tangga. | Setelah pilot |
| 32 | Sinkronisasi transaksi bank | Pengguna memilih sumber transaksi dan mengatur akses ketika kebutuhan ini terbukti penting dalam pilot. | Setelah pilot |

## Alternatif sesuai fungsi

Nama yang saya pilih di UI adalah **Cari pilihan sesuai anggaran**. Pengguna mengonfirmasi fungsi wajib dan yang fleksibel, lalu Antive menampilkan paling banyak tiga jalur yang relevan.

1. **Barang incaran, beli nanti.** Hitung waktu mencapai target dari dana yang sudah dimiliki dan setoran yang dipilih pengguna.
2. **Model yang sama, kondisi bekas.** Cocokkan varian, kondisi fisik, kesehatan baterai jika dilaporkan, garansi, retur, dan harga total.
3. **Model lain yang memenuhi fungsi.** Saring dengan batas belanja dan fungsi wajib. Urutkan kandidat yang lolos berdasarkan harga total, kecocokan preferensi, dan kelengkapan bukti. Jelaskan kompromi yang dapat dirasakan pengguna.

Untuk demo fiktif, ponsel incaran dihargai Rp30.000.000. Pendapatan Rp5.000.000 dikurangi pengeluaran Rp3.500.000 menyisakan arus kas Rp1.500.000 per bulan sebelum cadangan dan alokasi lain yang belum dimasukkan. Jika pengguna memilih menyisihkan Rp1.000.000 per bulan dan saldo target awal Rp0, perkiraan waktunya 30 bulan dengan harga tetap. Jika iOS wajib, katalog hanya menampilkan pilihan yang memenuhi syarat itu. Jika platform fleksibel, Galaxy A series bisa masuk daftar kandidat setelah harga dan fungsi yang dibutuhkan diperiksa. [Contoh spesifikasi Galaxy A dari Samsung Indonesia](https://news.samsung.com/id/samsung-kenalkan-galaxy-a56-5g-galaxy-a36-5g-galaxy-a26-5g-langkah-menuju-ai-untuk-semua)

### Data yang perlu dikumpulkan

| Data | Kolom minimum | Penggunaan |
| --- | --- | --- |
| Katalog fungsi dan spesifikasi | ID model dan varian, kategori, spesifikasi, fungsi wajib yang didukung, sumber | Menyaring barang yang dapat memenuhi kebutuhan pengguna. |
| Penawaran bertanggal | Varian, baru atau bekas, grade, baterai jika ada, harga, ongkir atau biaya wajib, ketersediaan, wilayah, sumber, tanggal cek | Membandingkan biaya pembelian sekarang dan memberi tahu kapan informasi diperbarui. |
| Histori harga | Varian dan kondisi, tanggal, nominal, wilayah, jenis observasi berupa harga penawaran, transaksi selesai, atau tukar tambah, sumber | Menampilkan tren dan menilai nilai jual kembali berdasarkan jenis bukti yang cocok. |
| Penilaian kecocokan | Skenario penggunaan, fungsi wajib, kandidat yang memenuhi, alasan penolakan, penilai | Menguji apakah alternatif masuk akal untuk kebutuhan yang berbeda. |

Mulai dari sekitar **20–30 varian ponsel** dalam beberapa rentang harga. Angka ini adalah target kurasi pilot. Perluas katalog berdasarkan pencarian yang belum terjawab, kualitas rujukan harga, dan kebutuhan yang sering muncul dalam uji. Mulai mencatat harga secara berkala sejak awal karena histori memerlukan waktu. Untuk setiap varian, coba kumpulkan penawaran dari dua sumber yang bisa ditelusuri. Gunakan sumber resmi untuk spesifikasi serta feed, kemitraan, atau pengamatan yang boleh dipakai untuk harga. Simpan data contoh fiktif di repo dan tempatkan catatan pengguna atau data mitra di penyimpanan yang sesuai.

Untuk hasil pilot, tampilkan waktu cek, rentang, dan jumlah pembanding. Jika jenis data yang tersedia baru harga penawaran, beri label *Harga penawaran bekas*. Gunakan *Estimasi nilai jual kembali* saat ada pembanding transaksi yang memadai. Tunjukkan titik pengamatan yang tersedia dan status *Histori belum cukup* ketika cakupan terlalu tipis. Swappa dan Reverb adalah rujukan cara menyajikan data, dengan nilai pasar yang perlu dikalibrasi untuk Indonesia. [Swappa](https://swappa.com/blog/iphone-pricing-data/) · [Reverb](https://reverb.com/price-guide/)

V4 membantu membaca barang dan nominal. Mesin anggaran menentukan batas belanja dan dampak ke kewajiban. Katalog memasok harga dan atribut yang dapat diperiksa. RAG menjelaskan pilihan dan menunjukkan rujukan. Untuk pilot, pencocokan yang berbasis fungsi dan batas harga bisa diperiksa per kandidat. Jalur riset XGBoost memerlukan label pembelian independen untuk menilai perilaku.

## Grafik Beranda dan Hasil

| Garis | Beranda | Hasil analisa |
| --- | --- | --- |
| **Putih utuh** | Akumulasi dana yang tercatat disisihkan, dengan tanggal dan nominal setoran. | Skenario dana disisihkan untuk rencana ini pada periode yang sama. |
| **Hijau putus-putus** | Simulasi jika setoran dengan nominal dan tanggal yang sama diinvestasikan. | Simulasi investasi untuk arus dana yang setara dengan skenario garis putih. |
| **Merah putus-putus** | Fokus Beranda cukup pada dua garis di atas. | Perkembangan nilai pasar barang jika dibeli, dengan kondisi dan jenis harga yang jelas. Garis dapat turun, mendatar, atau naik mengikuti bukti. |

Pada Beranda, tampilkan **batal dibelanjakan** dan **dana tercatat disisihkan** sebagai dua angka. Contohnya, batal membeli Rp275.000 dan menyisihkan Rp100.000 menambah Rp100.000 pada garis tabungan. Di Hasil, tampilkan nominal awal, jadwal setoran, periode, dan asumsi imbal hasil. Pengguna bisa menjajal skenario 0% dan mengubah tingkat imbal hasil ilustratif. Gunakan asumsi bersih yang dijelaskan, termasuk biaya atau pajak jika dimasukkan. Nilai investasi dapat bergerak naik atau turun, termasuk pada produk yang berisiko relatif rendah. [Kalkulator Investor.gov](https://www.investor.gov/financial-tools-calculators/calculators/compound-interest-calculator) · [Risiko reksa dana menurut OJK](https://sikapiuangmu.ojk.go.id/FrontEnd/images/FileDownload/560_Buku%20Saku%20Pasar%20Modal_compressed.pdf#page=69)

Pada Hasil, nilai jual barang menjawab pertanyaan berapa nilai barang pada tanggal pembanding. Tabungan menjawab berapa dana yang terkumpul pada tanggal itu. Jika anggaran saat ini kurang, skenario membeli meminta tanggal dan dana awal yang diasumsikan. Area bawah grafik menunjukkan ringkasan dan biaya yang diketahui. Bedakan data pengamatan dari proyeksi melalui label dan periode. Gunakan panel biru tua agar garis putih terbaca, label langsung di ujung garis, dan pola putus-putus yang berbeda pada hijau dan merah. Sediakan tabel ringkas yang bisa dibaca lewat keyboard dan pembaca layar.

Contoh pengujian memakai dana awal Rp4.000.000, tanpa setoran tambahan, dan asumsi imbal hasil efektif 3% per tahun. Angka nilai barang di bawah sepenuhnya fiktif dan sengaja naik pada periode terakhir untuk menguji grafik.

| Waktu | Dana disisihkan | Simulasi investasi | Contoh nilai barang |
| --- | ---: | ---: | ---: |
| Awal | Rp4.000.000 | Rp4.000.000 | Rp4.000.000 |
| 6 bulan | Rp4.000.000 | Rp4.059.557 | Rp3.500.000 |
| 12 bulan | Rp4.000.000 | Rp4.120.000 | Rp3.750.000 |

## Identitas dan demo desktop

Arah visual yang saya pilih adalah **ruang keputusan yang tenang**. Gunakan krem hangat untuk dasar, biru tua untuk kartu keputusan dan grafik, serta oker untuk tanda jeda atau hal yang perlu diperiksa. Angka ruang belanja menjadi fokus di Beranda. Di Hasil, fokus berpindah ke dampak pilihan bayar dan alternatif yang bisa dipertimbangkan.

Identitas memakai wordmark Antive pilihan pengguna, dengan huruf biru tua dan titik oker. Wordmark tampil di onboarding dan Beranda. [Berkas logo Antive](../design/antive-v2/antive-wordmark.png)

Demo memakai sakelar **Otomatis / Ponsel / Desktop**. Otomatis mengikuti lebar layar. Ponsel menunjukkan satu kolom. Desktop menempatkan, misalnya, ringkasan dan grafik di kiri serta daftar yang perlu dicek di kanan. Di Hasil, perbandingan cara bayar dan alternatif mendapat ruang berdampingan. Semua mode memakai profil, transaksi, dan keputusan yang sama. Uji ikon satu warna, keyboard pada dialog, tampilan ponsel, dan reflow desktop.

## Urutan pengembangan

1. **Selesaikan fondasi V2 lokal.** Gunakan perhitungan API untuk Hasil, simpan keputusan, dan baca ulang Beranda, Ditunda, serta Riwayat dari data yang sama. Lulus jika sepatu Rp275.000 tetap tampil dengan harga tersebut setelah konfirmasi dan muat ulang, dan cicilan yang belum lengkap meminta konfirmasi.
2. **Bangun demo yang memperlihatkan manfaat baru.** Tampilkan tiga jalur pembelian untuk ponsel, target tabungan, dua garis di Beranda, tiga garis di Hasil dengan histori contoh, logo, dan mode desktop. Tandai profil, katalog, dan harga demo sebagai fiktif. Uji apakah peserta bisa menyebutkan satu fungsi yang mereka butuhkan, satu kompromi alternatif, dan satu kewajiban yang harus tetap aman.
3. **Validasi data untuk pilot.** Cek apakah model dan kondisi cocok, sumber harga bisa ditelusuri, serta kandidat benar-benar memenuhi fungsi wajib. Aktifkan garis nilai jual kembali untuk barang dengan data yang memadai. Ukur juga berapa pencarian yang tidak terjawab untuk menentukan kategori berikutnya.
4. **Siapkan preview Vercel setelah alur lolos di lokal.** Hubungkan frontend V2 ke backend dengan penyimpanan persisten dan pemisahan data pengguna. Jalankan ulang skenario yang sama sebelum memperluas akses.

Demo pertama yang paling layak adalah satu cerita lengkap. Pengguna mengecek ponsel incaran, melihat dampak pada anggaran, membandingkan alternatif yang mempertahankan fungsi, lalu memilih menunda dan menyisihkan dana. Demo bisa beralih ke desktop pada keputusan yang sama. Cerita itu memberi alasan yang jelas untuk kembali saat harga, tabungan, atau tanggal gajian berubah.
