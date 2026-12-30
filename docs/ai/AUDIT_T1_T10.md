# Audit T1–T10 dan status bukti Gerbang 1 (terverifikasi)

Baseline main `65cabdb553c9c162741453dcf3ae2f29c1e6fa25`, integrasi awal `0dce08a`. Jangan mencampur set lama dan uji locked baru. Gerbang 1 lulus setelah audit independen. Saat dokumen ini dikunci belum ada pelatihan baru.

| Temuan | Status dan tanggapan |
|---|---|
| T1 data V4 hilang | **Bantah setelah pemulihan**: A1 menemukan fit.csv asli 4089 dan hash identik dengan catatan sebelumnya, 466 dev, train.py, grid, dev predictions, U3 120 serta 97 skenario XGB. A3 independen memeriksa 11 hash; arsip lengkap sudah diintegrasikan dan replay HTTP root lulus. V4b 240, 72 blind, dan 40×5 RapidOCR belum ditemukan. Tidak ada rekonstruksi seolah asli. |
| T2 | **Setuju**: root dan A6 replay 150 lama: 138/150 F1 .919663 raw; 138/150 .920699 threshold; V4 gate saja 133/150 .887691; U3 guarded 132/150 .880020; HTTP 126/150 .841037, false-expense0/100. `research/v5/audit/replay_v4.json`. |
| T3 | **Setuju parsial**: 92.3292% absolut contrast berasal dari cue/context/event pada 150 lama. A4 setelah G1: 500 fit, old150 raw char+word .548856, all5 .919363, handcrafted .912665; direction consistent, reviewer config unknown so exact numbers differ. Signals pertama terlihat di Git 19 Des dan fixture pertama 6 Des; apakah penulis memeriksa setiap kalimat sebelum regex dibuat **TIDAK DIKETAHUI**. Dokumen arsip menyatakan iterasi dengan set regresi terbuka; bukan bukti independensi. |
| T4 | **Risiko benar**, A4 post-G1 reproduces row-random .992008 vs recorded scenario group .901358, 727/750 shared scenario vs0; original template split .548856. No claim exact reviewer .48. Gunakan family group nested CV, dan replay perbandingan lama hanya sebagai regression diagnostic setelah gate, bukan ukuran generalisasi. |
| T5 | **Setuju**: tiga contoh slang raw clarify .955970/.993511/.981349 dan HTTP clarify. Softmax belum terkalibrasi. |
| T6 | **Setuju**: 0/48 Wilson upper .0741001, 0/100 .0369935, 0/80 .0458181. Selisih satu kalimat V4b tidak membuktikan keunggulan. |
| T7 | **Setuju**: 243 terminal paths sepatu -> satu himpunan 5 pertanyaan, 30/121 simpul memiliki beberapa kandidat. Root rerun 4 strategi 28,800 sesi: tidak menghemat ≥1 pertanyaan; sebut urutan berbasis information gain, bukan adaptif terbukti efisien. |
| T8 | **Setuju**: +43 poin pada 162/243 jalur non-urgent, 0 pada urgent. Sensitivitas bobot ±1 mengubah kategori 6.1541–12.8694% pada 5346 jalur; bukan validasi indeks. |
| T9 | **Setuju dan diperbaiki di branch**: baseline 5/144 panel tersedia tidak sesuai label, salah satunya helm. A5 mencakup U3/draf, 144/144 tersedia sama, 6 FX bypass tanpa fabricated SHAP, 5/5 tes root. Recheck integrasi A4 sebelum final. |
| T10 | **Setuju**: enam kasus dong tertahan, foreign amount stale/ambiguous dapat menahan draf. A4 perbaikan narrow di branch; root rerun 162 dev exact JSON dan 8/8 targeted; tidak menebak FX/nominal. Combined verification pending. |
 
M0 provenance asli: A3 memeriksa 4089 fit (1378/1356/1355), dev 466 (156/155/155), 487/177 literal group dan normalized text overlap 0. Ini bukan jaminan keluarga semantik bebas kebocoran. 198 ID rows berbobot 3, total weight 4485. Grid 120 = 6 model fits (3 scale vectors × 2 C) × 20 threshold combinations; selected objective .953768, dev 428/466 F1 .919329 (tuning, bukan holdout). Alasan skala awal dan bobot 3, model LLM, prompt penuh dan pelabel manusia tidak diketahui; penulisan set 72 juga tidak diketahui. Lihat MODEL_CARD_V4, TRAINING_HISTORY dan recovery manifest yang sudah diintegrasikan.

Sumber angka: `CLAIMS.csv` status tiap angka. Tidak menyatakan data asli telah dipublikasikan sebelum lolos privacy review. Tidak ada locked dataset atau data pribadi dalam repo.
