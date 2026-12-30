# Reproduction of V5 research evidence

## Single-command replay (no fit)

In a clean **ml-v5** clone, with the repository's Python dependencies installed and Node available:

```sh
python -B -m research.v5.audit.reproduce --output /tmp/antive-v5-replay
```

The output path must not exist and must be outside the checkout. Use a Windows absolute directory instead of /tmp where appropriate. The command restores raw and calibration archives into that directory, checks source and member digests, independently recomputes primary and calibrated metrics/intervals, full saved HTTP stages and paired intervals, reconstructs the ablation/learning-curve and baseline comparison tables, independently checks paired ablation CIs, verifies both separated final raw crossfits and calibrated candidate bytes and both open regression/operational QA results, recounts six slot-extraction reports, recounts OCR evidence, and executes the deterministic Regret Lab simulation. `reproduction.json` records check commands, SHA-256 and explicit missing items; a strict run fails if anything required is missing. Evidence PASS does not mean release PASS: per-candidate open false-expense gate booleans are reported separately, including negative findings. `--available` is a progress-only replay, not final acceptance. This does not retrain, run HTTP inference afresh, or access Claude's locked test. Do not run against a checkout containing real customer information.

Real HTTP and OCR report metrics are computed from saved synthetic rows. To rerun actual inference, follow `research/v5/shap/FOLD_PROTOCOL.md` and `research/v5/ocr/README.md` separately. The independent pooled HTTP verifier requires the original Git history (not shallow checkout). Expected Python numerical dependency versions are recorded in the training protocol and OCR summary. Node v24.24.0 produced the Regret Lab evidence; the raw session CSV is compared after decompression.

## Explicit full refit (not used by replay)

Use new empty output locations; exact G1 commit and hashes are checked by the training program. This is compute-intensive, and uses only the new synthetic train/dev split. Full refit commands recreate the experiment; do not promise bit-identical timings or floating-point output across environments. Baseline B0/B1 run original frozen inference, not refit:

```sh
git worktree add --detach /tmp/antive-v4-frozen 65cabdb553c9c162741453dcf3ae2f29c1e6fa25
GATE=710dc60a674f278e93ad538f01f9c7760bdea774
CORPUS=dd23e638b6809d978b5cfb85a00129f8fd1bc29ce54024a8da05f806c894e878
PROTOCOL=49bc19df663d31f14738c924ff1f8a68e33d4f8742e1a3c245e8d828409c9aa5
python -B -m research.v5.src.train --input research/v5/data/intent_corpus.csv --gate1-commit "$GATE" --corpus-sha256 "$CORPUS" --protocol-sha256 "$PROTOCOL" --systems B0,B1,B2,L1 --baseline-root /tmp/antive-v4-frozen --output /tmp/antive-v5-full-raw
python -B -m research.v5.src.ablation --execute --gate1-commit "$GATE" --corpus-sha256 "$CORPUS" --protocol-sha256 "$PROTOCOL" --output /tmp/antive-v5-full-ablation --reference-output /tmp/antive-v5-full-raw
python -B -m research.v5.src.ablation --summarize --gate1-commit "$GATE" --corpus-sha256 "$CORPUS" --protocol-sha256 "$PROTOCOL" --output /tmp/antive-v5-full-ablation --reference-output /tmp/antive-v5-full-raw --figure-dir /tmp/antive-v5-full-figures
```

Use the original source SHA that generated the fit if source hashes later change. For every primary candidate fold, regenerate temperature, thresholds and scaled artifacts from the exact fresh raw fold. The following assumes the earlier Bash variables and outputs exist:

```sh
for system in B2 L1 L2 L3; do
  raw=/tmp/antive-v5-full-raw
  if [ "$system" = L2 ] || [ "$system" = L3 ]; then raw=/tmp/antive-v5-full-ablation; fi
  for fold in 1 2 3 4 5; do
    python -B -m research.v5.src.calibration_checkpoint --source "$raw/$system/outer_$fold" --plan /tmp/antive-v5-full-raw/fold_plan.json --system "$system" --fold "$fold" --output-dir /tmp/antive-v5-full-calibration --artifact-dir /tmp/antive-v5-full-scaled
  done
done
```

Final candidate refit, preserving the rejected L1 and the single preregistered L2 fallback separately:

```sh
for system in L1 L2; do
  if [ "$system" = L1 ]; then c=2; sel=9de9da3b695857c37e92727f00bbddf97556d178; file=research/v5/configs/final_selection.json
  else c=0.5; sel=33f70392b4e6d927b8332378149922916bda0f03; file=research/v5/configs/final_selection_fallback_L2.json; fi
  raw=/tmp/antive-v5-final-raw-$system
  for fold in 1 2 3 4 5; do
    python -B -m research.v5.src.final_fit --gate1-commit "$GATE" --corpus-sha256 "$CORPUS" --protocol-sha256 "$PROTOCOL" --selection-commit "$sel" --selection-file "$file" --system "$system" --C "$c" --output "$raw" --fold "$fold"
  done
  python -B -m research.v5.src.final_fit --gate1-commit "$GATE" --corpus-sha256 "$CORPUS" --protocol-sha256 "$PROTOCOL" --selection-commit "$sel" --selection-file "$file" --system "$system" --C "$c" --output "$raw" --assemble
  python -B -m research.v5.src.calibration_final --raw "$raw" --selection-commit "$sel" --selection-file "$file" --output /tmp/antive-v5-final-cal-$system --candidate-dir /tmp/antive-v5-final-cal-$system/candidate
done
```

The final fit reproduces the authorized research procedure, not a deployment; it does not select thresholds on the locked set. The replay deliberately does not expose a flag to open that set.

## Independent primary evidence

A1 raw source 5b6495fb, A2 raw 8497cd0, A3 all calibration 00f5183e plus paired 20919bb and A5 full HTTP ed923702 were checked from exact remote Git history. The 223 KiB full HTTP QA JSON is gzip-compressed losslessly; its uncompressed SHA-256 is `ecac4c0acb8dde14a77a9c83ebb6b908a1740d47e2ac40ac8aca1e79cd93c7c8`. A3 paired comparison independently checks 50 intervals, A5 paired aggregate 28 intervals. Raw, threshold, pre-guard and full HTTP claims must remain distinct.
