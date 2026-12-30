# Stage and slice analysis (development only)

`analyze.py` accepts only the exact public G1 corpus SHA dd23e638… and plan SHA5357b97…, synthetic train partition 1,500 rows/300 families. No locked input support. Every A5 fold must have its verified .sha256 marker; IDs/gold/slice/family and per-fold grouping are checked. A full run rejects missing folds and IDs; partial smoke needs explicit --allow-partial and is marked as such. Cross-check optional A1 baseline (B1 raw/threshold/V4 gate) and A3 calibration (calibrated raw/threshold, exact A5-pinned calibration report hash). A5 old production B1 panel mismatch is a quality finding, not a reason to delete affected rows. Candidate mismatch is highlighted.

```sh
python -B -m unittest research.v5.audit.slice_analysis.test_analyze -v
python -B -m research.v5.audit.slice_analysis.analyze \
  --folds-dir research/v5/shap/folds \
  --oof-dir research/v5/results/oof \
  --calibration-dir research/v5/results/calibration \
  --systems B1,B2,L1,L2,L3 \
  --output-dir /tmp/v5-slice-audit
```
Restore upstream checkpoints using their owners' instructions first. The output folder contains summary and one error JSON per system. Exact row IDs join the already public corpus; no raw sentences duplicated. Full final error list + deterministic review sample: safety-critical false-expense first (all), then rotate stage/slice strata until at least 50 or all if fewer. Manual reading of candidate sample follows coordinated final selection based on development rules, not on owner locked data. This script does not select a model.

## Reading the report
- Raw/threshold/V4 gate/U1/U2/U3/extract/draft/HTTP metrics and each slice; missing stages excluded from the observed raw denominator, but HTTP uses all verified rows.
- Adjacent transition counts distinguish correct→wrong and wrong→correct, not merely change; later repair is not a final error.
- Final errors attributed to last observed departure from gold, otherwise raw (or intentional model bypass if raw absent). This is an observed stage association, not causal proof. Includes upstream error_stage, trace and rule codes for inspection.
- Paired B1→candidate label changes on same IDs/folds, and introduced/removed false-expense routes.
- SHAP available/mismatch/missing flags and independently checked model-stage parity. Wilson row intervals are descriptive; correlated synthetic groups prevent population-level guarantees. Stage macro-F1 fixed three classes, even if a particular slice contains no support for one class. No release, calibration or training in this utility.
