# V4c reproducible fitting runner (A1)

No training is authorized by this source checkpoint alone. Coordinator first commits and records the exact SHA-256 of §protocol in docs/ai/V4C_PROTOCOL.md. Each run rejects a mismatched local/committed protocol hash or runtime checkout.

## Recipe and input boundaries

- E0: original V4 frozen weights/background and unchanged thresholds, actual V4fix runtime. No fit.
- E1: recovered V4 fitting data (4,089 rows) + permitted human_dev (60) + colloquial_train (>=600, >=200 per class/family constraints). Original V4 selected scales [.7,.95,1.3,1.05,1.15], C=2, seed 1216, min document frequency 2, sublinear TF-IDF, per-block L2, logistic max_iter=500, tol=1e-5, historical ID_* weight 3 and all other rows weight 1. Original thresholds expense=.55, purchase=.70.
- E2: same configuration/datasets, pinned E2 runtime featuring approved new general language features only. Separate checkpoint.
- E3: outside this runner; A3 consumes HTTP OOF evidence and the selection plan. No retuning of C or feature scales.
- Input whitelist only recovered fit.csv, human_dev.csv, colloquial_train.csv. The combined human file and human_val file are excluded before filesystem reads; never inspect, train on or imitate human_val. Only A5 evaluates it.
- Original group preserved as legacy:<group>; new group as new:<family_id>, human and derivative synthetic share exact group. Five deterministic grouped OOF folds hold out only the new families. All original 4,089 rows are fixed in every fold, with fold=0 in plan.csv; because E0 was trained on these rows, E3 selects only on held new rows. Deduplication with old data is a pre-freeze gate. No new model selection here. A single fitted model per fold and one final full-data fit.

## Commands

Run from a fresh research checkout containing the frozen protocol commit and approved data. Point RUNTIME to a separate clean worktree at the exact approved V4fix (E0/E1) or E2 runtime commit; the runner verifies runtime original V4 model/background hashes. Use the recovered dependencies in research/v5/wip/archive/v4/training/requirements.txt.

Example variables: PROTOCOL_SHA, PROTOCOL_COMMIT, RUNTIME, RUNTIME_COMMIT, HUMAN_DEV_SHA, COLLOQUIAL_SHA.

E0 baseline needs no corpus and performs no fit:

    python -m research.v4c.src.train --experiment E0 --stage baseline \
      --protocol-sha "$PROTOCOL_SHA" --protocol-commit "$PROTOCOL_COMMIT" \
      --runtime-root "$RUNTIME" --runtime-commit "$RUNTIME_COMMIT" \
      --output research/v4c/results/E0

For E1 (set EXP=E1; E2 uses EXP=E2 and its own runtime pin):

    common=(--experiment "$EXP" \
      --protocol-sha "$PROTOCOL_SHA" --protocol-commit "$PROTOCOL_COMMIT" \
      --runtime-root "$RUNTIME" --runtime-commit "$RUNTIME_COMMIT" \
      --human-dev-sha "$HUMAN_DEV_SHA" --colloquial-sha "$COLLOQUIAL_SHA" \
      --output "research/v4c/results/$EXP")

    python -m research.v4c.src.train "${common[@]}" --stage plan
    python -m research.v4c.src.train "${common[@]}" --stage fold --fold 1
    # Verify and push this fold before running folds 2,3,4,5 separately.
    python -m research.v4c.src.train "${common[@]}" --stage final

The final command refuses to run until all 5 fold manifests exist, match the exact plan/runtime/protocol, and every checkpoint artifact's SHA/size match. All completed output paths are immutable; an identical call validates and resumes rather than overwriting. Each checkpoint atomically moves a staged directory into place after export and portable parity checks.

## Output interface

- plan.json: immutable sources, runtime and protocol hashes, recipe, counts, family count, dependency versions and plan hashes.
- plan.csv: id,family_id,gold,source,fold for all training rows; no text.
- selection_plan.csv: same format restricted to human_dev and colloquial_train; A3's E3 selection scope. No text.
- folds/fold-N/predictions.csv: raw portable probabilities, argmax/top probability, original threshold decision and V4 guard; **not final HTTP predictions**. A5 joins allowed source data by ID and replays actual HTTP for accept/clarify/E0. No human_val.
- folds/fold-N/{model_v4c.json,background_v4c.json,manifest.json}; candidate/ equivalents for all-fitting final model. Original V4 JSON schema. Background exact training-row mean per block, equal reference rows, never held rows. SHA and byte counts are stored in checkpoint manifests.
- E0 baseline/baseline.json identifies exact V4 runtime model and SHAP background; A5 runs HTTP. Evaluator-specific candidate manifest is generated separately from checkpoint hashes in the exact merged runtime checkout; the resume manifest is not the evaluator manifest.

Tests: python -m unittest research.v4c.src.test_train. These are static contracts (no fit, no real human file read). Run after source checkpoint and before fitting.
