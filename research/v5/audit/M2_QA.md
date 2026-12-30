# M2 independent QA (ongoing)

Exact integrated prefit snapshot `111f62d5567497e1aad776a5088d022d7c7ec265`; Gate1 authorization commit `710dc60a674f278e93ad538f01f9c7760bdea774`. Corpus SHA-256 dd23e638b6809d978b5cfb85a00129f8fd1bc29ce54024a8da05f806c894e878; evaluation protocol SHA-256 49bc19df663d31f14738c924ff1f8a68e33d4f8742e1a3c245e8d828409c9aa5; trainer SHA-256 4160264041966ffb9c74c007a6a867c27ea915dc4787a44ed07ae39efa46275b. Python3.12.16, NumPy2.3.5, SciPy1.17.0, sklearn1.8.0. Independent tests from integrated exact SHA, no full rerun or locked data:

- `python -m unittest discover -s tests -p test_v5_train_structure.py -v` 4/4 passed (0.155s).
- `python -m unittest discover -s tests -p test_v5_calibration.py -v` 12/12 passed (0.690s).
- `python -m unittest discover -s tests -p test_v5_runtime.py -v` 10/10 passed (0.683s).

A1 and A2 independently created byte-identical base plans (SHA-256 `5357b97d6dbfa350b9b0181e335b1cbd24894126ebaa8c6aa5e78f36d958294f`). Independent standard-library verifier `verify_fold.py` checks 1500 train IDs, no dev IDs, 5 outer partitions with 1200/300 rows (240/60 families), 100 per held-out class each outer, 3 inner partitions per outer; exact group/row union and disjointness, OOF coverage exactly once, all classes, each group hash. Fold plan is deterministic; no model fit by A6. The verifier independently recounts confusion, per-grid cost and macro-F1 (from each grid confusion), confirms selected C by preregistered ties, chosen inner OOF metrics from logits and ID/group provenance, outer metrics from logits or rule predictions, model/background and complete markers and source hashes. It checks saved uncompressed folder artifacts (if archives, restore with A1/A2 archive scripts first). Reproduce once all checkpoint folders are available:

```sh
python -m research.v5.audit.verify_fold --repo <exact-integrated-111f62d-checkout> --plan <restored-fold-plan.json> --folder <restored-B0/outer_1> --folder <restored-B1/outer_1> --folder <restored-B2/outer_1> --folder <restored-L1/outer_1> --folder <restored-L2/outer_1>
```

All first-fold raw checkpoints recomputed independently, `FOLD1_REVIEW.json`. n=300 each, not heldout user data. Stages differ, so **do not** directly claim production improvement from comparison of B1 guard metrics vs raw candidates. B1 guard here stops at V4 gate (not U1–U3/draft/HTTP), B0 old rules-only, B2/L1/L2 raw argmax. Full actual HTTP baseline/candidate evaluation assigned separately, and calibration before conclusions.

| System/stage | correct/n | Macro-F1 | false expense / 200 | selected C |
|---|---:|---:|---:|---:|
| B0 rules-only |131/300|.340933|153|n/a|
| B1 V4 gate |223/300|.749592|0|n/a|
| B2 raw argmax |245/300|.813381|14|.5|
| L1 raw argmax |264/300|.880568|4|2|
| L2 raw argmax |260/300|.866823|7|.5|

M2 remains ongoing; these are single-fold descriptive results and not complete experiment evidence. Do not authorize model release. A6 will recount further complete checkpoints and calibrated metrics as published. User's locked test not accessed.

## Remote checkpoint restoration (fold1)

Fresh pinned A1 clone `76c71c7111fad95fd1b4114ca8bdafc2365bf9f8` and A2 clean detached worktree `f65166f828f1943bec06982f5bdf4aab88c04f0d`. A2 shared checkpoint helper restores all six actual published archives: B0 and B1 (3 members each); B2, L1, L2 (6 each); plans (4). Member hashes and complete markers verified; `diff -r` against the exact locally observed fold folders found no changes; all 5 metrics independently recounted on restored data. Parsed JSON equal (dictionary order only initially), canonical sorted serialization matches SHA-256 `208b589956d89dd54b077603831f56a5cb8da0096da25a44135a09e01526ab90`. Archive hashes and sizes in `FOLD1_REMOTE_RESTORE.json`. No retraining.

## Independent calibration re-count (fold1)

Script `verify_calibration.py` checks existing A3 outputs using independent inverse-temperature convex derivative bisection (not the calibrator's log-temperature golden-section). It recounts all 100 inner and 100 outer threshold-grid candidates, the cost tie break, each of 300 rows' probabilities and predictions, all probability metrics and 10 reliability bins, and all 21 metric CI intervals (7 × before/after/delta) from 5,000 paired family bootstrap samples. Also validates raw plan and OOF digests, reliability/risk CSV hashes. Use:

```sh
python -m research.v5.audit.verify_calibration --plan <same-plan.json> --report <A3-restored-outer_1.json> --raw <raw-outer_1-dir>
```

Three first-fold reports B2, L1, L2 PASS, JSON evidence `calibration_fold1_*.json`, independent T within 1e-7 relative. All three threshold policies yield false expense0/200 **at threshold stage only, not full HTTP**. NLL did not always improve; report negative result.

| System | T | Purchase/expense threshold | F1 after threshold | NLL raw→calibrated |
|---|---:|---|---:|---|
| B2 | .260032 | .75/.95 | .792601 | .586489→.426706 |
| L1 | .890709 | .60/.85 | .875571 | .342458→.355102 |
| L2 | .760177 | .65/.85 | .856822 | .368488→.384527 |

These are single-fold development results, not final release evidence. Real full-path comparison and later folds remain pending.

## Final primary local/remote raw and calibration review

A1 b4bf2fed and A2 8497cd0: 30 raw archives restored byte exact against producing folders, complete markers/plan/family checks and independent metrics all pass. A1 pooled summary 5b6495fb exact paired family bootstrap and per-class intervals; see both raw aggregate review JSON files. A3 00f5183e: twenty calibrated archives restored, all 100+100 per-fold threshold grid, independent inverse-temperature solution, 300 posterior rows, 21 paired interval checks, scaled hashes; four pooled 1,500-row reports independently reconstructed including 100 grid cells and CIs, see PRIMARY_CAL_ALL_REVIEW.json. NLL did not always improve. Local A5 25 SHA-marked reports all 1,500 IDs/300 families per system exact gold; D06 selection independent L1, C2. Final HTTP branch verification separately pending. No development rows or locked data used.
