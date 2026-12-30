# A1 handoff — E1 full checkpoint published; proceed E2

- E1 all five folds and final fit complete; all private encrypted checkpoints saved. Final fit 4796 rows, 49 iterations, 21.968s, 4796/4796 portable parity, max 1.67e-15, model/background 4597197 bytes.
- Safe batch only `research/v4c/results/E1/{fold-4-aggregate.json,fold-5-aggregate.json,final-aggregate.json,safe_artifacts/*}` and `research/v4c/src/restore_safe_checkpoint.py`. Six model/bg/manifest ZIPs independently audited A6 126/126; exact byte restore and replay verified. No prediction/validation row or raw data in archives. Index documents intentionally withheld private predictions.
- E1 fails numerical release gates in A5 independent one-shot validation; don't rerun. User authorized safe scanned artifacts to experiment branches. E2 next, same immutable corpus+fold plan, runtime exact 54e859d00b50c17bf3c1fb4080e44d210374e05e, no adaptation from validation. No main/deploy/force.
