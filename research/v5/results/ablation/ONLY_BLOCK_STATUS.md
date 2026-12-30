# M2.2 only-one-block raw development (A1)
Same fixed 5 grouped outer folds, 6 C grid and inner selection as L1; five systems retain exactly one of five blocks. A2 aggregates pairwise family bootstrap with L1 after restored archives. Plan SHA5357b97d6dbfa350b9b0181e335b1cbd24894126ebaa8c6aa5e78f36d958294f. G1 710dc60a, source b486a450571a9b32ef7f68af47404b319bafb733. Raw uncalibrated argmax, not HTTP or locked.
| Fold | System | C | Macro-F1 | False expense / nonexpense | Correct / n |
|---|---|---:|---:|---:|---:|
| 1 | only_character | 1 | 0.7923926 | 12/200 | 238/300 |
| 1 | only_context | 2 | 0.7873357 | 18/200 | 237/300 |
| 1 | only_event | 0.5 | 0.7745475 | 16/200 | 234/300 |
| 1 | only_sequence | 0.1 | 0.8735468 | 5/200 | 262/300 |
| 1 | only_word | 0.5 | 0.8238144 | 14/200 | 248/300 |
| 2 | only_character | 5 | 0.8916472 | 13/200 | 268/300 |
| 2 | only_context | 0.5 | 0.8510981 | 8/200 | 255/300 |
| 2 | only_event | 0.1 | 0.8324817 | 13/200 | 249/300 |
| 2 | only_sequence | 0.5 | 0.9133597 | 5/200 | 274/300 |
| 2 | only_word | 2 | 0.9013443 | 11/200 | 271/300 |
| 3 | only_character | 10 | 0.8498481 | 9/200 | 255/300 |
| 3 | only_context | 1 | 0.8361956 | 11/200 | 251/300 |
| 3 | only_event | 0.1 | 0.8380006 | 11/200 | 251/300 |
| 3 | only_sequence | 0.5 | 0.8752621 | 10/200 | 263/300 |
| 3 | only_word | 5 | 0.8243699 | 17/200 | 248/300 |
| 4 | only_character | 10 | 0.8582177 | 16/200 | 258/300 |
| 4 | only_context | 0.5 | 0.8310178 | 9/200 | 249/300 |
| 4 | only_event | 1 | 0.8261861 | 11/200 | 248/300 |
| 4 | only_sequence | 0.1 | 0.8943438 | 7/200 | 268/300 |
| 4 | only_word | 0.5 | 0.8979455 | 17/200 | 270/300 |
| 5 | only_character | 10 | 0.8768430 | 10/200 | 263/300 |
| 5 | only_context | 1 | 0.7972666 | 6/200 | 238/300 |
| 5 | only_event | 0.5 | 0.8016995 | 9/200 | 240/300 |
| 5 | only_sequence | 1 | 0.9078886 | 1/200 | 272/300 |
| 5 | only_word | 1 | 0.8904543 | 7/200 | 267/300 |

Restore exact members with shared helper: `python -B -m research.v5.src.ablation_checkpoint --root research/v5/results/ablation restore-all`. A2 owns base/curve plan archives. No locked data or candidate promotion.