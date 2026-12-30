# M5: full model refit, reproducibility guide (offline)

Status: **driver and plan validated, full rerun NOT executed**. This is a separate workflow from A6 archived-evidence replay. It does not use the owner's locked 120 sentences, call an AI/API, alter production, freeze a candidate, push anything, or install packages automatically.

## 1. Which kind of reproduction?

**Archived numerical replay**: `python -m research.v5.audit.reproduce --output /tmp/antive-evidence-replay` from integrated checkout. The read-only replay restores hash-checked raw/calibration/final artifacts into a fresh output area and re-computes metrics, not model training. At integration `0712b39c5dfe8e4b4104c742d861620eca3209aa`, A6 reported 39 partial integrated checks (see `docs/ai/HANDOFF.md`, A6 commit `ef89be2d5f17e92543d9cf48b9c14df8f7cd51a4`); strict final replay includes fallback results only after those are published. A1 independently matched 1,152 scalar metric/CI cells from the exact 95 archived ZIPs; [A1 audit](https://github.com/geraldmartadinata/antive/blob/4b50ffc063c89f76e2773e50d137e22f5e7022a2/research/v5/wip/ABLATION_AUDIT_A1.md). These successes prove saved evidence reproduction, not a second complete refit.

**Fresh full model refit**: use `research.v5.src.reproduce_training` below. Rebuild model state from frozen *synthetic train* corpus and exact grouped protocol rather than restoring old weights. The plan calls all original A1/A2/A3/A5 code in a new output root. The driver compares regenerated scientific tables to published numerical reference values (round to 4 decimals). If difference occurs, stop and record it; do not substitute historical numbers or loosen checks. Byte-level model serialization, Git provenance fields, OS and timing may vary; fresh timing is not expected to equal the original. No full rerun has been executed to verify this workflow end-to-end; therefore do not claim fresh-refit four-decimal agreement until its actual result is available. This task tested no-fit structure and schemas only.

## 2. Frozen inputs and environment

- G1 approval commit `710dc60a674f278e93ad538f01f9c7760bdea774` is an ancestor and contains the exact current bytes:
  - `research/v5/data/intent_corpus.csv` SHA256 `dd23e638b6809d978b5cfb85a00129f8fd1bc29ce54024a8da05f806c894e878`. Train 1,500 rows / 300 families (500 per class); dev 150 / 30 (50 per class), never fit or tune on dev.
  - `docs/ai/EVAL_PROTOCOL.md` SHA256 `49bc19df663d31f14738c924ff1f8a68e33d4f8742e1a3c245e8d828409c9aa5`.
  - Grouped plan SHA256 `5357b97d6dbfa350b9b0181e335b1cbd24894126ebaa8c6aa5e78f36d958294f`, outer 5 × inner 3 StratifiedGroupKFold, seed 1216; exact C grid 0.1, 0.5, 1, 2, 5, 10. Dataset generator `python -m research.v5.src.data_build --check` verifies corpus bytes without fitting.
- B0 rules and B1 V4 evaluate from separate, clean detached historical production checkout `65cabdb553c9c162741453dcf3ae2f29c1e6fa25`; no re-training of V4 in this refit. Historical V4 recovery/reproduction is a separate M0 evidence package. No network fetch happens in the refit driver.
- Plan verifies 23 source implementation/requirement paths byte-for-byte at `0712b39c5dfe8e4b4104c742d861620eca3209aa` (runner, feature definitions, configuration, calibration, fold HTTP, final fit, audits and requirements). HTTP common code matches original paired development app `e0d38bc75b430f060ad43e08ced926fff9f94c06`. A3 calibration source changed from historical `b08a098d…` to `0d20f858…` by adding portable-model schema, repeated-temperature-scale guard, nonempty feature, and mean-range validation; the calibration numerical formula was unchanged. The proposed fresh refit uses the hardened implementation and verifies metrics, not byte-identical metadata against historical calibration reports.
- Original selection file `research/v5/configs/final_selection.json` at commit `9de9da3b695857c37e92727f00bbddf97556d178`, file SHA256 `f3e3ecdca730b628353563372751ebf7c5c70d58810c4e34126c262063fdcb9c`, **L1 C=2**. Historical final L1 failed open regression: false-expense 2/311 historical dev and 2/100 new dev vs V4 zero, though the operational SHAP/size/latency checks passed. Keep negative result; do not automatically select a post-hoc ablation.
- Exactly one predeclared fallback recorded in `research/v5/configs/final_selection_fallback_L2.json` at commit `33f70392b4e6d927b8332378149922916bda0f03`, file SHA256 `119deff9b2c4e1a4c321716a6d67933f308ba93ad052a1df363902ce758c251c`, **L2 C=0.5**. Both selection commits and bytes are checked. This is development-only, regardless of subsequent open regression outcome. The driver never chooses another architecture, changes an ambang or uses locked outcomes. If both fail, V4 remains installed. See final frozen decision owned by coordinator/Claude.

Use CPython **3.12.16**, ML versions pinned in `research/v5/configs/requirements-ml.txt`: NumPy 2.3.5, SciPy 1.17.0, scikit-learn 1.8.0. Backend depends on `backend/requirements.txt` (includes OCR requirements), HTTPX, FastAPI, Pydantic; original HTTP evidence records Python/hardware and the current test environment observed FastAPI 0.141.1, HTTPX 0.28.1, Pydantic 2.13.4, Uvicorn 0.52.1. Install the known packages in the same local environment before running. If already installed, no action. For a verified predownloaded wheelhouse an offline setup is:

```sh
python -m pip install --no-index --find-links /local/wheelhouse -r research/v5/configs/requirements-ml.txt -r backend/requirements.txt
```

The driver records actual package versions and rejects ML/Python mismatches before training. Dependencies are not vendored and backend requirement ranges are not a complete transitive lock; no cross-hardware repeatability guarantee. CPU fit uses one thread (BLAS/OMP/MKL); local ASGI evaluation only. No `git fetch`, HTTP network download, package installation, provider credential or locked CSV is embedded in the driver.

## 3. One-command plan or refit

Use a full Git checkout of integrated `ml-v5` (not a shallow clone missing the exact historical commits). From repo root prepare the local V4 worktree once using existing object history; this command does not fetch from network:

```sh
git worktree add --detach /tmp/antive-v4-baseline 65cabdb553c9c162741453dcf3ae2f29c1e6fa25
```

Default no-fit planning prints all command argv and checks the frozen source/config Git bytes. It requires no existing baseline/output path and creates no files:

```sh
python -m research.v5.src.reproduce_training --self-test
python -m research.v5.src.reproduce_training --plan --output /tmp/antive-v5-refit --baseline-root /tmp/antive-v4-baseline
```

Actual explicit fresh refit (output is outside source checkout; both published D06 selections by default):

```sh
python -m research.v5.src.reproduce_training --refit --output /tmp/antive-v5-refit --baseline-root /tmp/antive-v4-baseline --selection both
```

Use `--selection L1` or `--selection L2` for only that final predeclared development trial (the common grouped experiments still run; not a fresh alternative search). `--plan` and `--refit` deliberately distinct. The driver aborts on source diff, missing gate object, invalid baseline root, frozen hash mismatch, missing checkpoint or four-decimal discrepancy. It writes plan metadata, logs, raw fit checkpoints, calibrated reports, figures, actual local fold HTTP and final open-regression/operational evidence only into isolated output, not to repo. Interrupted run: re-run the **same** command, same interpreter/checkout/output. Raw fold/selection/calibration/HTTP completion code rechecks hashes and skips verified checkpoints. Operational and regression output has an extra local completion marker; preserve partial/inconsistent reports for audit, then use a new output root if needed. No raw model or dataset is overwritten. The script does not push; if another agent performs the lengthy rerun for this project, commit verified checkpoints to its authorized development branch as instructed (not main), with the >50MB and privacy limits.

## 4. Exact workflow generated by driver

- 5 primary outer commands (B0/B1 frozen, B2 and L1 learned); 5 ablation outer commands each executing L2/L3 and 10 refits (drop each / use each of 5 blocks), plus LC10/25/50. LC100 reuses exactly the L1 reference; each smaller curve uses nested family subset and re-created inner folds with untouched outer heldout. Thus 17 learned variants × 5 outer folds × (6 C × 3 inner fits + selected outer refit) = 1,615 classifier fits plus calibration/HTTP evaluations, and 2 predeclared final selections each 5 crossfit folds + one full-train refit = 12 extra classifier fits. No actual timing estimate given; can take substantial CPU time. C1 optional IndoBERT and impulsivity training remain excluded as preregistered/unsupported.
- Recompute A2 paired raw layer and ablation summaries using **label-stratified family bootstrap** 5,000 draws seed 20261230; A3 calibration/HTTP aggregate uses its own separately declared family bootstrap method. Preserve both, don't silently merge intervals.
- For B2/L1/L2/L3, per-fold `calibration_checkpoint` calibrates selected inner OOF logits and exports scaled outer artifacts. `calibration_aggregate`, `calibration_compare`, `calibration_select_c` compute probability/threshold reliability/risk and six C-grid evidence.
- A5 `audit_fold`: B1 exact baseline, B2/L1/L2/L3 scaled candidate fold with inner-only calibration; 5 systems × 5 folds. `aggregate_folds` pools actual HTTP. Set is G1 synthetic train outer-held-out; no locked path or tuning. Comparison stage checks published tables to 4 decimal (using numerical tree sections, excluding metadata/timing); refit cannot advance to final selection if that fails.
- A1 `final_fit` runs 5 restartable crossfit folds for each selected architecture/C, then full-train assembly with descriptive dev logits; A3 `calibration_final` fits only full-train crossfit logits and saves unpromoted scaled candidate files. The `--selection-file` argument is exact **repo-relative** config file in both CLIs. A1 historical first selection L1 C2 uses 9de9da3..., later L2 fallback C0.5 uses 33f703...
- Driver creates a **temporary development-only manifest** inside output, referencing raw-derived scaled model/background and exact copied runtime. It is never `configs/frozen_candidate.json` (the production/locked evaluator's manifest). A5 `audit_regression` on four named open sets with exact hashes runs separately for each final trial using the temporary manifest, no locked file input. L1 expected exit 1 is an actual negative safety evaluation; driver accepts this only if completed report's gate agrees, never hides error exits. L2 is the one pre-authorized separate trial, not automatically chosen by new results. Driver compares final open metrics and candidate deterministic SHAP audit against published references when present (p95 and artifact bytes measured anew). A5 `audit_candidate.run_audit` uses explicit external root, 660 HTTP checks, 50 deletion/200 perturbation pairs. Open regression or operational success does not authorize lock evaluation/release.

Representative exact inner commands (the plan prints paths and gate hash arguments):

```sh
python -m research.v5.src.ablation_checkpoint --root research/v5/results/oof restore-all
python -m research.v5.src.ablation_checkpoint restore-all
python -m research.v5.src.calibration_archive restore-all
```

These restore published artifacts rather than training; prefer A6 replay above for a **disposable restored output**. Do not run restore commands into a source checkout with partial/conflicting raw folders. The ZIP helpers validate SHA-256 archive/member paths and complete marker, prohibit traversal, symlinks and conflicting overwrite; calibration final raw archive helper `python -m research.v5.src.calibration_final_archive --root <raw-output> --restore <assembled_raw.manifest.json>` restores final assembled files. Crossfit folds are separately versioned; A6's replay preserves those.

## 5. Validation done in this task (not a fresh full refit)

Tested on detached integrated source `0712b39c5dfe8e4b4104c742d861620eca3209aa`, CPython 3.12.16:
- `--self-test` exit0, 87 stage plan for both selections. Exactly 5 primary/5 ablation outer commands, 15 nonreference variants, 20 calibration folds, 25 actual HTTP folds, six-C budget and both final commit+relative selection paths. Unit test detects four-decimal mismatch.
- `--plan` exit0, all 23 implementation Git bytes plus G1, selections, pinned HTTP app checked. Output directory absent before+after, no model state generated. Every one of 12 distinct module CLI flag sets validated against `--help`. Inspection also confirmed A3 rejects absolute selection-file, so relative config paths used.
- `--refit` missing baseline worktree exits1 before output creation. No fit.
- Numeric comparison plumbing tested against **copied archived fixture reports only**, 12 development report trees and 3 L1 final open reference trees PASS (schema/logic test), reproduces archived L1 `open_false_expense_no_increase=false` in the comparison. This is not new evidence of fresh fit performance. 
- Actual full 87-step rerun was **not run**, no claim of refit wall time, 4dp repeatability on alternate host, or release readiness. The earlier original 85 learned outer-fold checkpoints and original final refits are still preserved; A6 strict replay is independent verification of exact archived evidence. User/Claude performs locked evaluation only after coordinator freeze of a single eligible candidate.
