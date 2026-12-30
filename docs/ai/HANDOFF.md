# A1 handoff — M0 done; M2 core source pre-G1
- M0 archive branch checkpoint e9602645cb4e4a449e5a314921ce57afb33191f8 contains V4 fit/dev/runtime, U3 120 & replay layout, XGB 97 with original data/results/weights, and provenance docs; model V4 production remains beku. Unknown T1 items in RECOVERY.md.
- M2 source/config only in research/v5/src/train.py, configs/training.json + requirements, tests/test_v5_train_structure.py, TRAINING_DESIGN.md. Four structure tests passed, **no classifier/vectorizer/calibration fit**.
- Fold schema and shared API sent to A2/A3/A5. No training until coordinator declares G1 pass and supplies exact corpus/protocol hash and G1 SHA. Use command in TRAINING_DESIGN, per-fold checkpoint push. A1 owns B0/B1/B2/L1; A2 shared fitter for L2/L3 and ablation/curves; A3 calibration; A5 candidate runtime.
- Main and production unchanged. No set terkunci read.
