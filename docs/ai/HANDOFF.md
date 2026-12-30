# A1 handoff — V4c E0/E1 runner source ready (not trained)

- Previous locked aggregate completed at 81f7d459; V5 remains rejected and no further fit.
- `research/v4c/src/train.py`, `test_train.py`, `TRAINING.md`: exact V4 chosen recipe, five held-new-family folds (4089 old fixed in every fold), final fitting, exact V4 portable model/SHAP mean export, immutable per-fold checkpoints and separate selection plan. E0 identity no fit independent of colloquial generation.
- 4/4 static tests passed (deterministic grouped plan, legacy fold=0, fixed recipe, human_val/combined file rejected). No training or real human data access. CPU dependency pins present: Python 3.12.16; NumPy 2.3.5, SciPy 1.17.0, sklearn 1.8.0.
- Coordinator merge only `research/v4c/src/train.py`, `research/v4c/src/test_train.py`, `research/v4c/src/TRAINING.md`. Next: wait for committed protocol SHA/commit and A2 human_dev+colloquial immutable input hashes, A4 exact v4-fixes SHA. Run documented E0 baseline then plan, each fold separately and checkpoint before next. A5 exclusively handles human_val; A5/A3 actual HTTP OOF replay/threshold selection from new rows only.
- This agent's attached workspace is read-only; connector can push code, local full fit requires an authorized writable cloud checkout (coordinator can run or assign). No main/force.
