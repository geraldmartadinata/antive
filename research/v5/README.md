# Antive V5 research — reproducibility and research-only rejected candidate

**Dot did not run any locked set. Only owner/Claude may run the frozen research-only artifact against their private locked file.** G1 `710dc60a674f278e93ad538f01f9c7760bdea774` passed 30 Dec 2026. No new V5 release; active development.

- Corpus SHA256 `dd23e638b6809d978b5cfb85a00129f8fd1bc29ce54024a8da05f806c894e878`
- Protocol SHA256 `49bc19df663d31f14738c924ff1f8a68e33d4f8742e1a3c245e8d828409c9aa5`
- [Evidence index](../../docs/ai/INDEX.md), [handoff](../../docs/ai/HANDOFF.md), [queue](../../docs/ai/QUEUE.md), [protocol](../../docs/ai/EVAL_PROTOCOL.md), [limitations](../../docs/ai/LIMITATIONS.md).

## Verified commands (clean clone, Python3.12.16, Node24.24)
```sh
python -m pip install -r backend/requirements.txt -r research/v5/configs/requirements-ml.txt
python -m research.v5.src.data_build --check
python -m unittest discover -s tests -v
node --test tests/test_impulse_reflection.cjs tests/test_receipt_ocr.cjs
```

Historical V4 replay: from a detached unmodified baseline checkout (A1 archive merge parent commit `77923b7e20c04d83b65511b01ee1499e21a1fcd2`), `python -B -m research.evaluate_parse_v4 --handoff research/v5/wip/archive/replay --output /tmp/v4-replay.json --check`. Do not replay historical baseline from modified parser or V5 runtime.
Historic 150: detached `a3165e4c59715fa759e268733e6a6ab131d63ebd`, `python -m research.v5.audit.replay_v4` and `node research/v5/audit/replay_regret.cjs`.
Regret: `node research/v5/regret/simulate.cjs /tmp/regret-audit`; gzip -n raw sessions. OCR: see [ocr/README.md](ocr/README.md), model weights hashes in results; generated synthetic only.
Slot: `python -m research.v5.slots.generate` then `python -m research.v5.slots.evaluate --output /tmp/slots.json` with frozen date, compare record to final.json.

## M2 resume
See [training design](src/TRAINING_DESIGN.md). Each fold uses frozen G1 corpus/protocol and a clean baseline git worktree at 65cabdb. Prepare exact training checkout and artifacts from agent branches. Per-fold compressed checkpoint archive and manifest contain each exact raw file; restore without overwriting conflicts and verify digest (shared helper src/ablation_checkpoint.py to be integrated). Do not reduce grid or reread outer/locked for tuning.

Example after G1: 
```sh
python -m research.v5.src.train --input research/v5/data/intent_corpus.csv \
  --corpus-sha256 dd23e638b6809d978b5cfb85a00129f8fd1bc29ce54024a8da05f806c894e878 \
  --protocol-sha256 49bc19df663d31f14738c924ff1f8a68e33d4f8742e1a3c245e8d828409c9aa5 \
  --gate1-commit 710dc60a674f278e93ad538f01f9c7760bdea774 \
  --output research/v5/results/oof --systems B2,L1 --outer-fold 1
```
A3 calibration uses selected inner OOF, not outer. A5 full HTTP stage evaluator uses scoped development calibration artifacts only. All experiments now archived; [RESULTS](../../docs/ai/RESULTS.md), [full refit guide](wip/FULL_REFIT_GUIDE.md) and strict replay below. Research-only L2 candidate rejected for release and frozen at exact commit a8e31058; never deploy.

## Verified archived replay and separate full refit
```sh
python -B -m research.v5.audit.reproduce --output /tmp/antive-evidence-replay
```
Strict fresh detached checkout on 2836820 verified 43 checks exit0, missing=[] (A6); includes 75 ablation/raw/cal/HTTP, both final candidates, both false-expense gate booleans=false, slot/OCR/Regret. This reconstructs metrics from preserved raw evidence, not a second full fit. See [FULL_REFIT_GUIDE](wip/FULL_REFIT_GUIDE.md) and `python -m research.v5.src.reproduce_training --self-test`, `--plan --output /tmp/antive-refit --baseline-root /tmp/antive-v4-baseline`. Actual `--refit --selection both` is documented, full rerun not executed, no claim bit parity.

## Claude/owner-only locked evaluation
Checkout exact frozen manifest commit provided by coordinator. Verify private locked file SHA256 locally; then `python -m research.v5.evaluate_locked --input <private-locked.csv> --systems v4,v5 --locked --set-name owner_locked --output <private-output.json>`. Never add input or row-level output to this public repo (aggregate only with explicit approval). V4 baseline exact65cabdb, candidate L2 rejected research-only. The evaluator gives experimental evidence; no deployment or automatic release decision. Existing open regression safety criterion already false; no re-tuning or third candidate after output.

Final independent verification: research-only freeze a8e31058 exact candidate all 64 hashes, clean actual synthetic fixture smoke exit0 and full Python157/Node22 test suite exit0. Only Claude owner-private locked input pending. Strict replay evidence in audit/REPRODUCTION_FINAL.json. No refit or release changes allowed after freeze.
