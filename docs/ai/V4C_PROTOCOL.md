# Protokol V4c — dibekukan sebelum pelatihan

Tanggal: 30 Desember 2026. Batas berhenti: 3 Januari 2027 (WIB). V5 ditutup sebagai hasil penelitian, tidak dilatih atau dievaluasi ulang pada set terkunci lama. `main` tetap V4; PR `v4-fixes` terpisah, tidak di-merge tanpa persetujuan.

## Pertanyaan, hipotesis, referensi

| ID | Perubahan tetap | Hipotesis yang dapat gagal |
|---|---|---|
| E0 | Bobot/ambang V4 asli dengan perbaikan parser dan panel SHAP di PR `v4-fixes`; tanpa fit | Patokan keselamatan/recall pada aplikasi, bukan skor raw |
| E1 | E0 + 60 `human_dev` + korpus baru bahasa sehari-hari | Data pengembangan yang ditulis manusia dan variasi informal meningkatkan recall expense, tanpa menambah salah catat |
| E2 | E1 + pola bahasa sehari-hari umum di `signals.py`, dengan tes contoh kontra | Fitur umum memberi keuntungan di luar perubahan data |
| E3 | Satu model E1 atau E2 terpilih dari OOF, bobot/fit identik; ubah ambang saja (T=1) | Aturan keputusan bisa menaikkan recall expense dalam batas salah catat |

Wei & Zou (2019), [EDA: Easy Data Augmentation Techniques for Boosting Performance on Text Classification Tasks](https://aclanthology.org/D19-1670/), DOI 10.18653/v1/D19-1670: eksperimen primer menunjukkan manfaat operasi perturbasi teks di beberapa tugas klasifikasi. Di sini gunakan variasi ejaan, pemendekan, pilihan kata, alih kode, dan parafrasa yang **tetap konsisten label**; jangan hapus negasi, pemilik dana, waktu, atau status bayar secara acak. Ini hipotesis transfer, bukan klaim EDA sudah terbukti untuk intent Antive/Indonesia. Pasangan kontras yang mengubah status sengaja mengubah label, satu family.

Elkan (2001), [The Foundations of Cost-Sensitive Learning](https://ijcai.org/proceedings/2001/133): keputusan klasifikasi mempertimbangkan konsekuensi kesalahan, bukan argmax saja. Geifman & El-Yaniv (2017), [Selective Classification for Deep Neural Networks](https://papers.neurips.cc/paper_files/paper/2017/hash/4a8423d5e91fda00bb7e46540e2b0cf1-Abstract.html): menahan klasifikasi menukar coverage dengan risiko. Antive menguji clarify sebagai keputusan eksplisit; tidak menganggap softmax terkalibrasi atau memindahkan jaminan statistik dari makalah ke Antive. E3 memilih secara empiris dari keluaran HTTP OOF, bukan data validasi.

## Data, pemisahan, dan larangan

- **120 kalimat uji yang ditulis manusia**, kini data pengembangan karena sudah digunakan menguji V5. Kalimat ditulis manual oleh anggota tim dari skenario yang disusun dengan bantuan AI. Pemilik mengizinkan penyimpanan CSV ini di repositori publik; versi dan label V5 saat ujian tetap tidak berubah.
- SHA-256 sumber: `c7b9eff2f8dfc284d8c2ee7cee70e979fb3af6efc45385bfd9597310dcbb5b0c` (13293 byte). Tujuh label diperbaiki; kolom original dan catatan tetap. Tiap split berisi 19 purchase, 18 expense, 23 clarify; masing-masing 60 family unik, tanpa family silang dan tanpa duplikat normalisasi atau pasangan token Jaccard >=.8 (angka disamarkan) lintas split. Tidak ditemukan overlap persis atau near dengan sembilan berkas historis pada audit awal. Detail `research/v4c/data/human_import_audit.json`.
- `research/v4c/data/human_dev.csv` SHA `5edac08e83d4fb96f165e3d20c5139ee61d1f73d35b35bae09e8f13379af04ee`; satu-satunya teks manusia yang dibaca untuk perancangan fitur, korpus, atau fit. `research/v4c/data/human_val.csv` SHA `74a2305b4c113720d4ce7ca0148b7f226257735baaf7fa6aeff47ee2808fe045`; **hanya A5 menjalankan 1 penilaian per eksperimen**, tanpa output teks/ID/hasil per baris. Audit otomatis metadata/split/deduplikasi boleh berjalan tanpa menampilkan baris, bukan eksplorasi isi.
- Sebelum fit E1, pin `colloquial_train.csv` (>=600 kalimat AI, >=200 keluarga, >=200 tiap label), file provenance, audit label dan duplikat. Korpus dibuat hanya berdasarkan `human_dev` dan daftar kelemahan agregat V5. Turunan langsung memakai family_id asli. Keluarga sintetis lain memiliki ID tersendiri dan variasi/kontras satu skenario tetap satu keluarga. Cakupan: tindakan nyata non-"beli/bayar", membelikan/dibelikan, niat tersirat/wishlist/keranjang, slang/typo/Inggris, nominal ceban/goceng/goban, dan kontras pelaku/waktu/status/dana. No human_val features, no fit/tuning from validation, no test data synthesis.
- Data V4 asli `research/v5/wip/archive/v4/training/fit.csv`, 4089 baris, SHA `4bb6b006edffe3438d9aa69301d69fdc8af752b368c9987caaab48d0e580823b`, selalu termasuk pada E1/E2 fit. Jangan ubah file atau label. Kategori source dipertahankan sesuai aslinya. OOF baru tidak memasukkan prediksi in-sample atas 4089 baris tersebut.

## Resep model dan checkpoint

V4 asli: bobot SHA `e8271d20c0f372944a4e50b33a3eea2444093e221257714a356b322007858032`, latar SHAP SHA `91fe00408f3dde689926de62dda0a59745e3a97db6439a718af96130995ce9b3`, commit production `65cabdb553c9c162741453dcf3ae2f29c1e6fa25`. E0 menyalin artefak identik dengan production (threshold expense .55, purchase .70). Commit kepala PR `v4-fixes` #8 adalah `c359c31559994da42b400b2b0e9afc6de024addc`, dipin sebelum E0 dan menjadi basis aplikasi yang sama untuk E1–E3. Catat checksum sumber/jalur runtime sebelum E0; jangan mengganti diam-diam jika PR maju. Jangan membawa bobot V5.

E1/E2 menggunakan resep skrip historis `research/v5/wip/archive/v4/training/train.py` (SHA `bb92263cf1b99a60ec828461bb6284e8eea85d04c08d334f81372a6b953f9dbf`): lima blok DictVectorizer, min DF 2, TF sublinear dan norma L2 tiap blok; skala [.70,.95,1.30,1.05,1.15], multinomial logistic regression L2 C=2, LBFGS, max_iter=500, tol=1e-5, seed1216. Bobot sampel 3 hanya source ID_* asli, lainnya termasuk manusia dan AI baru 1. Freeze E1/E2 ambang .55/.70, softmax T=1. Fitur E1 persis V4, fitur E2 umum, diuji dengan kontra, catat perubahan dan hash sebelum validasi. Tidak menjalankan grid V4 lagi. Ekspor JSON portable koefisien dengan skala diserap seperti V4, latar SHAP dari fit aktual, periksa parity vs sklearn dan kontribusi linear eksak. Catat versi dependency, jumlah iterasi, hash, ukuran, seed, log, fold, perintah lanjut.

OOF: 5 fold grouped-stratified dengan seed1216 pada `human_dev + colloquial_train` saja, semua keluarga ditahan utuh tepat sekali. Pin assignment ID/family/fold sebelum fit pertama; daftar baris pemodelan hanya subset baru, prefix family lama `legacy:` untuk audit. V4 fit 4089 tetap ada di masing-masing train fold E1/E2; baris baru held-fold tidak ikut fit TF-IDF, model atau latar SHAP fold tersebut. E0 memberi prediksi pada baris held-new yang identik, lewat aplikasi v4-fixes. Semua angka OOF memilih threshold dari set baru yang identik. Fit penuh E1/E2 untuk validasi setelah OOF masing-masing lengkap, tidak menggunakan human_val.

E3: kandidat sumber E1/E2 dipilih **hanya** dari full HTTP OOF pada ambang .55/.70: utamakan kandidat dengan FE <= E0, kemudian expense recall terbanyak, macro-F1 tertinggi, E1 pada tie. Bila keduanya tidak memenuhi batas, pilih provisional dengan FE paling sedikit, lalu recall expense, macro-F1, E1 pada tie; E3 bisa gagal tetap. Search threshold expense dan purchase pada grid yang ditetapkan sebelum fit: 0.00,0.05,...,1.00 untuk masing-masing, termasuk ambang asli; argmax ties sesuai urutan model (clarify,expense,purchase); skor tepat sama ambang lulus. Hanya konfigurasi dengan jumlah prediksi HTTP expense salah <= E0 OOF. Maksimalkan recall expense, lalu macro-F1, kemudian pilih threshold expense lebih tinggi, threshold purchase lebih tinggi sebagai tie deterministik. Bila tak ada konfigurasi, E3 gagal, simpan bukti. Boleh cache jalur argmax vs clarify untuk efisiensi jika keputusan **seluruh downstream HTTP** identik; wajib uji ulang HTTP penuh pada ambang terpilih untuk semua held-new dan parity keputusan. Bukan hanya hitung raw score. T=1 tetap, tidak ada fit E3. Nilai yang dipilih dipasang pada satu model sumber full-fit saja. Simpan OOF, daftar grid, perhitungan dan hash checkpoint (tidak ada prediksi individu human_val).

## Penilaian HTTP dan statistik

Satu eval tiap E0/E1/E2/E3 pada lima set berikut, dengan input pin sebelum evaluasi. Gunakan jalur `POST /api/parse` ASGI penuh, profile/day dan FX offline sama per set; tidak mencatat transaksi, tidak mengirim ke jaringan eksternal. Metrik utama final HTTP, bedakan raw/threshold/guard untuk diagnosa terbuka. Pin FX lama Dec18 2026 (SHA `bf6c0b6907250d33bc4776b4211d3204214acda4b11bd08e369aeaf9f2e07095` dari protokol regresi V5); tanggal evaluasi set lama 2026-12-26, human_val dan ujian akhir 2026-12-30; perlakuan stale FX sama. Tidak menyesuaikan threshold pada hasil kelima set.

| Set | N | Identitas file dan pilih baris |
|---|---:|---|
| human_val | 60 | human_val.csv SHA di atas; semua baris, A5 saja |
| old150 | 150 | research/intent-examples.csv SHA 8cd2f7a48d880f0eb24d8d30a6eb1c1765887804965e5a86430037c845837a03; split=test, scenario |
| recovered466 | 466 | research/v5/wip/archive/v4/training/development.csv SHA 3878e07b8118ebab69ded214bf361f8afa9bcc9cd333e11af8d44975a2b2e0d7; semua, group |
| u3_120 | 120 | research/v5/wip/archive/replay/experiments/u3/blind3/intent.jsonl SHA c3e6992d8e32898cd258166bff6d8ff4d37f3145a2b699fb970475a6b841f4c5; semua, contrast |
| new_dev150 | 150 | research/v5/data/intent_corpus.csv SHA dd23e638b6809d978b5cfb85a00129f8fd1bc29ce54024a8da05f806c894e878; split=dev, family_id |

Laporkan n, confusion, akurasi, macro-F1, recall per kelas, FE = gold non-expense & HTTP label expense (count/denominator), transisi benar→salah dan salah→benar vs E0, coverage, biaya abstention dan per tahap bila ada. Label lama mungkin berbeda panduan baru; jangan relabel set lama, laporkan konflik pada data terbuka sebagai catatan terpisah. Slot hanya pada baris dan kolom yang memiliki anotasi, jangan hitung kosong sebagai salah isi. CI95 Wilson untuk proporsi, bootstrap berpasangan keluarga pada set berkelompok, stratified-row pada human_val/ujian akhir (family unik; n kecil). 5000 replikasi, seed1216; laporkan interval delta, tidak menyatakan superioritas bila CI bawah <=0. No text/row ID pada output human_val, hanya agregat; satu author, pengembangan bukan bukti akhir. Simpan hash evaluator, input, commit, model/background, waktu, runtime, agregat, dan receipt satu-run (A5). 

## Gerbang kandidat dan keputusan

Kandidat harus memenuhi **semua**:
1. FE tidak lebih banyak dari E0 di setiap set.
2. human_val recall expense naik >=10 poin persentase, macro-F1 lebih tinggi; recall kelas mana pun tidak turun >5 poin persentase.
3. Macro-F1 tidak turun >2 poin persentase di **set lama mana pun**.
4. Artefak total <10.000.000 byte, p95 warm predictor CPU <50 ms; SHAP aditif dan panel 100% cocok dengan final HTTP label (bypass tanpa SHAP), no-write, semua tes lulus.
5. A6 audit clean clone, hash, perhitungan agregat dan bukti runtime/fit dapat direproduksi; A6 tidak menilai ulang human_val (A5 satu kali per eksperimen). A6 memeriksa receipt dan menghitung angka dari confusion/aggregate serta audit data tanpa mencetak val. A6 boleh mengulang set lama dan OOF dari clone bersih.

Dari kandidat yang lulus seluruh gerbang, bekukan satu dengan expense recall human_val tertinggi, kemudian macro-F1 human_val tertinggi, total FE lima set terendah, lalu perubahan paling sederhana E1 sebelum E2 sebelum E3 bila tie. Ini pemilihan pengembangan, bukan uji final. Bila semua gagal atau batas waktu tercapai: hentikan, catat setiap eksperimen yang berjalan/ditolak, V4 tetap dengan perbaikan yang hanya di-merge setelah persetujuan. Dilarang eksperimen kelima, menurunkan acceptance, melihat human_val untuk memperbaiki fitur/threshold, membuka kembali V5.

## Ujian akhir V4c

Claude memegang **60 kalimat uji yang ditulis manusia** (20 per label dari skenario baru). Hanya hash dan hasil agregat diterima. `python -m research.v4c.evaluate_locked` membandingkan v4 (production), v4fix (exact PR head), v4c (frozen commit/model manifest). A5 memaksa bentuk 60, label 20 tiap kelas, skor slot hanya anotasi tersedia, tidak ada raw rows. Ujian satu kali; hasil terkunci tidak dipakai untuk fit, memilih kandidat, maupun threshold. 
Rilis hanya bila FE <=1/40 dan tidak lebih tinggi dari v4fix; macro-F1 dan recall expense lebih tinggi dari v4fix; recall kelas lain tidak turun >5 poin; seluruh gerbang sebelumnya lulus; pemilik mengizinkan merge. Dengan n kecil laporkan CI (contoh Wilson 0/40 bukan 0 risiko, upper sekitar 8.8%). Gunakan kata "lebih baik" hanya jika batas bawah CI delta >0; selain itu "hasilnya lebih tinggi, tetapi belum pasti". Penulis ujian sama dengan penulis data pengembangan. Pengujian dengan penulis di luar tim adalah langkah berikutnya.

Tidak ada akses ke data pribadi, kredensial, transaksi riil atau struk asli. Push tiap tugas atau <=15 menit, checkpoint fold, tanpa force. Hanya `ml-v5`/branch subagen dan `v4-fixes`. Pilihan protokol ini adalah pre-registration; setiap perubahan sebelum fit harus dicatat, dihash dan disetujui koordinator, setelah fit tidak mengubah acceptance.
