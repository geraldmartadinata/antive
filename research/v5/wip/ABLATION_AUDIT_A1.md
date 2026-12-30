# Independent M2.2 aggregation audit — A1

PASS (development evidence, not locked test or release). Independently opened all 95 distinct raw ZIP checkpoints: 75 ablation (15 variants × five folds), 20 primary (four systems × five folds). Verified SHA-256 of each ZIP and size/SHA-256 of each listed member. Each outer OOF system has 1,500 distinct held-out IDs, 300 homogeneous families, exact golden class and family membership from the frozen corpus. LC100 uses the same L1 predictions, not a new fit.

Independent implementation: reconstruct per-family 3×3 confusion matrices from raw logits (ties clarify, purchase, expense), use recorded rules/V4 guarded prediction where applicable; generate one seeded NumPy multinomial family-multiplicity matrix within each of three 100-family class strata (5,000 draws, seed 20261230); contract with family confusion via einsum; compute class recalls, macro-F1, accuracy, false-expense count/rate, coverage from counts, and paired percentile 95% intervals/deltas. No import of A2 aggregator and no fitting. Exact match to A2 raw_ablation_results.json (17 systems; all confusion cells + 816 scalar estimates, intervals and differences), baseline_layer_comparison.json (7 stage rows; all confusion cells + 336 scalar estimates, intervals and differences). Maximum numeric absolute error 0. The two reports overlap systems; 24 rows are not 24 independent experiments.

| Contrast | Δ raw macro-F1 vs L1 | 95% paired interval |
|---|---:|---:|
| L2 | −.021732 | [−.033929, −.009894] |
| L3 | +.000555 | [−.008829, +.009818] |
| drop_event | +.009883 | [−.000900, +.021297] |
| only_sequence | −.015912 | [−.032577, +.000619] |

Learning curves LC10/25/50/100 raw F1 .861853/.859064/.885474/.908911; the early dip means a monotone gain is not established. These are synthetic grouped development OOF results. They cannot establish superiority on real inputs or locked data, and raw block diagnostics do not override the predeclared complete HTTP selection rule.
