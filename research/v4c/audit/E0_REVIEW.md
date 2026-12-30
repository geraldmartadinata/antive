# Audit independen E0 V4c (baseline)

**PASS 323/323** pemeriksaan aritmetika, identitas, receipt metadata dan struktur agregat. E0 adalah V4 asli dengan perbaikan aplikasi, bukan kandidat V4c; status gerbang baseline. Sumber agregat A5 `1a1fff46bdb9bae7b371588e0849cefc97774113` (41.303 B), SHA `0d7e1996464bb381780b522b5b956519ba0097d67e2fb6c50eae09de2b3429fd` persis receipt complete; evaluator commit `f40791d4fab3b001d9f87f3a74ba663b1b5562f9`. Hash kedua evaluator dan protokol final dihitung dari byte GitHub, 4/4 pin termasuk agregat cocok. V4fix exact PR head `c359c31559994da42b400b2b0e9afc6de024addc`. Tidak mengakses ulang human_val, melakukan inferensi ulang, menampilkan hasil per baris, membaca private E0 cache, atau membuat model.

| Set pengembangan | Benar/N | Macro-F1 | FE/non-expense | Recall expense | p95 predictor warm CPU lokal |
|---|---:|---:|---:|---:|---:|
| old150 | 132/150 | 0.880020 | 0/100 | 70.00% | 8.895 ms |
| recovered466 | 416/466 | 0.893865 | 0/311 | 83.23% | 13.342 ms |
| u3_120 | 118/120 | 0.983332 | 0/80 | 97.50% | 6.536 ms |
| new_dev150 | 111/150 | 0.746394 | 0/100 | 68.00% | 15.279 ms |
| human_val | 44/60 | 0.723563 | 2/42 | 50.00% | 56.117 ms |

4/4 matriks legacy beserta skor, recall, FE, denominator cocok persis dengan laporan PR aplikasi yang telah diulang independen. Total n=946, SHAP tersedia/aditif/label final cocok 946/946. Human_val: F1 CI95 [.602437,.828404] dilaporkan A5; FE 2/42 Wilson [.013158,.157899] dihitung ulang. Recall purchase 14/19=.736842, expense 9/18=.50, clarify 21/23=.913043. Pengembangan, **bukan** uji akhir independen. Jangan membandingkan set ini langsung dengan V5 locked120 yang telah terpakai/label berbeda. Pengujian dengan penulis di luar tim adalah langkah berikutnya.

### Slot beranotasi saja

| Slot human_val | Benar / beranotasi | Missing | Wrong-fill |
|---|---:|---:|---:|
| item | tidak ada anotasi (0), N/A | N/A | N/A |
| price | 31/36 | 5 | 0 |
| payment_method | 3/3 | 0 | 0 |
| months | 2/3 | 1 | 0 |

Semua slot legacy tidak beranotasi, seluruh correctness/accuracy interval null sebagaimana kontrak. Pemeriksaan denominator, partisi correct/missing/wrong-fill, Wilson CI proporsi, precision/recall/F1, coverage/selective risk, cost matrix tahap HTTP, n, FX pin/day, SHAP, identitas runtime, dan receipt metadata lulus. Bootstrap interval family/row dan paired interval kandidat memerlukan row/family allocations; tidak dihitung ulang di sini. Evaluator menggunakan 5.000 replikasi seed1216, family bootstrap legacy dan gold-stratified row human_val.

### Receipt satu-kali dan privasi
Started/complete metadata semua cocok dengan agregat, lengkap dengan hash exact; hash private cache `d8d65b5eb6fae97909ad276e95fd7b0ee029de92b8763a1671e695698c99a046` dilaporkan, tidak diperiksa langsung oleh A6. Source evaluator menolak receipt tersedia, menggunakan directory owner-only, exclusive O_CREAT|O_EXCL mode0600 sebelum membaca val, reuses cache E0 untuk pasangan kandidat, menolak output overwrite. Ini guard alur satu directory A5, bukan bukti distributed-lock atau audit penggunaan semua path lain. Agregat tidak mengandung key teks, row/prediksi/ID/family individu. No raw human_val or private cache accessed.

### Gerbang kandidat E1–E3
E0 p95 human_val 56.117465 ms (CPU lokal) **bukan gate kandidat**. E0 bukan kandidat, tidak dinyatakan lulus/gagal kandidat dan tidak menurunkan batas operasional. Setiap kandidat harus tetap p95 predictor warm <50 ms di setiap set, artefak <10MB dan SHAP aditif/label HTTP 100%.

- human_val: FE ≤2/42; expense recall minimal 11/18 (61.11%), purchase ≥14/19, clarify ≥20/23; F1 >.7235632183908046.
- Empat legacy: FE 0 di setiap set; Macro-F1 minimum old150 .860020, recovered466 .873865, U3 .963332, new_dev150 .726394 (pakai angka penuh, bukan pembulatan).
- Batas ini adalah hasil mekanis protocol E0, bukan tuning. Jangan memberi hasil val per baris pada pelatih, jangan menyesuaikan fitur/threshold dari val. A5 singkat sekali tiap eksperimen; A6 hanya audit agregat dan bukti terbuka.

Pemeriksaan clone dangkal detached: local HEAD=git ls-remote origin ml-v5 `ad5d1f5684912301b05ab46ff62273cc304cd831` pada saat verifikasi, main65cabdb, SHA protokol/agregat sesuai, raw CSV manusia count0, clean, exit0. Branch aktif sempat maju saat fetch pertama; verifikasi ulang exact SHA berhasil. Audit ini memakai base tree branch A6 yang tidak membawa CSV manusia.
