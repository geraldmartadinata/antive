# Model card V4c — riset selesai, semua kandidat ditolak

**Status:** tidak ada kandidat rilis. V4 tetap model produksi. PR V4-fixes #8 terpisah, owner merge only. E1/E2/E3 semua gagal gerbang FE dan expense recall; tidak ada percobaan kelima maupun evaluasi baru Claude. 

## Metode
120 kalimat uji yang ditulis manusia telah terpakai untuk V5; sekarang human_dev60 dan human_val60 (masing-masing 19 purchase,18 expense,23 clarify). Kalimat ditulis manual oleh anggota tim berdasarkan skenario yang disusun dengan bantuan AI. Fit E1/E2 4.796 baris: 4.089 legacy, 60 manusia pengembangan, 647 AI. Fixed V4 recipe lima blok TF-IDF, logistic regression C2, seed1216, ambang .55 expense/.70 purchase, T1; E2 tambahan 14 cue pada blok kelima, tidak mengubah gate/event. E3 E1 parent dari grouped OOF, hanya ambang expense .60/purchase .50; bg hash relink, bobot/mean identik, tanpa fit. [Protokol](V4C_PROTOCOL.md), [DATA_CARD](DATA_CARD.md), [audit plan](../../research/v4c/audit/OOF_PLAN_REVIEW.md).

## Hasil
| Eksperimen | Macro-F1 [CI95] | Δ vs E0 [CI95] | Recall purchase/expense/clarify | FE | p95 maks lima set | Putusan |
|---|---|---|---|---|---|---|
| E0 | 0.723563 [0.602437, 0.828404] | — | 73.68% / 50.00% / 91.30% | 2/42 | 56.12 ms | Patokan |
| E1 | 0.724691 [0.606042, 0.834046] | 0.001128 [-0.042151, 0.047516] | 78.95% / 50.00% / 86.96% | 3/42 | 14.64 ms | Gagal |
| E2 | 0.724691 [0.606042, 0.834046] | 0.001128 [-0.042151, 0.047516] | 78.95% / 50.00% / 86.96% | 3/42 | 10.04 ms | Gagal |
| E3 | 0.754656 [0.640403, 0.861156] | 0.031093 [-0.016686, 0.093978] | 89.47% / 50.00% / 86.96% | 3/42 | 16.90 ms | Gagal |

| Set (n) | E0 benar/F1/FE | E1 | E2 | E3 |
|---|---|---|---|---|
| old150 (150) | 132/150 · 0.880020 · 0/100 | 132/150 · 0.880020 · 0/100 | 131/150 · 0.873440 · 0/100 | 131/150 · 0.872977 · 0/100 |
| recovered466 (466) | 416/466 · 0.893865 · 0/311 | 416/466 · 0.893955 · 0/311 | 415/466 · 0.891841 · 0/311 | 412/466 · 0.885358 · 0/311 |
| u3_120 (120) | 118/120 · 0.983332 · 0/80 | 118/120 · 0.983332 · 0/80 | 118/120 · 0.983332 · 0/80 | 117/120 · 0.974992 · 0/80 |
| new_dev150 (150) | 111/150 · 0.746394 · 0/100 | 113/150 · 0.758833 · 1/100 | 117/150 · 0.786138 · 0/100 | 116/150 · 0.779716 · 1/100 |
| human_val (60) | 44/60 · 0.723563 · 2/42 | 44/60 · 0.724691 · 3/42 | 44/60 · 0.724691 · 3/42 | 46/60 · 0.754656 · 3/42 |

E3 delta F1 +.031093 CI95 [-.016686,.093978]: hasil lebih tinggi, tetapi belum pasti. Semua expense recall9/18 (target11/18). FE3/42 vs E0 2/42; E1/E3 new_dev150 FE1/100 vs0. E1/E2/E3 ukuran <10 MB, p95 semua set <50 ms, SHAP 946/946 aditif dan label akhir cocok. Baseline p95 56.12 ms host bersama; bukan syarat kandidat. E2 timing caveat overlap ~3s. Tidak ada eval ulang human_val; CI paired dilaporkan A5, audit agregat A6. [Agregat lengkap](../../research/v4c/results/evaluation_summary.json).

## Identitas arsip, bukan kandidat produksi
| Eksperimen | Runtime exact (direkonstruksi) | Model+bg byte | Model SHA256 |
|---|---|---:|---|
| E0 | c359c31559994da42b400b2b0e9afc6de024addc | 3493065 | e8271d20c0f372944a4e50b33a3eea2444093e221257714a356b322007858032 |
| E1 | cfb637c17415a7bcf24ca70e8eed2cb49ffb3a61 | 4597197 | 330ec584ebdd6b5e6844c0be2e3f94cf0527424c9d7c483df609f966e4dba349 |
| E2 | 2d9e8dc9e19cfb2a79b30021f99e29d086fbeacc | 4644412 | d4dd2c283990d0c1565dbf6c10e52401287b18b497bc358e5819bc02ef217a59 |
| E3 | 5b1a848cae23a3a848c3a1496ab486c8d4a91e2c | 4597196 | b3e330a76f92680829e4d4a6c521317eda5285f1cc848bbdca843cf87bf9ef69 |

Restore/model archive: [E1](../../research/v4c/results/E1/safe_artifacts/README.md), [E2](../../research/v4c/results/E2/safe_artifacts/README.md), [E3](../../research/v4c/results/E3/README.md), [EVALUATION](../../research/v4c/EVALUATION.md), [Audit E3](../../research/v4c/audit/E3_FINAL_REVIEW.md). Model SHA dan runtime SHA adalah identitas berbeda; exact runtime reconstruction script dan receipt tersedia. Semua 13 model checkpoint (12 fitted E1/E2, satu no-fit E3) disimpan dengan hash dan scan. Tidak ada raw human_val predictions.

## Batas
Model klasifikasi status kalimat, bukan pengukur risiko impulsivitas. Human_val adalah development, bukan holdout baru. Hasil V5 n120 dan V4c n60 tidak dibandingkan sebagai satu set. Pengujian dengan penulis di luar tim adalah langkah berikutnya. Tidak ada klaim banyak pengguna atau kelompok usia tertentu. 
