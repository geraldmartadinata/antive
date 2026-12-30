# Usulan A3 untuk file milik koordinator (M5.2)

Jangan merge file ini ke branch integrasi sebagai dokumen permanen jika proposal telah diterapkan. A3 tidak mengubah QUEUE/DECISIONS/CLAIMS langsung sesuai aturan pemilik. Agregat JSON diperiksa: 16 matriks kebingungan masing-masing 4 check (n, diagonal, macro-F1 dan false-expense), ditambah Δ berpasangan: 65/65, delta -0.05629137104546933; 64/64 hash per path manifest yang tercatat dalam agregat cocok dengan manifest repo frozen. Input privat, bootstrap dan metadata pra-register tidak direkonstruksi.

## QUEUE.md
Ganti satu baris:
```
| M5.2 | Claude locked evaluation, keputusan rilis | M5.1 | BLOCKED | Claude/pemilik | - | 1 | docs/ai/RESULTS.md, CLAIMS.csv | Research-only 120 locked evaluation by Claude, aggregate + SHA; release already false from open regression | owner test pending |
```
Dengan:
```
| M5.2 | Claude locked evaluation, keputusan rilis | M5.1 | DONE | Claude/pemilik + koordinator | 20.20 | 1 | docs/ai/RESULTS.md, CLAIMS.csv; research/v5/results/locked/hasil-uji-terkunci-agregat.json | Agregat owner_locked 120 diterima; 4 syarat mutu FAIL; holdout terpakai; keep V4 | freeze a8e31058; SHA input e98de262…; aggregate archived |
```

## DECISIONS.md
Tambahkan:

### D07 — M5.2: hasil terkunci dan keputusan final (30 Desember 2026)

Claude/pemilik menyerahkan agregat 120 (40 per kelas), frozen research-only L2 commit a8e31058d46e6037a48500130e80051fa8a37393, V4 65cabdb553c9c162741453dcf3ae2f29c1e6fa25. Input SHA256 e98de26214a1817079e6f065422c08365cf5f0fd8843505600493b136381e461, manifest 3a6e79dc509e69aa064e80521e93a944cc32b80d1e63fba0745c4f0e810360e7, evaluator 94ac43b12a8633cfa3ed0bbda52cff6a7b480c0d0cf37ddcbdfc2ce4480b36e5. L2 macro-F1 .625542 vs V4 .681833 (delta −.056291 CI95 [−.123667,+.007103]), expense recall .30 vs .45 (delta −.15 CI [−.275625,−.025]), FE2/80 vs3/80. Keempat syarat mutu locked gagal; size/latency/SHAP L2 lulus, open regression sudah gagal. Keputusan final: V5 tidak memenuhi rilis; V4 tetap production. Tidak ada fitting, perubahan threshold/guard/model atau evaluasi ulang locked. L1/L3 tidak diuji. Set owner_locked consumed; tidak boleh menjadi holdout, tuning, pemilihan kandidat, atau acceptance. Analisis V4+parser setelah uji hanya eksplorasi. Bukti agregat dalam `research/v5/results/locked/hasil-uji-terkunci-agregat.json`; proses penulisan, input privat, SHA pra-register dan bootstrap dilaporkan pihak evaluator, tidak direkonstruksi tim. Laporan tidak menggeneralisasi ke semua pengguna. Perbaikan V4 terpisah hanya bila disetujui pemilik, validasi pada regresi terbuka dan set baru, tidak menyentuh freeze atau main (PR tanpa merge). Tidak ada training V6 tanpa keputusan pemilik.

## CLAIMS.csv
Tambahkan 12 baris berikut (header lama dipertahankan, tidak ada penggantian klaim G2 lama):

```csv
"LOCKED-IDENTITY","Identitas evaluasi terkunci, 120 kalimat pemilik dari skenario Claude","SHA256 input e98de26214a1817079e6f065422c08365cf5f0fd8843505600493b136381e461; 40/40/40","120","","owner_locked","HTTP","research/v5/results/locked/hasil-uji-terkunci-agregat.json","No locked rerun","a8e31058","DARI LAPORAN Claude/pemilik; bahan privat tidak tersedia untuk verifikasi independen"
"LOCKED-V4-F1","Macro-F1 V4 HTTP locked","0.6818333009352253","120","[0.5958580814220626,0.7582473386098899]","owner_locked","HTTP","research/v5/results/locked/hasil-uji-terkunci-agregat.json","aggregate confusion matrix check","65cabdb","TERVERIFIKASI konsistensi agregat A3; hasil eksternal Claude/pemilik; input privat tidak diverifikasi ulang"
"LOCKED-L2-F1","Macro-F1 L2 HTTP locked","0.625541929889756","120","[0.5403137087245635,0.7046897169103589]","owner_locked","HTTP","research/v5/results/locked/hasil-uji-terkunci-agregat.json","aggregate confusion matrix check","a8e31058","TERVERIFIKASI konsistensi agregat A3; hasil eksternal Claude/pemilik; input privat tidak diverifikasi ulang"
"LOCKED-DELTA-F1","Selisih L2-V4 macro-F1; gate non-inferiority gagal","-0.05629137104546933","120","[-0.12366722845140557,0.007103097575172642]","owner_locked","HTTP","research/v5/results/locked/hasil-uji-terkunci-agregat.json","aggregate paired difference check; CI external","a8e31058","TERVERIFIKASI konsistensi agregat A3; hasil eksternal Claude/pemilik; input privat tidak diverifikasi ulang"
"LOCKED-ACC","V4/L2 accuracy and difference","82/120;77/120;delta -0.04166666666666663","120","paired [-0.10,0.016666666666666607]","owner_locked","HTTP","research/v5/results/locked/hasil-uji-terkunci-agregat.json","aggregate confusion matrix check","a8e31058","TERVERIFIKASI konsistensi agregat A3; hasil eksternal Claude/pemilik; input privat tidak diverifikasi ulang"
"LOCKED-RECALL","V4/L2 recall purchase expense clarify","0.675/0.45/0.925;0.675/0.30/0.95","40 per class","paired purchase [-0.10,0.10]; expense [-0.275625,-0.025]; clarify [0,0.075]","owner_locked","HTTP","research/v5/results/locked/hasil-uji-terkunci-agregat.json","aggregate confusion matrix check","a8e31058","TERVERIFIKASI konsistensi agregat A3; hasil eksternal Claude/pemilik; input privat tidak diverifikasi ulang"
"LOCKED-FE","V4/L2 false-expense","3/80;2/80","80 non-expense","Wilson V4 [0.012834568919911402,0.10454720090045115]; L2 [0.006882893202970648,0.0866443298557801]","owner_locked","HTTP","research/v5/results/locked/hasil-uji-terkunci-agregat.json","aggregate confusion matrix check","a8e31058","TERVERIFIKASI konsistensi agregat A3; hasil eksternal Claude/pemilik; input privat tidak diverifikasi ulang"
"LOCKED-STAGES","L2 raw to threshold to HTTP expense recall; FE","0.75/0.375/0.30;14/80;5/80;2/80; threshold transitions 18 correct→wrong,9 wrong→correct","120","","owner_locked","raw; threshold; HTTP","research/v5/results/locked/hasil-uji-terkunci-agregat.json","aggregate confusion matrix check","a8e31058","TERVERIFIKASI konsistensi agregat A3; hasil eksternal Claude/pemilik; input privat tidak diverifikasi ulang"
"LOCKED-L2-OPS","L2 artifact size, local predictor/HTTP p95, SHAP additivity and final label parity","252555B;4.303688ms;11.602008ms;120/120;120/120","120","","owner_locked","operational","research/v5/results/locked/hasil-uji-terkunci-agregat.json","external report; compare 64 manifest artifacts","a8e31058","TERVERIFIKASI konsistensi agregat A3; hasil eksternal Claude/pemilik; input privat tidak diverifikasi ulang"
"LOCKED-SENSITIVITY","F1 V4/L2; original owner labels and ambiguous excluded","n120 .675/.619; n113 .715/.647","120/113","delta [-.124,.006]; [-.137,-.003]","owner_locked","HTTP","docs/ai/RESULTS.md","Claude companion summary; no locked rerun","a8e31058","DARI LAPORAN Claude/pemilik; bahan privat tidak tersedia untuk verifikasi independen"
"LOCKED-POSTHOC-V4","Exploratory V4 with corrected parser, same already used test set","85/120; F1 .707; 3 improved,0 worse; FE 3/80","120","paired delta vs V4 +.025 [0,+.058]","owner_locked (consumed)","HTTP post hoc","docs/ai/RESULTS.md","Claude companion summary; not acceptance","a8e31058","DARI LAPORAN Claude/pemilik; bahan privat tidak tersedia untuk verifikasi independen"
"LOCKED-GATES","M5.2: reject L2 release, keep V4; holdout consumed","4 quality gates FAIL; operational gates PASS; open regression earlier FAIL","120","","owner_locked + open regression","HTTP; operational","research/v5/results/locked/hasil-uji-terkunci-agregat.json","aggregate gate status; no refit or rerun","a8e31058","TERVERIFIKASI disposition from prior open regression and submitted aggregates; V5 not deployed"
```
