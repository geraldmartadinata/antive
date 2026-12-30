# Panduan label intent V5 (M1)

**Otoritas:** keputusan pemilik pada brief M1, 30 Desember 2026. Panduan dibekukan sebelum pelatihan. Teks aktual yang ambigu diberi label `clarify`, tidak ditebak berdasarkan harga, kategori, atau kemampuan finansial.

| Label kode | Makna |
|---|---|
| `expense` (pengeluaran) | uang pengguna sendiri sudah keluar |
| `purchase` (rencana) | uang belum keluar, dan pengguna sedang mempertimbangkan membeli sesuatu |
| `clarify` (klarifikasi) | bukan keduanya, atau tidak bisa dipastikan dari kalimatnya |

## Kasus batas (aturan pemilik)

| Kasus batas | Label |
|---|---|
| Checkout paylater atau COD, uang belum keluar | Klarifikasi |
| Barang di keranjang atau wishlist | Rencana |
| “makan siang 25rb” tanpa petunjuk waktu | Klarifikasi |
| “kopi 22rb tadi” | Pengeluaran |
| DP, cicilan, atau tagihan yang sudah dibayar | Pengeluaran, sebesar uang yang keluar |
| Patungan | Pengeluaran jika bagian sendiri jelas dan sudah dibayar, selain itu klarifikasi |
| Dibayari orang lain | Klarifikasi |
| Isi saldo e-wallet, pindah tabungan, uang masuk | Klarifikasi |
| Gagal, batal, refund, masih diproses | Klarifikasi |

## Subalasan klarifikasi

- `ambigu`: status pembelian, pembayaran, atau pemilik uang tak jelas; termasuk refund, gagal, batal, COD belum bayar, belum lunas, pembayaran pihak lain.
- `di_luar_topik`: bukan pembelian atau pengeluaran pengguna (transfer antar-rekening milik sendiri, uang masuk, obrolan lain).
- `tanya_informasi`: meminta fakta umum, bukan sedang mempertimbangkan pembelian oleh dirinya.
- `transaksi_campuran`: kebutuhan klarifikasi karena beberapa transaksi/status/waktu bercampur, termasuk patungan dengan bagian sendiri yang belum jelas. 
- `sub_reason` kosong untuk purchase dan expense.

## Cara memberi label

1. Apakah ada pembayaran nyata dari uangnya sendiri, jelas sudah terjadi (termasuk bagian patungan dan angsuran)? Jika ya, expense, dengan nilai uang yang keluar; jangan gunakan harga penuh saat yang keluar hanya DP.
2. Jika tidak ada pembayaran nyata dan pengguna mempertimbangkan pembelian (termasuk wishlist dan barang dalam keranjang sebelum checkout), purchase.
3. Jika status tidak pasti/bercampur, checkout dengan paylater atau COD belum bayar, transaksi gagal/batal/refund/pending, orang lain membayar, isi wallet, pindah tabungan, uang masuk, tanya informasi tanpa niat pribadi, atau di luar topik, clarify.
4. Jangan menganggap kata “beli” atau nominal saja sebagai bukti. Nominal harga bukan bukti pembayaran, waktu lampau bukan bukti pembayaran sendiri, promo bukan bukti niat tanpa konteks. Kalimat tanpa kata kerja tetap bisa jelas dari konteks waktu/keranjang.
5. Semua tanggapan merupakan saran/draf; label **bukan** keputusan impulsivitas, dan bukan transaksi yang otomatis ditulis.

## Contoh sintetis baru (pengembangan, bukan blind test)

| Kalimat | Label | Alasan |
|---|---|---|
| Di wishlist, pengin ambil rak buku bulan depan | purchase | Keinginan membeli di masa depan |
| Barusan lunasin DP rak Rp80rb dari rekeningku | expense | Uang sendiri keluar; gunakan jumlah DP |
| Rak 80rb | clarify | Harga tanpa status |
| Sudah checkout COD rak, kurir belum dibayar | clarify | Belum ada pengeluaran |
| Pesanan dibayari kakakku | clarify | Uang orang lain |
| Aku sudah transfer 27rb bagian makan bareng | expense | Bagian sendiri jelas, sudah dibayar |
| Patungan hadiah 120rb, belum tahu bagianku | clarify | Bagian/status belum jelas |
| Gimana cara kerja bunga paylater? | clarify | Pertanyaan informasi umum |
| Tarik dana dari tabungan sendiri ke dompet elektronik | clarify | Transfer internal |
| Pembayaran gagal, uang kembali | clarify | Transaksi tidak berhasil |

Audit independen 100 baris diwajibkan sebelum Gerbang 1. Referensi set terkunci **tidak dibuka atau diturunkan**.
