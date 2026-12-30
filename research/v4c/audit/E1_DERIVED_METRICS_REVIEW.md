# Audit E1 pengembangan / OOF dan runtime bundle

**Audit angka PASS:** 604/604 pengembangan, 223/223 grouped OOF. **Kandidat E1 gagal acceptance.** Tidak menilai ulang human_val atau membaca per-row cache. Exact model/shape/hash/privacy bukti terpisah di E1_PORTABLE_REVIEW.

## Pengembangan HTTP (A5 satu kali)
Agregat E1 SHA `1766b11efa416dc9a0ba3a427062c5d0e74fcd33c7c6434c02c443226c8eb0a2`, exact E0 cached aggregates identik semua 5 set, receipt START/COMPLETE metadata dan hash exact. Model eval adapter manifest `7329d575917a509e058fae254823bf75475b0b9d69fb94fd99752b200a892223`, exact runtime `cfb637c17415a7bcf24ca70e8eed2cb49ffb3a61`. Seluruh model/background/training manifest di bundle sama dengan A1 fit artifact, bukan model lain.

| Set | Benar E0→E1 | F1 E0→E1 | FE E0→E1 | Recall expense E0→E1 | E1 p95 CPU warm |
|---|---:|---:|---:|---:|---:|
| human_val | 44→44/60 | 0.723563→0.724691 | 2→3/42 | 50.00→50.00% | 5.464ms |
| new_dev150 | 111→113/150 | 0.746394→0.758833 | 0→1/100 | 68.00→70.00% | 7.551ms |
| old150 | 132→132/150 | 0.880020→0.880020 | 0→0/100 | 70.00→70.00% | 4.794ms |
| recovered466 | 416→416/466 | 0.893865→0.893955 | 0→0/311 | 83.23→82.58% | 14.642ms |
| u3_120 | 118→118/120 | 0.983332→0.983332 | 0→0/80 | 97.50→97.50% | 7.244ms |

E1 gagal 3 ketentuan: FE new_dev150 1/100 >0, FE human_val3/42 >2, expense recall human_val tetap 9/18 (target ≥11/18). F1 human_val .724691 vs .723563, delta +.001128 CI95 [-.042151,.047516] dilaporkan A5; tidak dapat menyimpulkan lebih baik. 44/60 benar keduanya; satu membaik/satu memburuk. Operasional seluruh set lulus (4.597.197 B, p95 <50ms, SHAP penuh), bukan alasan melonggarkan FE/recall. Nilai slot hanya beranotasi, periksa partisi dan Wilson dari angka agregat. Bootstrap paired CI tidak dihitung ulang tanpa row/family; delta titik dan count arithmetic cocok.

## OOF grouped held-new (707/240 family)
5 fold, held 140/141/143/140/143; 223 cek: matriks, jumlah/paired fold→pooled dan baseline selection E0 persis. E0 574/707, F1 .817259; E1 591/707, F1 .840215; FE sama 6/473. Delta F1 +.022955 CI95 [.013127,.034125] dilaporkan A5, purchase recall +6.809pp, expense recall hanya +.427pp, clarify tetap; 17 membaik/0 memburuk. SHAP 696/696 model-scored, 11 bypass (tidak mengarang panel). E1 memenuhi kendala E0 FE OOF, tetapi **gagal** gate pengembangan. Jangan gunakan angka human_val untuk threshold/fit E2/E3. OOF held-new tidak mencakup 4.089 legacy in-sample. Tidak mengakses OOF predictions privat.

## Bundle identitas evaluasi
`E1-exact-runtime.bundle` SHA `dd5ff5a57d5a9a8823b9875f7acb1a492c043323d3edf326ef08f7300a9cc560` (8.255.662 B), git bundle verify exit0 dengan prereq exact c359c315, 6 ref cocok. A6 read-only git object audit: 78/78 changed path hashes/bytes cocok A5 manifest (13 per ref), 6 parent/tree dan model/background/training manifest cocok A1. Changed-path allowlist hanya evaluator/code/protocol/artifact, tidak ada raw manusia atau cache/prediksi. Tidak mengklaim open-regression replay terpisah di audit ini; PR E0 open replay sudah diverifikasi. Pengujian dengan penulis di luar tim adalah langkah berikutnya. E1_DERIVED_METRICS_REVIEW.json memuat hasil gabungan aggregate check.
