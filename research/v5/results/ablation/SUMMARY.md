# M2.2 hasil ablation dan learning curve (raw OOF)

**Scope**: Set `v5_train_grouped_oof`, N=1.500 teks, 300 keluarga sintetis, 500 label per kelas; 1.000 nonexpense. Lima outer folds masing-masing 300 baris. Semua 15 kandidat A2/A1/A4 (L2/L3, 10 ablation, 3 reduced curves) 5/5 fold lengkap, plus 5 fold L1 reference. Seluruh 80 checkpoint mentah:
- terpenuhi ukuran data/corpus SHA `dd23e638b6809d978b5cfb85a00129f8fd1bc29ce54024a8da05f806c894e878`, G1 `710dc60a674f278e93ad538f01f9c7760bdea774`, protocol SHA `49bc19df663d31f14738c924ff1f8a68e33d4f8742e1a3c245e8d828409c9aa5`;
- hasil, marker, exact raw members dari seluruh ZIP A2/A1/A4 diverifikasi kemudian direstore ke worktree A2; L1 baseline folder raw telah ada pada A1. SHA pemodelan dan fitur identik untuk 80 checkpoint (train.py `4160264041966ffb9c74c007a6a867c27ea915dc4787a44ed07ae39efa46275b`, signals.py `e4e9d204b9cf0637989207d18c4f9f3d80a8aaf56a5718e4bfbd4a0f455e6605`, V3 intent `e4f2975741e14c0b119a31b3ea13fea262069f5e8babee71d191c57620e55a74`, training config `2e2a839d10566eb2cb5f84b60882471320a9568bc22980530d92e722e3ce5683`);
- raw label, gold, held-out family hash, plan SHA, IDs, selected configuration and candidate C-grid diperiksa ulang. Plan outer/inner yang sama untuk L1/L2/L3 dan 10 ablation; LC hanya memperkecil outer train, membangun ulang inner pada subset family, holdout tetap identik.
- Method CI: **paired percentile cluster bootstrap stratified by gold label** (5000 draws, seed 20261230). Per replicate resample keluarga homogen label dengan replacement dalam strata kelas dan pakai multiplicity yang sama antar sistem. Angka berbeda jika memakai A3 unstratified family bootstrap; tandai metode masing-masing, jangan dipertukarkan. CI kondisional pada korpus sintetis ini, bukan estimasi populasi atau klaim kausal. Semua metrik **raw argmax** kecuali B0 rules dan B1 historic guard di tabel terpisah. Belum kalibrasi, U3, draf, atau HTTP.

## Raw ablation paired vs L1

| Sistem | Macro-F1 | CI95 F1 | Δ vs L1 | CI95 Δ | False expense | CI95 proporsi false expense |
|---|---:|---|---:|---|---:|---|
| L1 | 0.908911 | [0.890203, 0.926860] | 0.000000 | [0.000000, 0.000000] | 27/1000 | [0.015000, 0.040000] |
| L2 | 0.887179 | [0.867186, 0.906297] | -0.021732 | [-0.033929, -0.009894] | 29/1000 | [0.017000, 0.043000] |
| L3 | 0.909466 | [0.890135, 0.927602] | 0.000555 | [-0.008829, 0.009818] | 26/1000 | [0.015000, 0.038000] |
| drop_character | 0.905654 | [0.886927, 0.923055] | -0.003257 | [-0.008533, 0.001411] | 29/1000 | [0.017000, 0.043000] |
| drop_word | 0.900408 | [0.880899, 0.918693] | -0.008504 | [-0.016357, -0.000933] | 27/1000 | [0.015000, 0.041000] |
| drop_sequence | 0.878817 | [0.856940, 0.899169] | -0.030095 | [-0.045071, -0.015947] | 41/1000 | [0.026000, 0.058000] |
| drop_context | 0.895603 | [0.875012, 0.914422] | -0.013308 | [-0.026137, -0.000326] | 31/1000 | [0.018000, 0.046000] |
| drop_event | 0.918794 | [0.901055, 0.935506] | 0.009883 | [-0.000900, 0.021297] | 21/1000 | [0.011000, 0.032000] |
| only_character | 0.853647 | [0.826443, 0.880053] | -0.055264 | [-0.080819, -0.029101] | 60/1000 | [0.041000, 0.082000] |
| only_word | 0.867677 | [0.841642, 0.890989] | -0.041234 | [-0.065230, -0.018285] | 66/1000 | [0.044000, 0.089000] |
| only_sequence | 0.892999 | [0.873379, 0.911718] | -0.015912 | [-0.032577, 0.000619] | 28/1000 | [0.016000, 0.041000] |
| only_context | 0.820670 | [0.796374, 0.844065] | -0.088241 | [-0.109770, -0.067889] | 52/1000 | [0.034000, 0.072000] |
| only_event | 0.815429 | [0.786296, 0.841758] | -0.093482 | [-0.118625, -0.070720] | 60/1000 | [0.040000, 0.082000] |
| LC10 | 0.861853 | [0.837840, 0.884277] | -0.047058 | [-0.066318, -0.028432] | 43/1000 | [0.029000, 0.059000] |
| LC25 | 0.859064 | [0.834730, 0.882299] | -0.049847 | [-0.066877, -0.033978] | 51/1000 | [0.032000, 0.072000] |
| LC50 | 0.885474 | [0.864061, 0.905579] | -0.023437 | [-0.035757, -0.011872] | 33/1000 | [0.019000, 0.049000] |
| LC100 | 0.908911 | [0.890203, 0.926860] | 0.000000 | [0.000000, 0.000000] | 27/1000 | [0.015000, 0.040000] |

Semua interval dalam proporsi, bukan persentase. Metrik tambahan (accuracy, recall kelas, cakupan, confidence interval false count) serta detail C terpilih/fold hash ada di [raw_ablation_results.json](raw_ablation_results.json).

### Interpretasi (bukti bersyarat)

- T3: L2 tiga blok handcrafted lebih rendah dari L1 lengkap sebesar 0,021732 (CI delta −0,033929 s.d. −0,009894). Karakter/kata membantu pada korpus baru secara gabungan; ini **tidak** menyangkal hasil T3 lama pada korpus berbeda. L3 SVM +0,000555, paired CI melintasi nol, jadi tidak terbukti lebih baik. Model kandidat tetap mengikuti aturan M5 yang sudah ditentukan, tidak memilih drop-event karena hasil post-hoc ablation.
- Drop sequence memiliki penurunan terbesar pada leave-one-out (−0,030095, interval seluruhnya negatif), dan hanya sequence merupakan one-block terbaik (0,892999, ΔCI melintasi nol). Drop context dan word menurunkan F1 dengan interval negatif. Drop character delta kecil dengan interval melintasi nol. Drop event point estimate +0,009883 tapi interval melintasi nol: jangan menyebut lebih baik; fitur korelatif/redundan atau variasi sampling adalah hipotesis, bukan bukti kausal.
- 10/25/50/100% outer **fit family count** per fold =24/60/120/240 (120/300/600/1200 baris). Semua 300 outer held-out per fold. F1 0,861853 → 0,859064 → 0,885474 → 0,908911. Efek tidak monoton; 25% point turun dari 10%, tidak ada uji beda berpasangan khusus adjacent, jangan klaim penurunan signifikan. LC100 adalah reuse L1 exact, bukan fit independen. Dibanding L1, tiga ukuran lebih kecil memiliki paired CI delta negatif. Ini bukti pada kumpulan keluarga sintetis, bukan bahwa jumlah data saja menyebabkan performa di dunia nyata.
- Semua sistem raw masih memiliki false expense >0; pemilihan threshold, kalibrasi, guard dan pengujian HTTP diperlukan. **Tidak ada klaim siap deploy**.

## Kontribusi ML di atas aturan (paired B0 reference)

| Sistem/layer | Macro-F1 | CI95 F1 | Δ vs B0 | CI95 Δ | False expense |
|---|---:|---|---:|---|---:|
| B0_rules | 0.365705 | [0.344444, 0.386778] | 0.000000 | [0.000000, 0.000000] | 722/1000 |
| B1_V4_raw | 0.826789 | [0.801500, 0.850686] | 0.461084 | [0.433802, 0.487820] | 9/1000 |
| B1_V4_guard | 0.780943 | [0.753900, 0.806552] | 0.415238 | [0.387188, 0.442235] | 4/1000 |
| B2_raw | 0.873833 | [0.849644, 0.896702] | 0.508128 | [0.477585, 0.537022] | 58/1000 |
| L1_raw | 0.908911 | [0.890203, 0.926860] | 0.543206 | [0.518298, 0.567326] | 27/1000 |
| L2_raw | 0.887179 | [0.867186, 0.906297] | 0.521474 | [0.496276, 0.547095] | 29/1000 |
| L3_raw | 0.909466 | [0.890135, 0.927602] | 0.543762 | [0.517925, 0.568450] | 26/1000 |

B0 aturan menghasilkan 722/1000 false-expense, B2 dua blok tekstual 58/1000, L1 raw 27/1000. Pada set baru, raw L1 menambah F1 0,543206 terhadap aturan saja (paired CI [+0,518298,+0,567326]) dan mengurangi false-expense observed. V4 beku raw .826789 dan historic threshold+gate .780943; bukan hasil full HTTP V4. L1 raw masih lebih banyak false expense daripada V4 guard (4/1000), jadi **tidak** dapat langsung diklaim lebih aman. Gunakan laporan A3 yang membedakan calibrated/guarded dan HTTP untuk rilis. Ini menjawab manfaat model pada benchmark pembacaan niat, bukan impulsivitas atau perilaku belanja.

## Reproduksi dari repo setelah branch semua pemilik digabung

Tidak perlu mengulang fit untuk angka di atas. Restore arsip raw immutable dan plan dengan helper hash-checked:
```sh
python -m research.v5.src.ablation_checkpoint --root research/v5/results/oof restore-all
python -m research.v5.src.ablation_checkpoint restore-all
python -m research.v5.src.ablation --summarize --reference-output research/v5/results/oof \
  --gate1-commit 710dc60a674f278e93ad538f01f9c7760bdea774 \
  --corpus-sha256 dd23e638b6809d978b5cfb85a00129f8fd1bc29ce54024a8da05f806c894e878 \
  --protocol-sha256 49bc19df663d31f14738c924ff1f8a68e33d4f8742e1a3c245e8d828409c9aa5
python -m research.v5.src.ablation_baseline_comparison \
  --gate1-commit 710dc60a674f278e93ad538f01f9c7760bdea774 \
  --corpus-sha256 dd23e638b6809d978b5cfb85a00129f8fd1bc29ce54024a8da05f806c894e878 \
  --protocol-sha256 49bc19df663d31f14738c924ff1f8a68e33d4f8742e1a3c245e8d828409c9aa5
```

Data grafik: `research/v5/figures/ablation_summary.csv`, `learning_curve.csv`, `baseline_layers.csv`. Metode dan hipotesis sebelum fit di [PREFIT.md](PREFIT.md); semua checkpoint berpemilik disimpan di branch sendiri lalu koordinator merge. Set terkunci tidak pernah dilihat. A1 independent PASS: 95 ZIPs (75 ablations+20 primary), 17 sistem 816 scalar cells plus 7 layer 336 cells, zero discrepancies pada pooled confusion, estimate, paired interval/delta dan ID/family/gold. A6 strict clean replay masih dibutuhkan sebelum Gerbang 2.

## Durabilitas remote dan verifikasi independen

Verifikasi Git blob exact 150/150 (75 ZIP dan 75 manifest), berdasarkan tiga head sebelum agregasi: A1 only_* `dcedc1de8a979df8656a8347243201f9c5903306` (50/50), A2 L2/L3/LC `1095848d22088ade1b5d977fa96b81294a219e0c` (50/50), A4 drop_* `9c0aa1da93a1682d58936eec14e12851492dbed3` (50/50). [remote_archive_audit.json](remote_archive_audit.json) memuat SHA-1 Git blob exact semua berkas; pemulihan arsip juga memverifikasi SHA-256 original dan complete marker. Tidak ada raw checkpoint yang hanya tersimpan lokal. A1 melaporkan PASS independent numerical aggregate (17 systems ×48 scalar cells =816, 7 layer ×48=336) tanpa perbedaan. A6 memeriksa clean replay secara terpisah sebelum Gate2.

Independent evidence pinned: [A1 audit, commit 4b50ffc](https://github.com/geraldmartadinata/antive/blob/4b50ffc063c89f76e2773e50d137e22f5e7022a2/research/v5/wip/ABLATION_AUDIT_A1.md), 1152 scalar values exact.
