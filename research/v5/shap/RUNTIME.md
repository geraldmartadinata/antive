# Offline candidate evaluator wiring (structure only, before G1)

This module is not imported by Antive's production app. No real V5 weights
or frozen_candidate.json are committed by this task. Synthetic test fixtures
are temporary tiny invented coefficients and do not represent a trained model.

Coordinator/A1/A3 contract:
- `research/v5/src/runtime.py::evaluation_context(manifest_path=None)`
  yields the actual in-memory read-only ASGI app. Default manifest:
  `research/v5/configs/frozen_candidate.json`; per-fold dev may pass a path.
- Manifest requires candidate_id, artifacts [{path,sha256}], model_bytes
  list, and distinct model_path/background_path relative to repo root.
  Both JSON paths must be model_bytes and all artifacts hashchecked.
  Runtime file itself must be pinned. A3 independently checks tracked
  clean candidate commit and artifact manifest. No silent fallback.
- Model schema `antive-id-v4.0`, labels in canonical order
  clarify,expense,purchase; 5 blocks: character,word,ordered_cue,context,event.
  Each block vocab maps feature -> [idf,coefC,coefE,coefP]; empty blocks
  supported. Fit block scale and temperature are folded into coefficients
  and intercept; no second temperature transformation in inference.
  Thresholds expense/purchase represent calibrated probabilities.
- Background JSON model_sha256 exact file hash, positive integer n,
  5 means arrays in exact vocabulary insertion order. Each mean is
  unscaled normalized TF-IDF coordinate. Empty block means [].
- Exact tie precedence V5 only: clarify > purchase > expense, no epsilon.
  Runtime executes this threshold selection and only adjusts historical
  U1 raw tie label when probabilities are exactly equal; non-tie difference
  fails. Actual core probabilities establish raw order, not reconstructed
  roundoff. Historical V4 is unchanged after context exit.
- Uses model/SHAP references in dedicated process with temporary patches.
  Request runs original V4 gate, U1-U3, extractor, shared FX, English
  bypass, and drafts.analyze. Trace observes one predictor/extractor call;
  grouped SHAP uses already-observed trace. No transaction write.
  Output V5 model identity and hash, actual final intent, exact raw
  contrast; FX/English bypass model=None/shap=None. If routed candidate
  becomes unavailable or explanation fails, evaluator fails closed.
- Context does **not** install a candidate in production or run a server.
  Only ASGI local sequential `POST /api/parse` is evaluated. Standalone
  /api/ai/intent-shap remains V4 production-specific; future approved
  installation needs its own integration and acceptance.
- Restores all original V4 module references and cached data on context
  exit, even exception. Reject nested/concurrent contexts. This is
  process-global research-only injection; do not mix with live traffic.

Test:
```sh
python -B -m unittest discover -s tests -p test_v5_runtime.py
python -B -m unittest discover -s tests -p test_v5_shap.py
```

Ten tests with structural synthetic fixture; actual HTTP V5 margin 3,
reference margin 2.25, no double inference/extraction calls in traced
candidate path; no model or SHAP on FX/English bypass; U3 vetoes forced
raw expense; equal purchase/expense selects purchase and equal all
selects clarify; strict near-tie still selects larger score. Reject
missing manifest, wrong hash, reference dimension/model mismatch,
outside paths, unpinned runtime, sensitive input; restore V4 after
normal and exceptional exits, V4 response exact before/after.
Earlier full Python suite after runtime 111 tests/110 pass/1 existing
skip before adding exact-tie test; 10/10 runtime and 5/5 SHAP tests
pass after tie update. Candidate statistical, latency, and frozen
artifact checks are deferred to actual training and G2.
