# Audit E2 artifact privacy dan provenance (A6)

**PASS:** 126/126 pemeriksaan pada lima fold + final, 6/6 rekonstruksi fit subset SHA/label/n cocok. No raw human_val, no predictions.csv, no fit or repeated validation.

| Artefak | Train / held | Vocab keys | Model + BG B | Parity n (dilaporkan) |
|---|---:|---:|---:|---:|
| final | 4796/0 | 37174 | 4644412 | 4796 |
| fold-1 | 4656/140 | 35788 | 4474170 | 140 |
| fold-2 | 4655/141 | 35791 | 4471156 | 141 |
| fold-3 | 4653/143 | 35648 | 4458696 | 143 |
| fold-4 | 4656/140 | 35759 | 4469162 | 140 |
| fold-5 | 4653/143 | 35811 | 4477258 | 143 |

**215.971 key vocabulary** (max61 karakter) dan manifest metadata: tidak ditemukan pola email/nomor telepon/NIM/identifier berlabel/kredensial/alamat/kartu/auth URL. Model hanya schema/intercept/lima vocab blocks/labels/thresholds; background hanya hash fit/model, n, means. Angka finite, IDF positif, alignment shape dan SHA sesuai. Seluruh model+background <10 MB; threshold expense .55/purchase .70 tetap. Model final `d4dd2c283990d0c1565dbf6c10e52401287b18b497bc358e5819bc02ef217a59`, bg `79c39daed03e8db41c8182c835f1b7f32db4ed33506b5eab8c03d01ac9ca2372`, manifest `e22df9feb2e2e633f75b15df20a040cb4c273dd2e4039e7fb00ec9d9f309c9cc` 4.644.412 B. Lima blok final: 24.823/9.445/1.875/182/849 feature; 4 blok pertama sama vocabulary count dengan E1 dan blok event bertambah. A1 parity final4796/4796 max9.99e-16 dilaporkan. A6 membuktikan source/fit lineage, bukan mengulang sklearn fit.

Hanya trainer input allowlist legacy fit + human_dev + colloquial yang dipakai untuk rekonstruksi hash. Exact held-group train sizes 4656/4655/4653/4656/4653, full4796; semua fit SHA sama E1 dan E2. Feature source pin exact54e859d, plan unchanged. Pattern scan bukan jaminan universal privasi.

Model/background/manifest per fold/final saja di batch yang disetujui pemilik. Original fold manifest berisi SHA/size private predictions untuk provenance namun file tersebut *tidak* disertakan atau dibaca; jangan mengklaim restore semua member. `audit_portable.py --experiment-dir research/v4c/results/E2` untuk replay aggregate-only. Terpisah dari hasil human_val A5.
Independent formula smoke after A5 timed run: 6 artifacts ×3 fictional inputs,18/18 finite normalized scores, manual NumPy TF-IDF/L2/linear/softmax vs exact runtime max probability delta 2.220446049250313e-16, exit0. Not evaluation accuracy or re-fit. See E2_PORTABLE_REVIEW.json.
