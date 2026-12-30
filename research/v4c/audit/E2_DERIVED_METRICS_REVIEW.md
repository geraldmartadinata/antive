# Audit E2 hasil pengembangan / OOF

**Audit hitung PASS** 604/604 pengembangan, 218/218 grouped OOF. **E2 gagal gerbang rilis.** A5 sekali human_val; tidak mengakses raw val/cache atau mengulang hasil. Model/background identity exact pada semua lima set. Agregat SHA `440d24307174f1ca6d2ea509a4cf02a80d7d47dfb9ddb7ff5fdb7dfb418a2c6d`, eval commit `2d9e8dc9e19cfb2a79b30021f99e29d086fbeacc`, adapter manifest SHA `e561e587a442b2a742c087b85fb7d82de4e3d74511ba5cf1dc0bc9741c5ac202`, receipt started/complete dan E0 cache aggregate persis.

| Set | Benar E0→E2 | F1 E0→E2 | FE/nonexpense E0→E2 | Recall expense E0→E2 | E2 p95 CPU warm |
|---|---:|---:|---:|---:|---:|
| human_val | 44→44/60 | 0.723563→0.724691 | 2→3/42 | 50.00→50.00% | 8.680 ms |
| new_dev150 | 111→117/150 | 0.746394→0.786138 | 0→0/100 | 68.00→70.00% | 10.044 ms |
| old150 | 132→131/150 | 0.880020→0.873440 | 0→0/100 | 70.00→70.00% | 7.706 ms |
| recovered466 | 416→415/466 | 0.893865→0.891841 | 0→0/311 | 83.23→82.58% | 7.881 ms |
| u3_120 | 118→118/120 | 0.983332→0.983332 | 0→0/80 | 97.50→97.50% | 9.376 ms |

E2 human_val tetap44/60 dan F1 .724691 (sama E1); delta +.001128 CI95 [-.042151,.047516] dilaporkan A5. FE3/42 melebihi E0 2/42, expense recall9/18 di bawah target11/18. Semua empat legacy FE nol, F1 floors pass; new_dev150 E2 F1 .786138 vs .746394 E0 (delta+.039744 CI95[-.005232,.100075]), tidak menyimpulkan superioritas. Semua batas operasional/model/SHAP <50ms/<10MB/100% per skor lulus. Tidak melonggarkan syarat kandidat. Audit Wilson, point metrics, recall, confusion, slot beranotasi dan paired delta/count cocok; paired CI dilaporkan, bukan reproduksi independen tanpa akses raw.

OOF held-new 707/240 family (bukan human_val): E0 574/707 F1 .817259 FE6/473; E2 591/707 F1 .840006 FE6/473; delta F1+.022747 CI95 [.011142,.035225], expense174/234 tetap, clarify −.8403pp, purchase +8.085pp, 19 membaik dan 2 memburuk. Five folds sum persis pooled, SHAP696/696 model-scored,11 bypass. E1 OOF expense175/234 di atas E2 174 dengan FE sama; predeclared E3 parent ranking memilih E1. Tidak menggunakan human_val untuk pemilihan. E3 eksperimen terakhir.

E2 bundle exact archive audit akan menyusul bila A5 report tersedia; A6 belum mengulang open HTTP regression E2 dari clone, tidak perlu mengulang val. Lihat `E2_DERIVED_METRICS_REVIEW.json`.
