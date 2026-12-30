# Model card — Antive Intent V4 (beku)

**TERVERIFIKASI** = dibaca dari bytes arsip yang hash cocok dan/atau kode Git; **DARI INGATAN** = catatan historis/laporan belum dihitung ulang; **TIDAK DIKETAHUI** = bukti belum tersedia. V4 tetap model produksi sampai keputusan rilis V5. M0 tidak melatih ulang model.

## Penggunaan dan batas

Klasifikasi teks Indonesia max 500 karakter: `purchase`, `expense`, `clarify` dalam urutan artefak `clarify, expense, purchase`. Label lama expense ialah **saran** untuk konfirmasi, termasuk konsumsi yang kuat tersirat; label baru V5 mensyaratkan uang pribadi benar-benar keluar, sehingga jangan salin label lama tanpa relabel. Model bukan diagnosis impulsivitas, saldo, ekstraksi harga, bukti transaksi, atau rekomendasi kredit. Tidak ada data rekening, identitas pengguna maupun API LLM yang diperlukan saat inferensi. Pengguna selalu mengonfirmasi draf. Inggris ditangani aturan terpisah.

## Artefak dan data

| Bukti | Nilai (TERVERIFIKASI) |
|---|---|
| Model publik | `antive/ai/ml/antive_intent/model_v4.json`, 2.835.853 byte, SHA-256 e8271d20c0f372944a4e50b33a3eea2444093e221257714a356b322007858032 |
| Latar SHAP | `antive/ai/explain/background.json`, 657.212 byte, SHA-256 91fe00408f3dde689926de62dda0a59745e3a97db6439a718af96130995ce9b3; n=4089, fit/model hash cocok |
| Fit asli | [fit.csv](../../research/v5/wip/archive/v4/training/fit.csv), SHA 4bb6b006edffe3438d9aa69301d69fdc8af752b368c9987caaab48d0e580823b; 4089 (clarify 1378, expense 1356, purchase 1355) |
| Dev asli | [development.csv](../../research/v5/wip/archive/v4/training/development.csv), SHA 3878e07b8118ebab69ded214bf361f8afa9bcc9cd333e11af8d44975a2b2e0d7; 466 (156/155/155) |
| Training asli | [train.py](../../research/v5/wip/archive/v4/training/train.py), SHA bb92263cf1b99a60ec828461bb6284e8eea85d04c08d334f81372a6b953f9dbf; CPython 3.12.16, NumPy 2.3.5, SciPy 1.17.0, sklearn 1.8.0 |
| Grid/hasil | [grid.csv](../../research/v5/wip/archive/v4/training/grid.csv), [dev_metrics.json](../../research/v5/wip/archive/v4/training/dev_metrics.json), [predictions_dev.csv](../../research/v5/wip/archive/v4/training/predictions_dev.csv) |

Data fiktif, 3891 warisan V3 + 198 tambahan ID (99 mahasiswa, 99 pekerja). Dev 406 warisan +60 baru. Kolom `id,group,source,label,text`; model hanya menerima text. Dokumen asli kandidat menyatakan semua contoh fiktif, penulis sintetis sama dan sebagian merupakan ekspansi pola. Fit memiliki 487 nilai group, dev 177. Audit V4 normalisasi: fit 4089 unik, dev 466 unik, tidak ada irisan string ternormalisasi; group literal dan pasangan source/group juga tidak beririsan. Ini belum membuktikan keluarga semantik tidak bocor. Tidak ada claim representatif penutur Indonesia.

## Pipeline dan optimisasi

1. Normalisasi dari kode V3 (spasi, case, ejaan/petunjuk yang dikenal, normalisasi angka). Lima blok `features(text)` dalam `signals.py`: karakter (19.229), kata/frasa (7.969), urutan isyarat peristiwa (1.670), konteks/bukti V3 (177), interaksi peristiwa V4 (529), total 29.574. Blok konteks/peristiwa menggunakan fitur buatan tangan dan regex; kontribusinya tidak sama dengan murni pembelajaran teks.
2. Untuk hitungan fitur c dan IDF halus sklearn, TF sublinear = 1+ln(c). Dalam blok b, x = TF·IDF / norma L2; IDF = ln((1+n)/(1+df))+1. Filter document frequency ≥2 pada fit. Konfigurasi skala blok s = [0.70,0.95,1.30,1.05,1.15]. Vektor training mengalikan x_b dengan s_b; koefisien ekspor mengabsorpsi s_b jadi runtime **tidak** mengalikan ulang.
3. Multinomial LR: z_k=b_k+Σβ_{ki}s_b x_i; softmax exp(z_k−max z)/Σexp. Objektif regularized weighted cross-entropy (L2; C=2; solver default LBFGS; toleransi 1e−5; max_iter 500; random_state 1216). Sample weight 3 untuk 198 baris ID baru, 1 untuk sisanya. Bobot 3 merupakan pilihan rancangan yang tercatat dalam skrip, **asal persis alasan empirisnya TIDAK DIKETAHUI**. Lama pelatihan juga TIDAK DIKETAHUI.
4. Grid: tiga vektor skala (.55,.90,1.25,.85,1.45),(.55,.70,.95,.55,2.05),(.70,.95,1.30,1.05,1.15) × C {2,6} × expense {0.55,0.65,0.72,0.80,0.85} × purchase {0.4,0.5,0.6,0.7} = 120 kombinasi keputusan, **6 model fit**, bukan 120 model fit. Rank tuple: memenuhi max FPR subset ≤.05 dan min recall expense ≥.70; kemudian .50·F1_legacy + .25·(F1_student + F1_worker) − .55·worst FPR − .15·max(0,.75−floor recall); lalu −worst FPR, floor recall. Terpilih C=2, expense .55, purchase .70. Nilai softmax bukan confidence terkalibrasi.
5. Guard V4 memeriksa tindakan/pelaku/waktu/dana dan dapat menahan hasil; aturan U1, U2, U3 dan draf memeriksa kasus lain; FX serta English dapat melewati model. Baca `antive/ai/drafts.py`, `extract.py`, `ml/guarded.py`, `ml/universal_intent.py`. SHAP menjelaskan logit mentah sebelum semua guard. BUG historis: `contrast.py` belum merekam U3/draf; jangan menganggap label panel selalu final.

## Evaluasi historis

Metrik dev dihitung ulang A1 dari predictions_dev.csv (bukan train ulang). Untuk V4 setelah guard, true rows/columns = clarify/expense/purchase; matrix [[143,0,13],[13,140,2],[10,0,145]]; 428/466, macro-F1 .91932874, false expense 0/311. Precision/recall tiap kelas: clarify .861446/.916667; expense 1/.903226; purchase .90625/.935484. Sebelum guard setelah threshold: 428/466 macro-F1 .91879392; 3 salah-expense. V3 pada dev yang sama 413/466 macro-F1 .88723227. **Dev dipilih untuk tuning**, termasuk subset 30 mahasiswa dan 30 pekerja, tidak dapat dianggap uji baru.

DARI INGATAN / hasil yang tercatat di [docs/evaluasi-ai-antive.md](../evaluasi-ai-antive.md): 72 uji sintetis lama V4/V4b, 61/72 vs 62/72; macro-F1 guard 0.8499 vs .8632. Bytes set 72 dan model V4b belum ditemukan; jangan menyajikannya sebagai hasil reproduksi. HTTP penuh berbeda (laporan peninjau 126/150 ~.841) dari jalur V4+guard 132/150 ~.880. 150 lama, 466, U3, 72 lama semuanya terbuka/hasil regresi, bukan holdout V5. [Handoff baseline](../ai-handoff.md) mencatat U3 117/120 dan dev HTTP 410/466; file yang diperlukan berhasil ditemukan, replay independen akan dilakukan setelah arsip dipasang.

## Contoh inferensi yang dihitung ulang (read-only, 30 Des 2026)

Kalimat fiktif `Mau beli sepatu flash sale Rp275 ribu, bayar tunai`. Karakter cocok 166, contoh ' m', 'ma', 'au'; kata 18: 'mau', 'beli', 'sepatu', 'rp', 'nominalangka'; urutan 8: 't:plan', 't:buy', 't:pay', 't:plan|buy'; konteks 10: 'flag:money', 'flag:plan', 'flag:action'; peristiwa 55: 'event:action', 'event:actualpay', 'event:intended'. Logit [-.48299676,-2.43224435,2.91524111], softmax [.03220225,.00458499,.96321275]. Argmax purchase, ambang .70 lulus, gate V4 purchase; U1/U2 tidak mengubah. Panel contrast purchase−clarify: titik dasar −.68501013, konteks/peristiwa +4.12403880, ejaan/kata −.92122682, urutan +.88043602; margin final 3.39823788, galat aditif 0. Kontribusi interventional linear: φ_i = β_i(x_i−μ_i), per kelas atau selisih kelas; μ rata-rata fitur fit. Korelasi blok membuat atribusi antarfitu​r tidak unik untuk interpretasi kausal. Skor .9632 **bukan** akurasi/populasi/kondisi psikologis. Draf tidak mencatat transaksi.

Perintah read-only: `python -B -c "from antive.ai.explain.contrast import explain_contrast; print(explain_contrast('Mau beli sepatu flash sale Rp275 ribu, bayar tunai'))"`. Untuk reproduksi training sesudah G1, gunakan salinan lengkap runtime historis dan folder keluaran baru `python -B training/train.py hasil_baru`, jangan menimpa artefak production. Untuk runtime, hash bobot dan latar tetap diperiksa; toleransi paritas historis <1e−10.


### Paket reproduksi yang dipulihkan

Runtime historis standalone disimpan di `research/v5/wip/archive/v4/` (termasuk V3 model.json asli dan V4 beku). Jalankan tes runtime saja sebelum G1. Folder output training wajib baru; reproduksi setelah G1, bukan menimpa model production. A3 memeriksa independen hash 11 file, normalized/group overlap nol, 6 fits ×20 threshold =120 kandidat, objective terpilih 0.953768. Hasil dev masih tuning, bukan holdout. `research/v5/wip/archive/replay/` menyediakan 120 lama U3 dan prediksi dev 466 untuk evaluator HTTP. 97 skenario dan hasil XGB juga dipulihkan di `archive/xgboost/`, bukan model production.
