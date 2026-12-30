# M2.2 prefitting plan (A2)

**Hypotheses locked before any fit.** This branch contains only plan and metric code and prior data work; no training until coordinator approves G1 and commits exact corpus/protocol bytes. Do not use owner's locked set. 

## Changes and comparison

L2 (three handcrafted blocks only), L3 (LinearSVC with all five blocks), 5 leave-one-block-out and 5 single-block-only LR systems. Each ablation re-learns fold-local vocabulary, IDF and model; no permutation of already trained coefficient arrays. Same A1 six C values 0.1/0.5/1/2/5/10, model selection based on inner OOF raw cost then macro-F1/lower C. Fixed family nested five outer/three inner folds. L1 reference from A1, exactly matching held-out rows and plan hash. A3 separately calibrates logits; this report is raw argmax only, not full HTTP path or calibrated performance. 
- Dropping a block may reduce performance if useful, but block correlation can change direction. 
- Each one-block comparator probes sufficiency. No conclusion if empirical data disagree.
- L2 probes whether handcrafted cues alone match the five-block classifier; L3 probes estimator family without changing input or budget. 
- Curve tests T3: 10/25/50/100% outer-train **family** prefixes per label, SHA256 seeded ranking, strictly nested subsets and untouched held-out outer rows. Subsets refit new inner grouped folds, identical optimizer grid; 100% reuses A1 L1 predictions (not an independent extra fit). No monotonicity assumed.

Inputs: `research/v5/data/intent_corpus.csv` (train only, dev not used for tuning). The same 300 family units are used for paired OOF comparison. 5,000 cluster bootstrap replicates, stratified within pure-label family strata, same multiplicities for all systems. Report percentile CI and paired delta vs L1; this uncertainty is conditional on authored corpus, not population or human behavior. 
Primary references consulted before code: [scikit-learn grouped CV](https://scikit-learn.org/stable/modules/cross_validation.html#cross-validation-iterators-for-grouped-data), [nested CV](https://scikit-learn.org/stable/auto_examples/model_selection/plot_nested_cross_validation_iris.html), [learning curves](https://scikit-learn.org/stable/modules/learning_curve.html), [MacKinnon, Nielsen and Webb, Cluster-robust inference: A guide to empirical practice (2023), section 5.2 pairs cluster bootstrap](https://www.sciencedirect.com/science/article/pii/S0304407622000781). Rejected independent row bootstrap and random row CV because paraphrases within family share information; rejected ablation from old weights (no refit); rejected separate held-out splits per comparator (unpaired). User brief requires same group folds, not report score alone. Coordinator may copy these decisions to DECISIONS.md.

## Reproduction and checkpoints

Before G1, `python -m research.v5.src.ablation` builds and prints only structural plans, no learned state/files. 
`python -m research.v5.src.ablation_metrics` validates paired metrics using toy labels only. 
After G1 from integrated checkout (must be descendant of exact G1 commit), run picker:
```sh
python -m research.v5.src.ablation --execute --systems L2 --outer-fold 1 \
  --gate1-commit <G1_SHA> --corpus-sha256 <SHA> --protocol-sha256 <SHA>
```
One system or comma-separated systems, one outer fold at a time; push after it completes. Uses A1 `run_fold`, which writes model/background, inner/outer logits, grid, and hash-checked complete marker per fold. Continue missing folds without resetting verified checkpoint. No silent overwrite if gate, plan, config, source or file hashes differ. 
Generate `raw_ablation_results.json`, `ablation_summary.csv` and `learning_curve.csv` after all 5 folds (same gate parameters, `--summarize`); report partial explicitly if missing. Reference L1 from `research/v5/results/baselines/L1/outer_N`. Any missing/corrupt reference prevents paired score. No V5 release or external inference.

## Structural test log (TERVERIFIKASI; no fit)

- CPython 3.12.16 clean clone corpus byte check passed on `caac0dec1e78353262b3e3725b725c0357ff0173` with corpus SHA256 `dd23e638b6809d978b5cfb85a00129f8fd1bc29ce54024a8da05f806c894e878`.
- A1 prefit train code copied locally from `ab0fa762467d4db937f3bfeffefbdbbe2aaa19eb` for test; not duplicated or committed in A2 branch. `python -B -m research.v5.src.ablation_metrics` exit 0, toy paired bootstrap deterministic with absent IDs rejected. `python -B -m research.v5.src.ablation` exit 0, actual 1500 rows/300 families plan. Base SHA `5357b97d6dbfa350b9b0181e335b1cbd24894126ebaa8c6aa5e78f36d958294f`; all folds held out 300 rows; curve training 120/300/600/1200 rows each outer fold. Curve plan SHA 10 `54c6f0249e850025cf496772f63f23d505699056ca47b05835b6f7926593ce9b`, 25 `8d0a865a2e848963c96999f77b57c0362e65c4c413aaafb1424487e5dcf78463`, 50 `37fcb34429956d5f6edaaba35a168f089f6a5f5c4ac86c669707a7a7452e3f88`.
- Attempt `--execute --systems L2 --outer-fold 1` without gate parameters rejected exit 1 (ValueError explicit G1 commit and hashes required); no training.
- Training metrics **NOT STARTED**, no claims.
