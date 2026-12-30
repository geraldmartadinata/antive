# M2.1 raw development fold checkpoints (A1)
G1 gate 710dc60a. Dataset 1500 train, 5 grouped outer folds (300 each). Corpus SHA dd23e638...; protocol 49bc19df...; train code at integration 4f06a43. Never locked. Raw results are not calibrated, B0 rules-only and B1 V4+guard, not HTTP. A3 handles fold-local T/threshold and A5 stages.
| Fold | System | C | Macro-F1 | False expense / nonexpense | Correct / n |
|---|---|---:|---:|---:|---:|
| 1 | B0 | — | .3409327 | 153/200 | 131/300 |
| 1 | B1 | — | .7495923 | 0/200 | 223/300 |
| 1 | B2 | .5 | .8133805 | 14/200 | 245/300 |
| 1 | L1 | 2 | .8805678 | 4/200 | 264/300 |

Fold 1 command completed exit0 in 33.174 s wall (30.702s user), per-fold raw model export parity max error 1.55e−15 B2 /6.22e−15 L1. All original raw bytes packed deterministic ZIP, exact member SHA in manifests. Restore using shared A2 helper from root: `python -B -m research.v5.src.ablation_checkpoint --root research/v5/results/oof restore-all`. Source fold plan is committed directly; archives preserve paths <system>/outer_<fold>/. No model promoted/frozen.
