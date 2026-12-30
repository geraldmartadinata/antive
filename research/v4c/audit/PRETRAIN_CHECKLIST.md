# V4c audit requirements (before any fit)

Status: **checklist, not acceptance**. A2 must deliver protocol, exact data hash and sanitized aggregate, before the coordinator releases fit. A5 is sole human_val evaluator, A6 audits numbers and source from clean clone without running human_val.

## Gate before E0 / E1

- Pin commit and SHA256 of `docs/ai/V4C_PROTOCOL.md` prior to fitting. E0 is fixed V4 production weights/thresholds + approved V4 parser-only fixes at exact PR SHA; no model change. V4 hash and background SHA remain same; original V4 expense=.55, purchase=.70.
- Source CSV SHA256 per owner: c7b9eff2f8dfc284d8c2ee7cee70e979fb3af6efc45385bfd9597310dcbb5b0c; 120 rows, 60 dev+60 val, seven label corrections documented. Original V5 report untouched. Only human_dev may be used for features/training or generation. Val not held out for final release and not training source.
- Record exact train file allowlist and hashes, family linkage of every human_dev variant, group split seed and assignments; compare all experiment folds. No val path in fit/generation. Source audit alone cannot prove a human/agent never saw a text.
- E1 at least 600 colloquial rows, 200 families, ≥200 each label; source counts human/AI; contrast cases and required slang/verb/pronoun/temporal slices. No cross-family exact or normalized duplicates. Near-duplicate (masked token Jaccard≥.8) across splits must be reported as counts, not val examples; no training from val.
- E2 adds only general feature patterns derived from dev; each pattern has counterexample and tests. Predeclare all changes before any val results.
- E3 select one E1/E2 ancestor from predeclared development/OOF rule, not val errors. Only grouped out-of-fold predictions with same eligible rows, E0 benchmark on those rows, cost constraint FE ≤ E0; optimize expense recall then macro-F1 with deterministic tie-break. Do not use val to choose thresholds, features or additional experiments.
- Predeclare experiment evaluation mechanics and exact metrics: HTTP, 95% intervals, all four historical/open sets + human_val. Keep legacy labels invariant; note conflicts. Distinguish family-clustered old/new synthetic intervals vs appropriate row-level human_val interval.
- A5 evaluates human_val once per experiment E0–E3, returns aggregate only. Do not save/push val per-row traces, quoted errors, scenario IDs. Freeze/reject candidate only after gates; no fifth experiment. Stop if all fail or 2027-01-03.
- Required candidate gates: FE no increase vs E0 in **all five** sets; expense recall +10 percentage points on human_val; F1 higher on human_val, old sets no decrease >2pp; no class recall decrease >5pp on human_val; artifacts <10 MB; warm predictor p95 <50ms; SHAP label+additivity 100%; A6 independent clean clone audit. Require FX/other model bypass separately accounted, not silently excluded.
- Fresh final lock owned by Claude: 60 rows/20 per label; FE ≤1/40 and ≤v4fix; F1 + expense recall >v4fix; other recall no decrease >5pp; all development gates retained; owner approves merge. No raw lock here, no rerun. Claim superiority only if lower paired CI>0; 0/40 FE Wilson upper≈8.8%; one writer limits generalization.

## Reproduction commands

Run after checkout of **exact pinned commit** on a clean clone:

```
python -B -m research.v4c.audit.verify_v4c --self-test
python -B -m research.v4c.audit.verify_v4c --human research/v4c/data/kalimat-manusia-120.csv --text-col <actual-text-field> --label-col <actual-label-field> --family-col <actual-family-field> --id-col <actual-id-field>
python -m unittest discover -s tests -v
node --test tests/test_impulse_reflection.cjs tests/test_receipt_ocr.cjs
```

Use actual schema (omit family/ID options if column absent, provide explicit stable scenario→family map for derivatives). Optional `--corpus` adds aggregate overlap/privacy check. Numeric-only PII review counts may include fictional prices; do not print values or val rows. Source checks exit1 on failure. `audit_oof_plan` validates fold metadata only; exact path/schema to be integrated after protocol. Matrix helpers recalculate point metrics, Wilson, and section-5 non-operational candidate gates without running the evaluator. For paired CI validation use A5's exact aggregate/metadata and independently reconstruct only **open-set** row pairing; human_val paired interval is reported, not independently reconstructed if A5 alone owns row-level access.

This is preparation, not claim of model training, code parity or production deployment. A6 will publish run outputs and exact hashes separately after protocol/data delivery.
