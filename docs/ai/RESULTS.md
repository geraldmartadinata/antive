# Hasil penelitian Antive: V4 tetap dipakai, V5 ditolak

**Kesimpulan utama.** V5 L2 memperbaiki macro-F1 sebesar 2,9 poin pada validasi silang data sintetis, tetapi pada 120 kalimat uji yang ditulis manusia nilainya justru turun 5,6 poin dibanding V4. Kedua kandidat V5 juga gagal batas kesalahan pengeluaran pada regresi terbuka. Karena itu **V4 tetap menjadi model produksi; tidak ada rilis V5, penyesuaian ambang, pelatihan ulang, atau pengujian holdout ulang.** Hasil negatif ini merupakan temuan penelitian, bukan kesalahan yang boleh disembunyikan.

## Cara membaca hasil

Antive mengklasifikasikan maksud kalimat menjadi rencana pembelian (*purchase*), pengeluaran aktual uang sendiri (*expense*) atau perlu klarifikasi (*clarify*). Model ini bukan pengukur psikologis impulsivitas. Seluruh keluaran transaksi berupa draf yang perlu dikonfirmasi pengguna. *Macro-F1* adalah rata-rata F1 ketiga kelas, dengan bobot sama. Recall adalah proporsi contoh dari kelas yang benar yang berhasil dikenali. Salah menjadi pengeluaran (*false expense/FE*) adalah kasus berlabel rencana atau klarifikasi yang salah dirutekan sebagai pengeluaran, bukan bukti transaksi benar-benar tersimpan.

Angka mentah, setelah ambang, setelah aturan pengaman, dan keluaran API HTTP penuh berbeda; **HTTP penuh** paling relevan bagi pengguna. Uji pengembangan utama terdiri dari 1.500 contoh sintetis (300 keluarga skenario, 500 per kelas), lima fold luar berkelompok, tiga fold dalam untuk tuning; set dev 150/30 keluarga tidak dipakai pada OOF utama. CI95 macro-F1 sintetis adalah bootstrap per keluarga (5.000 replikasi, seed 1216; ablasi memakai stratifikasi dan seed 20261230). FE dilaporkan dengan denominator kelas bukan pengeluaran dan interval Wilson dalam JSON sumber. Pada holdout 120, bootstrap berpasangan dikelompokkan per label dengan unit baris dan seed 1216. CI menunjukkan ketidakpastian sampel, bukan jaminan untuk populasi.

## RQ1 — Apakah V4 dapat direproduksi dan data benar-benar dipisahkan?

| Pemeriksaan | Hasil | Arti |
|---|---|---|
| Artefak V4 | fit 4.089; dev 466; skrip pelatihan, grid, prediksi, runtime, U3 dan XGBoost dipulihkan; 11 hash cocok | Resep historis tersedia |
| Ulang V4 | grid, prediksi, fit/dev identik; koefisien berbeda maks 1,27343e-13; probabilitas berbeda maks 1,17462e-13 | Perbedaan floating-point terakhir, artefak produksi tidak diganti |
| Dev historis 466 | 428/466; F1 .919329; FE 0/311 | Data tuning, bukan holdout |
| Set lama 150 | raw .919663; ambang .920699; pengaman .880020; HTTP produksi .841037; patch parser HTTP .880020, FE tetap 0/100 | Enam kasus “dong” diperbaiki, belum bukti umum |
| Split 750 lama (karakter+kata) | acak F1 .992008; grouped .901358; uji templat lama .548856; skenario bersama split acak 727/750 vs grouped 0 | Split acak memberi estimasi optimistis |
| Korpus V5 | 1.650 baris/330 keluarga: train 1.500/300, dev 150/30, 500/50 per kelas; tepat/normalisasi duplikat dan overlap keluarga 0; 94 near-pair satu keluarga dari 1.360.425 perbandingan; cross-family/cross-split 0 | Pembagian lebih ketat, bukan bukti bahasa alami |
| Pemeriksaan label | audit 98/100 sebelum koreksi, 100/100 setelah koreksi pada sampel yang sama | Bukan akurasi model |

Grid lama 120 konfigurasi berarti enam fit ×20 pasangan ambang. Nama LLM, prompt, urutan penulisan pola dan data uji historis belum dapat dibuktikan. Set buta lama 72, tambahan 240/bobot V4b, serta OCR lama 40×5 belum ditemukan. Sumber: [Audit T1–T10](AUDIT_T1_T10.md), [model card V4](MODEL_CARD_V4.md), [riwayat](TRAINING_HISTORY.md), [data card](DATA_CARD.md). Seluruh data pengembangan bersifat sintetis/terbuka.

## RQ2 — Apa manfaat model belajar dibanding aturan saja dan V4 pada data sintetis?

| Sistem | Raw F1 | HTTP benar/1.500 | HTTP macro-F1 (CI95 keluarga) | HTTP FE/1.000 | Biaya rata-rata HTTP | Δ F1 vs V4 HTTP (CI95 berpasangan) |
|---|---:|---:|---|---:|---:|---|
| B0 aturan saja | .365705 | — | — | — | — | — |
| B1 V4 | .826789 | 1151 | .7729 [.7406,.8018] | 1 | .2500 | patokan |
| B2 LR karakter+kata | .873833 | 1169 | .7827 [.7511,.8120] | 2 | .2420 | +.0097 [-.0128,.0326] |
| L1 LR lima blok | .908911 | 1217 | .8151 [.7869,.8401] | 0 | .2027 | +.0422 [.0246,.0611] |
| L2 LR tiga blok | .887179 | 1197 | .8021 [.7741,.8281] | 0 | .2207 | +.0292 [.0111,.0481] |
| L3 SVM lima blok | .909466 | 1231 | .8237 [.7954,.8484] | 2 | .2047 | +.0507 [.0321,.0703] |

B0 raw FE 722/1.000, bukan HTTP. B1 ambang .810342, pengaman V4 .780943. L1–B2 raw +.03508 CI [.01122,.05862] dan L1–B1 raw +.08212 [.05783,.10690] menunjukkan kontribusi pembelajaran dan fitur **pada benchmark ini**, bukan bukti superioritas bahasa manusia. L1 HTTP recall klarifikasi/pengeluaran/rencana .962/.660/.812 vs B1 .974/.652/.676; Δ recall rencana +.136 CI [.08958,.18542], pengeluaran +.008 dan klarifikasi -.012 keduanya CI meliputi nol. Δ biaya L1–B1 -.04733 CI [-.074,-.022]. B1 adalah commit produksi 65cabdb dengan parser aslinya, sedangkan kandidat memakai parser terintegrasi; perbandingan HTTP bukan efek classifier saja. FE 0/1.000 masih mempunyai batas atas Wilson .3827%. Model opsional C1 tidak dilatih. Sumber: `research/v5/shap/folds/pooled_http.json`, 25 laporan fold HTTP (ed923702), [protokol](EVAL_PROTOCOL.md).

## RQ3 — Apakah kalibrasi/ambang membantu, dan apa biayanya?

| Model | Raw F1 (CI95) | F1 setelah ambang (CI95) | FE raw→ambang/1.000 | NLL sebelum→sesudah | Brier sebelum→sesudah | ECE sebelum→sesudah |
|---|---|---|---:|---:|---:|---:|
| B2 | .8738 [.8479,.8972] | .8486 [.8219,.8743] | 58→7 | .4605→.3245 | .2391→.1757 | .1761→.0136 |
| L1 | .9089 [.8895,.9269] | .8789 [.8556,.8995] | 27→3 | .2586→.2622 | .1383→.1391 | .0183→.0127 |
| L2 | .8872 [.8658,.9064] | .8633 [.8391,.8851] | 29→5 | .3145→.3026 | .1676→.1642 | .0447→.0162 |
| L3 | .9095 [.8898,.9282] | .8869 [.8645,.9078] | 26→9 | .3907→.2585 | .1874→.1353 | .1729→.0138 |

Ambang lebih konservatif mengurangi FE, tetapi dapat memperburuk recall. NLL adalah negative log-likelihood, Brier mengukur kesalahan probabilitas, ECE merangkum selisih probabilitas dengan akurasi empiris; lebih kecil lebih baik pada set terkait. L1 Δ NLL +.003605 CI [-.002728,+.010618], Δ ECE -.005528 [-.018878,+.010396], keduanya tidak meyakinkan. L2 Δ NLL -.011875 [-.025712,+.003157], Δ ECE -.028445 [-.047999,-.000556]. B2 dan L3 memperbaiki NLL dengan interval tidak mencakup nol. Kalibrasi sintetis bukan probabilitas psikologis atau keyakinan yang terjamin pada pengguna. Sumber: `research/v5/results/calibration/aggregate_*.json`, reliability/risk-coverage CSV dan 20 checkpoint.

## RQ4 — Blok fitur mana yang berguna, dan apakah data lebih banyak membantu?

| Eksperimen raw OOF | Hasil | Δ terhadap L1 (CI95 jika tersedia) |
|---|---|---|
| Buang sequence | F1 .878817 | -.030095 [-.045071,-.015947] |
| Buang context | F1 .895603 | -.013308 [-.026137,-.000326] |
| Buang word | F1 .900407 | -.008504 [-.016357,-.000933] |
| Buang character | F1 .905654 | -.003257 [-.008533,.002917] |
| Buang event | F1 .918794 | +.009883 [-.000900,.021297] |
| Hanya sequence | F1 .892999 | -.015912 [-.032577,.000619] |
| L2 tiga blok | F1 .887179 | -.021732 [-.033929,-.009894] |
| L3 SVM | F1 .909466 | +.000555; CI memuat nol |
| Kurva belajar 10/25/50/100% | F1 .861853/.859064/.885474/.908911 | 24/60/120/240 keluarga train per fold |
| Eksperimen lama fit 500, uji 150 | char+word .548856; lima blok .919363; handcrafted .912665 | historis, tidak independen |

75 fit ablasi/kurva belajar baru, plus lima L1 referensi, diperiksa independen (17 hasil, 816 nilai/CI oleh A1 dan 272 interval oleh A6). LC100 memakai hasil L1 yang sama, bukan fit baru. Sequence berkontribusi pada data ini; pengaruh fitur terkait dan tidak kausal. Drop-event tidak ditetapkan sebagai kandidat rilis; jangan memilihnya setelah melihat hasil. Kurva awal tidak monoton, 100% terbaik dari titik yang diuji, bukan jaminan data tambahan sintetis membantu. Sumber: [tabel lengkap dan CI](../../research/v5/results/ablation/SUMMARY.md), [CSV ablasi](../../research/v5/figures/ablation_summary.csv), [CSV learning curve](../../research/v5/figures/learning_curve.csv).

## RQ5 — Seberapa tepat ekstraksi dan apakah SHAP sesuai dengan keputusan aplikasi?

| Pemeriksaan | Hasil | Batas |
|---|---|---|
| Slot harga | 139/143 tepat (97,2%); salah isi 2/162 | Raw sebelum pengaman salah 5/162 |
| Slot tenor | 74/74; salah 0 | Sintetis |
| Nama barang | 154/156 | Raw salah 8/162 |
| Metode bayar / DP / biaya | 132/136; 64/65; 73/74 | Bunga raw 62/62 tetapi tidak diekspos HTTP |
| Panel V4 setelah patch | 305/305 label tersedia cocok; tujuh FX bypass tanpa SHAP | Gabungan 150 lama dan slot162 |
| SHAP V4 top deletion vs kontrol, 50 pasang | penurunan margin rata-rata 6.5201 vs 1.3684; Δ 5.1518 [4.3810,5.9225] | Aditivitas/faithfulness pada fixture, bukan kausalitas |
| V4 perubahan item/harga/negasi/waktu masing-masing 50 pasang | Δ margin .0848/0/10.5564/9.5911; perubahan draf 0/0/50/45 | Perubahan fitur tidak menjamin pemahaman manusia |
| Kandidat SHAP OOF | masing-masing 1.500/1.500 cocok dan aditif; B1 produksi panel 1.473/1.500 cocok | Bukan bukti kebenaran label |

Audit 50 kesalahan unik sintetik L1: 45 label didukung, 5 ambigu tidak direlabel; 283 error HTTP ditelusuri: asal raw 102, ambang 78, pengaman V4 75, U2 3, U3 6, ekstraktor 19. L2 top deletion final Δ2.935924 [2.481204,3.390643], 45/50 positif; item/harga tidak mengubah hasil, negasi/waktu 50/50. Sumber: [slot](../../research/v5/slots/README.md), [analisis kesalahan](ERROR_ANALYSIS.md), `research/v5/shap/`. Tidak ada bukti bahwa penjelasan model mengubah perilaku pengguna.

## RQ6 — Apakah pertanyaan adaptif Regret Lab lebih efisien dan indeks mengukur perilaku?

| Skenario simulasi | Jumlah pertanyaan sekarang | Urutan tetap | Hasil |
|---|---:|---:|---|
| Matched | 5.3400 | 5.3175 | Tidak hemat ≥1 pertanyaan |
| Shifted | 5.3508 | 5.3300 | Tidak hemat ≥1 pertanyaan |
| Uniform | 5.3842 | 5.3712 | Tidak hemat ≥1 pertanyaan |
| Sensitivitas bobot ±1 | 6,1541–12,8694% berubah kategori | — | Indeks sensitif terhadap rumus |

28.800 sesi sintetis / 5.346 jalur, MAE deskriptif <5. Empat hash hasil direproduksi persis. Kesimpulan: sebut “urutan pertanyaan berbasis perolehan informasi”, bukan efisiensi adaptif terbukti. Posterior memilih pertanyaan, bukan probabilitas penyesalan. Studi impulsivitas sama sekali belum dilatih; [protokol prospektif](IMPULSIVITY_STUDY_PROTOCOL.md) saja. Sumber: [Regret Lab](../../research/v5/regret/README.md).

## RQ7 — Apakah pelurusan OCR memperbaiki foto miring?

| Uji | Sebelum | Sesudah |
|---|---:|---:|
| 40 contoh gambar sintetis baru bersih | 40/40 | 40/40 |
| Kemiringan +5° | 0/40 | 40/40 |
| Kemiringan −5° | 0/40 | 40/40 |
| Seluruh tujuh sudut (0°, ±2°, ±5°, ±10°) | lihat laporan | 280/280; 0 salah |
| HTTP lokal tiga contoh | — | 3/3; tanpa consent 403 |

Model RapidOCR PP-OCRv6 siap pakai, bukan dilatih oleh Antive. Benchmark lama 40×5 belum dipulihkan; hasil baru pada struk generatif bukan validasi struk nyata. Sumber: [laporan OCR](../../research/v5/ocr/README.md).

## RQ8 — Apakah kandidat final memenuhi syarat regresi dan operasional?

| Set uji / ukuran | V4 | L1 C2 | L2 C.5 |
|---|---|---|---|
| Old 150 — F1; FE | .841037; 0/100 | .7812; 0/100 | .776544; 0/100 |
| Dev lama 466 — F1; FE | .881675; 0/311 | .8313; 2/311 | .821972; 1/311 |
| U3 120 — F1; FE | .975102; 0/80 | .9668; 0/80 | .966768; 0/80 |
| Dev baru 150 — F1; FE | .746394; 0/100 | .8243; 2/100 | .805280; 2/100 |
| Model+background (byte) | — | 3.509.912 | 252.555 |
| Warm predictor p95 (ms; CI95; n250) | — | 7.239076 [6.309,8.844] | 24.875754 [20.762566,38.538471] |
| HTTP lokal p95 (ms; n250) | — | 21.730269 | 88.531485 |
| SHAP operasional | — | 660/660 | 660/660 |
| Putusan rilis sebelum locked | tetap aktif | GAGAL | GAGAL |

D06 memilih L1 dengan FE terkecil, biaya terendah di antara kandidat FE0; C2 dari grid inner OOF. Full-train OOF memberi T=.97661770035, ambang rencana .55/pengeluaran .85. L1 gagal regresi sehingga satu fallback yang sudah ditetapkan, L2 C.5, dicoba sebelum holdout; T=.8096070778971628, ambang rencana .60/pengeluaran .85. Tidak ada kandidat ketiga atau retuning terhadap regresi. Kesalahan mencakup penerimaan transfer dan perpindahan saldo sendiri. Syarat ukuran dan latensi berhasil, tetapi keselamatan gagal. Timing dua kandidat dilakukan pada waktu berbeda di host bersama, tidak menyatakan ukuran lebih kecil selalu lebih cepat (maks L2 predictor 302 ms). SHAP label final 886/886 pada masing-masing kandidat, operasi aditif tidak menjamin label benar. Sumber: `research/v5/shap/final_l1/open_regression_summary.json`, `research/v5/shap/final_l2/open_regression_summary.json` serta model card dan `candidate_audit.json`. Audit ketat 43/43 pada 2836820, frozen 64 hash cocok, enam smoke sintetis, Python 156/157 (satu skip lama), Node 22/22; [reproduksi](../../research/v5/audit/REPRODUCTION_FINAL.json).

## RQ9 — Apakah keuntungan sintetis berpindah ke 120 kalimat uji yang ditulis manusia?

**Hasil eksternal yang diserahkan pemilik/Claude pada 30 Desember 2026.** Claude melaporkan satu eksekusi utama pada commit frozen `a8e31058d46e6037a48500130e80051fa8a37393` (V5 L2), pembanding V4 produksi `65cabdb553c9c162741453dcf3ae2f29c1e6fa25`, tanpa perubahan kode. 120 kalimat uji yang ditulis manusia (40 per kelas). Kalimat ditulis manual oleh anggota tim berdasarkan skenario yang disusun dengan bantuan AI. Dilaporkan tidak ada duplikat persis atau Jaccard ≥.8 terhadap sembilan file data repo. Satu label checkout paylater disesuaikan menurut panduan sebelum uji; hasil label asli dan tanpa tujuh kalimat ambigu merupakan analisis sensitivitas yang dilaporkan telah ditetapkan sebelumnya. Saat evaluasi V5, tim evaluator internal hanya menerima agregat, bukan kalimat, ID individual, maupun prediksi per baris; identitas dan hitungan agregat bisa dicocokkan, tetapi input privat, independensi penulis, pra-register dan CI bootstrap tidak dapat direplikasi oleh tim dari agregat saja.

| Ukuran (HTTP penuh; n120 kecuali dicatat) | V4 | V5 L2 | Δ V5–V4 (CI95 berpasangan) |
|---|---|---|---|
| Benar; akurasi | 82; 68,3% | 77; 64,2% | −4,2 poin [−10,0;+1,7] |
| Macro-F1 (CI95) | .682 [.596,.758] | .626 [.540,.705] | −.056 [−.124,+.007] |
| Recall rencana | 27/40 (67,5%) | 27/40 (67,5%) | 0 poin [−10,0;+10,0] |
| Recall pengeluaran | 18/40 (45,0%) | 12/40 (30,0%) | −15,0 poin [−27,6;−2,5] |
| Recall klarifikasi | 37/40 (92,5%) | 38/40 (95,0%) | +2,5 poin [0,+7,5] |
| FE (Wilson CI95) | 3/80 (3,75%) [1,28%;10,45%] | 2/80 (2,50%) [0,69%;8,66%] | satu lebih sedikit; masih gagal batas nol |
| Rata-rata biaya; cakupan non-clarify | .575; 41,67% | .5417; 35,83% | deskriptif |
| Sensitivitas label asli (n120) | .675 | .619 | −.056 [−.124,+.006] |
| Sensitivitas tanpa 7 ambigu (n113) | .715 | .647 | −.068 [−.137,−.003] |
| Model+background | 3.493.065 byte | 252.555 byte | ukuran L2 <10 MB |
| Warm predictor p95 lokal (n116/n120) | 2,685 ms | 4,304 ms | L2 <50 ms |
| HTTP ASGI p95 lokal (n120) | 9,617 ms | 11,602 ms | bukan latensi hosting |
| SHAP aditif; label HTTP sama | 116/116; 115/116 | 120/120; 120/120 | L2 lulus |

Empat syarat mutu holdout gagal: FE 0/80; F1 harus lebih tinggi; batas bawah CI Δ F1 harus >−.03; dan recall per kelas tidak boleh turun >5 poin. Ukuran, p95 predictor, serta SHAP L2 lulus. Hasil V4 dan L2 sama-sama turun dari validasi silang sintetis, masing-masing .773→.682 dan .802→.626. CI Δ F1 mencakup nol, jadi tidak menyimpulkan V5 pasti lebih buruk di populasi, tetapi batas non-inferiority yang disyaratkan tidak terpenuhi. Recall pengeluaran turun dengan CI seluruhnya negatif pada set ini. Aplikasi cenderung mengklarifikasi: 70/120 V4 dan 77/120 L2. Pada L2 raw recall pengeluaran 75% (30/40), ambang 37,5% (15/40), dan HTTP 30% (12/40); raw FE 14/80, setelah ambang 5/80, HTTP 2/80. Raw→ambang merusak 18 hasil benar dan memperbaiki 9. Tidak cukup sekadar menurunkan ambang. V4 4 bypass awal (raw n116), L2 raw n120; gunakan HTTP untuk perbandingan utama.

Claude melaporkan pola kelemahan tanpa kutipan: kata kerja informal transaksi lampau, membeli untuk pihak lain, niat tersirat, campur Inggris, singkatan berat dan transaksi pihak lain dengan kata ganti santai. Sebagai eksplorasi **post hoc** setelah uji, Claude melaporkan V4 dengan parser branch perbaikan: 85/120, F1 .707, Δ +.025 [0,+.058], tiga membaik, nol memburuk, FE tetap 3/80. Ini sinyal eksploratif pada set yang sudah terbuka secara agregat, bukan acceptance rilis dan bukan alasan mengetes kandidat lain pada set ini.

Arsip agregat (tidak mengandung kalimat/hasil per baris): [hasil-uji-terkunci-agregat.json](../../research/v5/results/locked/hasil-uji-terkunci-agregat.json). Identitas dilaporkan: input SHA256 `e98de26214a1817079e6f065422c08365cf5f0fd8843505600493b136381e461`; manifest `3a6e79dc509e69aa064e80521e93a944cc32b80d1e63fba0745c4f0e810360e7`; evaluator `94ac43b12a8633cfa3ed0bbda52cff6a7b480c0d0cf37ddcbdfc2ce4480b36e5`; rencana analisis dilaporkan terkunci sebelum uji `ca5222d699af89d3de7ad62274555174366d7efd722376f9d15c5acd0acbe034` (tidak dibagikan berkas rencananya). Tidak ada rerun oleh tim.

**Set owner_locked sudah terpakai dan tidak boleh menjadi holdout atau dasar pemilihan ulang V5.** Pemilik kemudian menyetujui pemakaian untuk pengembangan V4c saja dengan pemisahan human_dev/human_val, bukan perhitungan ulang hasil resmi V5. L1/L3 tidak diuji pada set ini. V4 masih mempunyai FE dan recall pengeluaran yang rendah; “tetap produksi” tidak berarti tanpa kesalahan. Pengujian selanjutnya memakai protokol dan ambang yang ditetapkan sebelum uji. M5.2 selesai sebagai evaluasi, keputusan rilis V5 tetap ditolak; tidak ada perubahan pada produksi.

## V4c — hasil E0 sampai E3 (30 Desember 2026)

**Semua kandidat E1–E3 ditolak; hentikan eksperimen.** Protokol [V4C_PROTOCOL.md](V4C_PROTOCOL.md) SHA256 `42975a1329a0190bcad4f7f071547e06fcd2c6e0af8b93b80f6cae15a5005b12` dipin sebelum fit. 120 kalimat uji yang ditulis manusia telah digunakan untuk evaluasi V5 dan sekarang berstatus pengembangan: 60 human_dev dan 60 human_val. Hasil resmi V5 tetap pada label saat uji; tujuh label disesuaikan untuk penggunaan V4c. E1/E2 fit 4.796 baris (4.089 legacy V4, 60 human_dev, 647 AI/239 keluarga); evaluasi human_val hanya A5, satu kali per eksperimen. V4c bukan uji baru dari banyak pengguna atau ukuran impulsivitas. 

### RQ10 — Apakah augmentasi, cue informal dan ambang memperbaiki hasil pada kelima set?

Setiap sel: jumlah benar / Macro-F1 / false-expense. Seluruh angka memakai keluaran HTTP penuh dan label asli set masing-masing, bukan raw model. FE adalah salah menjadi pengeluaran, bukan transaksi benar-benar tersimpan.

| Set (n) | E0 benar/F1/FE | E1 | E2 | E3 |
|---|---|---|---|---|
| old150 (150) | 132/150 · 0.880020 · 0/100 | 132/150 · 0.880020 · 0/100 | 131/150 · 0.873440 · 0/100 | 131/150 · 0.872977 · 0/100 |
| recovered466 (466) | 416/466 · 0.893865 · 0/311 | 416/466 · 0.893955 · 0/311 | 415/466 · 0.891841 · 0/311 | 412/466 · 0.885358 · 0/311 |
| u3_120 (120) | 118/120 · 0.983332 · 0/80 | 118/120 · 0.983332 · 0/80 | 118/120 · 0.983332 · 0/80 | 117/120 · 0.974992 · 0/80 |
| new_dev150 (150) | 111/150 · 0.746394 · 0/100 | 113/150 · 0.758833 · 1/100 | 117/150 · 0.786138 · 0/100 | 116/150 · 0.779716 · 1/100 |
| human_val (60) | 44/60 · 0.723563 · 2/42 | 44/60 · 0.724691 · 3/42 | 44/60 · 0.724691 · 3/42 | 46/60 · 0.754656 · 3/42 |

E1 memperbaiki sebagian kasus set sintetis tetapi FE naik. E2 menghilangkan kenaikan FE pada new_dev150, namun FE human_val tetap bertambah. E3 memperbaiki dua jawaban bersih pada human_val dibanding E0 (3 membaik, 1 memburuk), tetapi FE tetap lebih tinggi. Semua F1 set lama dalam batas turun ≤2 poin. [Agregat lengkap](../../research/v4c/results/evaluation_summary.json) memuat CI95 per set, paired deltas/recall dan transisi. 

### RQ11 — Apakah OOF cukup untuk memilih ambang?

| Eksperimen | OOF held-new n=707 / 240 keluarga, benar | Macro-F1 | Recall expense | FE /473 |
|---|---:|---:|---:|---:|
| E0 | 574 | .817259 | 174/234 | 6 |
| E1 | 591 | .840215 | 175/234 | 6 |
| E2 | 591 | .840006 | 174/234 | 6 |
| E3 | 598 | .849017 | 175/234 | 6 |

E1 dipilih sebagai parent E3 dari OOF saja (FE sama, expense recall lebih tinggi daripada E2). Grid 441 pasangan seluruhnya memenuhi cap FE E0=6; aturan deterministik memilih expense .60/purchase .50, tanpa fit baru. Direct full HTTP parity 707/707. OOF F1 E3−E0 +.031757 [+.018503,+.046246], tetapi kenaikan recall expense hanya 1/234. Kinerja OOF tidak cukup untuk memastikan manfaat pada human_val. [Seleksi](../../research/v4c/results/E3/selection_summary.json), [audit akhir](../../research/v4c/audit/E3_FINAL_REVIEW.md).

### RQ12 — Apakah kandidat memenuhi gerbang validasi dan operasional?

| Eksperimen | Macro-F1 [CI95] | Δ vs E0 [CI95] | Recall purchase/expense/clarify | FE | p95 maks lima set | Putusan |
|---|---|---|---|---|---|---|
| E0 | 0.723563 [0.602437, 0.828404] | — | 73.68% / 50.00% / 91.30% | 2/42 | 56.12 ms | Patokan |
| E1 | 0.724691 [0.606042, 0.834046] | 0.001128 [-0.042151, 0.047516] | 78.95% / 50.00% / 86.96% | 3/42 | 14.64 ms | Gagal |
| E2 | 0.724691 [0.606042, 0.834046] | 0.001128 [-0.042151, 0.047516] | 78.95% / 50.00% / 86.96% | 3/42 | 10.04 ms | Gagal |
| E3 | 0.754656 [0.640403, 0.861156] | 0.031093 [-0.016686, 0.093978] | 89.47% / 50.00% / 86.96% | 3/42 | 16.90 ms | Gagal |

Recall expense semua 9/18=50%; target minimal 11/18. FE E1/E2/E3 3/42 > E0 2/42. E1 dan E3 juga gagal batas FE new_dev150 1/100 >0. E3 F1 human_val lebih tinggi 3,11 poin tetapi CI silang nol; **hasilnya lebih tinggi, tetapi belum pasti**. Kandidat E1/E2/E3 ukuran model+background masing-masing 4.597.197 / 4.644.412 / 4.597.196 B, p95 <50ms di semua set, SHAP 946/946 aditif dan label akhir cocok tiap kandidat. P95 baseline 56,12ms pada host bersama bukan syarat kandidat. E2 timing mungkin sebentar tumpang tindih proses selector ~3 detik; tidak ada rerun. Audit independen konsistensi agregat, hash, privacy scan dan replay matematis portable lulus; CI berpasangan tidak dihitung ulang dari private row cache. 

### RQ13 — Perjalanan model dan keputusan

| Model | Set & n | F1 HTTP | Putusan |
|---|---|---:|---|
| V4 produksi | 120 kalimat uji yang ditulis manusia; hasil resmi V5 | .681833 | Patokan V5 |
| V5 L2 | set yang sama, n120 | .625542 | Ditolak |
| V4 + parser fix (E0) | human_val n60, label pengembangan | .723563 | Patokan V4c; PR #8 terpisah |
| V4c E1 | human_val n60 | .724691 | Ditolak |
| V4c E2 | human_val n60 | .724691 | Ditolak |
| V4c E3 | human_val n60 | .754656 | Ditolak |

Set n120 V5 dan subset n60 V4c berbeda label dan komposisi; **jangan bandingkan sebagai satu uji head-to-head**. Tidak ada versi V4c yang memenuhi seluruh acceptance. Tidak ada kandidat rilis dibekukan, tidak ada eksperimen kelima, dan 60 kalimat uji baru untuk Claude tidak diminta atau dievaluasi. V4 tetap model produksi; PR #8 pemilik yang akan merge. [Patch parser tambahan](../../research/v4c/parser_fixes/README.md) berdiri terpisah dari PR dan eksperimen: 886 HTTP paired, nol perubahan label/harga, tujuh nama item diperbaiki, 115 Python lulus satu skip opsional, 22 Node. Ketiga contoh saldo/waktu/kata ganti diuji; kasus saldo tidak menghasilkan harga draf. Tidak mengubah protokol atau hasil eksperimen.

**Verifikasi akhir:** [audit restore](../../research/v4c/audit/FINAL_RESTORE_REVIEW.md) mencocokkan 13 arsip aman (39 file), 8/8 hash agregat dan 20 confusion matrix dari clone sparse bersih, tanpa penilaian ulang human_val. Semua kandidat tetap ditolak.
