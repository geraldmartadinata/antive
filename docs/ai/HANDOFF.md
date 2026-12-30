# A1 handoff — independent ablation aggregation verified

- G1 710dc60a; A1 primary all 20 folds and only-block all 25 folds saved; original V4 archive recovery complete where verifiable.
- Independent audit 95 exact archives; 17 ablation and 7 baseline-layer rows, 1,152 scalar metric cells exact match, plus confusion matrices. See research/v5/wip/ABLATION_AUDIT_A1.md.
- Next: technical V5 model card draft after final A3 calibration artifact verified. No fit or locked test by A1. Coordinator owns merge into ml-v5, never main.
- Restore: python -B -m research.v5.src.ablation_checkpoint --root research/v5/results/oof restore-all ; likewise with research/v5/results/ablation. A2 report paths are under research/v5/results/ablation. Model final_fit.py uses selection commit 9de9da3b and per-fold checkpoints (A3 executes).
