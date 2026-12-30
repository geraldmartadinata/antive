# M2.1 raw development fold checkpoints (A1)
G1 gate 710dc60a. Dataset 1500 train, 5 grouped outer folds. Corpus SHA dd23e638...; protocol 49bc19df...; train code at integration 4f06a43. Never locked. B0 rules-only and B1 V4+guard, B2/L1 uncalibrated raw, not full HTTP. A3 handles fold-local temperature/threshold and A5 stages.
| Fold | System | C | Macro-F1 | False expense / nonexpense | Correct / n |
|---|---|---:|---:|---:|---:|
| 1 | B0 | — | 0.3409327 | 153/200 | 131/300 |
| 1 | B1 | — | 0.7495923 | 0/200 | 223/300 |
| 1 | B2 | 0.5 | 0.8133805 | 14/200 | 245/300 |
| 1 | L1 | 2 | 0.8805678 | 4/200 | 264/300 |
| 2 | B0 | — | 0.3939139 | 128/200 | 146/300 |
| 2 | B1 | — | 0.7948869 | 1/200 | 237/300 |
| 2 | B2 | 2 | 0.9012222 | 12/200 | 271/300 |
| 2 | L1 | 5 | 0.9665906 | 3/200 | 290/300 |
| 3 | B0 | — | 0.3783957 | 150/200 | 142/300 |
| 3 | B1 | — | 0.8009862 | 3/200 | 239/300 |
| 3 | B2 | 0.5 | 0.8490464 | 12/200 | 255/300 |
| 3 | L1 | 0.5 | 0.9029065 | 9/200 | 271/300 |
| 4 | B0 | — | 0.3908737 | 143/200 | 144/300 |
| 4 | B1 | — | 0.7991158 | 0/200 | 238/300 |
| 4 | B2 | 5 | 0.8978292 | 16/200 | 270/300 |
| 4 | L1 | 1 | 0.8937828 | 9/200 | 268/300 |
| 5 | B0 | — | 0.3220632 | 148/200 | 123/300 |
| 5 | B1 | — | 0.7591660 | 0/200 | 226/300 |
| 5 | B2 | 1 | 0.9070402 | 4/200 | 272/300 |
| 5 | L1 | 2 | 0.9012042 | 2/200 | 270/300 |

Restore all via shared A2 helper: `python -B -m research.v5.src.ablation_checkpoint --root research/v5/results/oof restore-all`. Every zipped member exact sha/size; fold_plan committed directly. All completed fold outputs verified by packer. No candidate promoted/frozen.