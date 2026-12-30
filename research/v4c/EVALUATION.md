# V4c offline evaluator instructions

This evaluator never contacts a hosted endpoint. Each system executes the real
ASGI /api/parse from an exact clean git worktree. V4 production is pinned to
65cabdb553c9c162741453dcf3ae2f29c1e6fa25; v4fix must be the exact PR head
pinned in the protocol. V4c uses only the portable candidate weights and
matching SHAP background, with the native V4 route and thresholds. The
candidate commit must include the required v4fix app tree, the applicable
signals source, and pinned research/v4c source and artifacts. Do not substitute
the V5 runtime. Model weights and reference hash for V4/v4fix must be identical.

## Candidate manifest

From exact candidate worktree, after model/background exported and before
evaluation, create a new tracked manifest using:

    python -m research.v4c.make_manifest --model <relative-model.json> --background <relative-background.json> --candidate-id E1 --pin docs/ai/V4C_PROTOCOL.md --output <relative-manifest.json>

The final candidate must use research/v4c/configs/frozen_candidate.json;
development/fold evaluation may pass another exact tracked relative manifest.
Commit manifest and referenced source/artifacts together and pin the commit.
The model hash in the SHAP background must match model bytes. Each manifest
pins the evaluator, runtime, signals, V4 core, SHAP and application source.
A SHA is not evidence of a correct training process; preserve and audit
training provenance independently. The evaluation runtime is research-only,
never enabled in production.

## E0–E3 (A5 only)

Use a current clean integration checkout containing the frozen data and protocol.
Prepare one owner-only receipt directory outside Git prior to E0 and preserve it
for all four experiments. Invoke exactly once per experiment:

    python -m research.v4c.evaluate_development --experiment E0 --v4fix-sha <exact-pr-sha> --protocol-sha256 <protocol-hash> --human-val-sha256 <validation-hash> --receipt-dir /private/A5-receipts --output <aggregate-E0.json>

If the exact human_val split is retained privately instead of integrated, pass
--human-val-file <private-exact-split.csv>; the protocol hash still applies and
only A5 reads it after the once-per-experiment receipt.

For E1/E2/E3 additionally set --v4c-sha and --manifest to the exact candidate
and candidate manifest. E0 private cache contains internal inference labels,
IDs and alignment metadata but never text or actual slot value. It must remain
owner-only and **never** be committed. The aggregate output includes confusion,
paired intervals and better/worse counts. Started receipt is created before
reading human_val; after any failure inspect receipt metadata without reading
data and do not rerun a consumed experiment. The guard is local: use the
single A5-owned directory, not a new directory for retries. Preserve aggregate
results and receipt hash metadata (without private cache bytes) after every
run. A6 may check aggregates and rerun public old sets; must not rerun human_val.

Per protocol: legacy date 2026-12-26, human_val/locked 2026-12-30; offline FX
snapshot 2026-12-18 fixed. Bootstrap 5,000 seed1216, grouped clusters on old
sets, gold-stratified row on human_val and locked. Wilson for rates. Annotation
blanks are excluded from slot denominators, not interpreted as a target absence.

## OOF five-fold threshold replay

Use prefit selection_plan.csv and exact human_dev/colloquial_train sources only.
Each manifest must reference the actual held-fold model and background (not the
full-fit artifact). Example (one fold, checkpoint, then repeat folds 1–5):

    python -m research.v4c.oof_http --parent-experiment E1 --candidate-sha <exact-fold-artifact-commit> --v4fix-sha <exact-pr-sha> --protocol-sha256 <protocol-hash> --human-dev-sha256 <dev-hash> --colloquial-sha256 <colloquial-hash> --plan <relative-selection_plan.csv> --manifest-pattern 'research/v4c/<run>/fold-{fold}/eval-manifest.json' --output-dir <new-output-dir> --fold 1

Then same options with --combine (without --fold) to emit predictions.csv and
provenance.json for A3. These are TRAINING-fold labels/probabilities only.
Output does not contain text. Each native/accept/forced clarify evaluation
executes actual downstream HTTP; native and candidate original threshold
decisions must agree with cached counterfactual branches. For E3 direct
verification use same options (without --combine), --replay-table
<combined-predictions.csv> --expense-threshold <selected> --purchase-threshold
<selected> and a separate output directory. This executes chosen thresholds
directly for every held-new input and must match counterfactual replay; no
human_val involved. No E3 changes to model weights, features or temperature.

## New final locked set (Claude/owner only)

Run from the exact frozen candidate commit, fetch PR SHA to the same clone if
needed. Use a new 60-row owner-authored set (20 per label), not the prior 120
now development data. Use same interpreter/dependencies across systems.
Input CSV requires id,text,label; optional slice,family_id,item,price,
payment_method,months are supported; empty optional annotations are unscored.

    git switch --detach <frozen-V4c-commit>
    python -m research.v4c.evaluate_locked --input <new-private.csv> --systems v4,v4fix,v4c --v4fix-sha <exact-pr-sha> --v4c-sha <frozen-V4c-commit> --locked --set-name owner_locked --output <new-private-aggregate.json>

Return only the aggregate report, input/manifest/evaluator SHA and owner
authorship/overlap attestation. Never send raw rows or per-row outputs. Local
gates are not merge approval; all development gates and owner approval remain
required. Input is only opened after exact code/artifact checks. No output
overwrite; candidate source must be reviewed for other egress routes beyond
ordinary Python sockets, DNS, and no-network ASGI. CI is wide for n=60; do not
claim superiority unless paired delta CI lower bound is positive.

## Exact local runtime reconstruction (rejected experiments)

For each experiment, evaluation/runtime-bundle-manifest.json records a
scoped local Git bundle SHA, prerequisite public commit, exact local candidate
commit/tree and allowed changed-file hashes. For E1 the detailed commit
metadata is in evaluation/runtime-reconstruction.json; for E2/E3 it is in
the bundle manifest's refs. Each failed candidate bundle is encrypted in
private retention, not a duplicate public model archive. Exact source-only
reconstruction was executed for all three full-fit evaluation commits.

Select the full candidate's receipt object (not the entire list) into a
temporary JSON file. Fetch the exact public parent and source_commit.
Recover the pinned portable model, SHAP background and original training
manifest from the corresponding A1/A3 artifact archive. Then:

    python -m research.v4c.reconstruct_runtime --record <one-receipt.json> --model <model_v4c.json> --background <background_v4c.json> --training-manifest <manifest.json>

The script verifies every input hash, deterministically recreates the exact
manifest and candidate Git tree, derives the existing public v4fix author
identity, reconstructs the original commit object SHA, and writes a local-only
ref. It never pushes, trains, or accesses human_val. Do not claim a different
connector-created commit has the original SHA. If the exact required artifacts
cannot be recovered, report it rather than rerunning the consumed validation.
