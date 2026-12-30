# V5 training core, pre-G1 design

No training or calibration before coordinator G1 approval. Code imports without fit. CLI requires exact corpus and evaluation-protocol SHA plus approved commit (ancestor, contains exact bytes). Source hashes are checkpoint keys; atomic completed fold resumption validates file hashes.

## Method decision and primary sources (read 30 Dec 2026)

- [StratifiedGroupKFold, sklearn 1.8](https://scikit-learn.org/1.8/modules/generated/sklearn.model_selection.StratifiedGroupKFold.html): family stays in one partition; fail on group/class errors. Random row split rejected.
- [Nested vs non-nested CV](https://scikit-learn.org/stable/auto_examples/model_selection/plot_nested_cross_validation_iris.html): separate hyperparameter selection from outer estimate.
- [TfidfTransformer](https://scikit-learn.org/stable/modules/generated/sklearn.feature_extraction.text.TfidfTransformer.html): fit dictionary/df filter/IDF/normalization on train partition, transform held out. Reuse only within same partition across C, never across split. Five existing V4 blocks, fixed scales 0.7/.95/1.3/1.05/1.15. LR L2 LBFGS max_iter 1000 tol1e-5; SVM L2 dual auto max_iter10000 tol1e-5. SVM raw OVR margins get separate calibration, no raw confidence claim.
- Inner raw argmax C selection lowest mean cost, highest macro-F1, smallest C; A3 calibrates selected config inner OOF. Exact ties clarify > purchase > expense. B0 rules/B1 raw frozen V4 guard run from 65cabdb separate process, B0 logits null. HTTP evaluator separately uses frozen V4 and candidate worktrees.
- Portable output has five blocks, fold-learned IDF, coefficient absorbs block scale, empty absent block allowed only candidate. Background means unscaled and aligned to vocab insertion order. This is provisional raw artifact, not final frozen manifest.

## After G1 ONLY
Install pinned ML environment from configs/requirements-ml.txt + backend requirements; prepare separate clean production worktree at commit 65cabdb553c9c162741453dcf3ae2f29c1e6fa25 for B0/B1.

```sh
python -m research.v5.src.train --input research/v5/data/intent_corpus.csv \
  --corpus-sha256 <G1_CORPUS_HASH> --protocol-sha256 <G1_PROTOCOL_HASH> \
  --gate1-commit <G1_SHA> --output research/v5/results/oof \
  --systems B2,L1,L2,L3 --outer-fold 1
```

Every fold outputs selected inner_oof and outer_eval raw JSONL (no texts), grid.json, raw portable model/background, complete.json digests. Push each fold. Separate baseline: same command with --baseline-root <clean-path> --systems B0,B1. Calibrate raw fold using A3 contract. Final full-train OOF after architecture/C selection: --final-system L1 --final-c 2 (illustrative, not selected). A3 calibrates full-train OOF and A5 freezes manifest. Do not inspect locked owner set.

A2 shared API: load_rows, make_fold_plan, count_features, fit_feature_counts, fit_features, fit_linear, predict_logits, run_fold(..., blocks=(...), kind='lr', c_grid=C_GRID). For curves subset outer-train families and regenerate inner split only; keep outer eval unchanged. 
Structural no-fit test: `python -B -m unittest discover -s tests -p 'test_v5_train_structure.py' -v` 4/4 pass.
