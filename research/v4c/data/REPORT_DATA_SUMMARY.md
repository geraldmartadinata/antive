# Ringkasan data V4c untuk laporan

V5 dievaluasi menggunakan **120 kalimat uji yang ditulis manusia** (40 per kelas pada hasil resmi). Set tersebut sudah terpakai dan beralih status menjadi data pengembangan V4c: 60 `human_dev`, 60 `human_val`, masing-masing berisi 19 purchase, 18 expense, 23 clarify. Tujuh label diselaraskan setelah evaluasi V5; hasil resmi V5 tidak dihitung ulang. Sumber, metode penulisan serta hash lengkap: [DATA_CARD_V4C.md](DATA_CARD_V4C.md).

| Komponen data | Jumlah | Peran penelitian |
|---|---:|---|
| Fit historis V4 | 4.089 | Patokan dan data yang dipertahankan |
| human_dev | 60 | Belajar variasi bahasa dan OOF |
| AI bahasa sehari-hari | 647 | Belajar variasi tindakan, ejaan, pelaku, status pembayaran |
| **Total fit penuh E1/E2** | **4.796** | 4.089 + 60 + 647 |
| human_val | 60 | Validasi pengembangan terpisah; bukan data latih |

Korpus AI: 216 purchase, 216 expense, 215 clarify; 239 keluarga, terdiri dari 180 keluarga kontras (540 kalimat) serta 59 keluarga turunan (107 kalimat). Gabungan tambahan 707 baris / 240 keluarga. Setiap kelompok variasi ditahan utuh saat OOF; contoh V4 yang asli berada di setiap fit E1/E2. Korpus sintetis baru dan jumlah observasi tidak berarti jumlah orang baru. Bila kandidat dibekukan, ujian akhir V4c direncanakan menggunakan **60 kalimat uji yang ditulis manusia** dari skenario baru, 20 per label, hanya dipegang Claude untuk evaluasi satu kali. Pengujian dengan penulis di luar tim adalah langkah berikutnya.

| Bukti kualitas data | Hasil |
|---|---|
| Impor manusia (A2 + A6) | 120 keluarga unik; nol duplikat persis/near ≥.8 lintas split dan 9 sumber historis; 1.402.800 pasangan historis diaudit A6 |
| Korpus AI (A6) | 16/16 cek lulus; 248.876 pasangan lintas keluarga + 7.563.430 pasangan vs historis; nol near ≥.8, nol duplikat; 4/4 hash artefak cocok |
| Korpus vs human_val (A2, otomatis) | Nol exact/near ≥.8; maksimum Jaccard .416667; tanpa membaca baris untuk ide/fit |
| Privasi (A2 + A6 sesuai scope) | Nol pola PII/kredensial yang diperiksa; nol teks manusia verbatim pada korpus dan sumber AI; bukan jaminan universal |

Bukti hash SHA-256: korpus `e317539405374e62242ff8e8cac0d028a43550bd7c67a74899b9d802234b8569`; audit A2 `7c99b9e4d4ad9a736b80babb66e2509eafa6710c4b8ee93bd4449c047ea1ee8b`; [audit A6](../audit/COLLOQUIAL_REVIEW.json) `d96ecb423fbdfc2ed67e58788b554ff923ce9a35b967fdfbd28aeb09e3d61d12`. A6 tidak membuka human_val pada audit korpus. Ini bukti integritas/provenance, bukan bukti kinerja klasifikasi; metrik model dilaporkan terpisah. Tidak ada kalimat mentah atau hasil per baris dalam ringkasan.
