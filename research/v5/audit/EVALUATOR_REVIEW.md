# M1.2 independent clean-clone evaluator review

Version checked: `dc7f30e3cdc9abf728b7ede22143fc8ff7bd9e61` in `ml-v5-a3`. Fresh `git clone --single-branch --branch ml-v5-a3 ...` then `git checkout --detach <sha>`. No locked data requested or opened. Environment Python 3.12.16, FastAPI 0.141.1, HTTPX 0.28.1, Pydantic 2.13.4.

- `python -m unittest discover -s tests -p test_v5_eval.py -v`: 8 passed, exit 0; actual V4 ASGI isolated from evaluator checkout.
- `python -m research.v5.evaluate_locked --input /tmp/nonexistent-a6-locked-placeholder.csv --systems v4,v5 --output /tmp/antive-a6-should-not-exist.json`: exit1, `Frozen V5 not available: missing research/v5/configs/frozen_candidate.json`; no output file. Nonexistent placeholder proves gate checked before opening input (not holdout).
- Converted 150 old public `research/intent-examples.csv` test rows to required schema (id,text,label,blank slots, slice=old-open-regression). `python -m research.v5.evaluate_locked --systems v4 --input <converted> --output <temporary-json> --set-name historical-open-regression`: exit 0. Exact V4 `65cabdb553c9c162741453dcf3ae2f29c1e6fa25`; FX 2026-12-30, as_of 2026-12-18, age12, expired. HTTP 126/150, macro-F1 .8410365435 (CI bootstrap [.7849432541,.8939052810]); false-expense 0/100, Wilson CI upper .0369934982. 144 model-scored; SHAP144/144 present+additive, 139/144 match HTTP. None of 150 texts in JSON. The old fixture isn't holdout.

**Functional V4 smoke passed; candidate V5 lock is not tested because G1 pretraining has no candidate.** Two hardening findings passed to A3:
1. V5 uses a tracked-clean checkout but untracked importable code can still affect runtime. Prefer a clean detached worktree at candidate SHA (like V4).
2. Input digest should be computed from the exact bytes parsed rather than rereading after evaluation; avoids mismatched hash if file changes during run.

M4.3 independent document review at `573f87cb`: target per opportunity, independent outcome, consent, participant-level split, separated randomized intervention, no model or collection: accepted. Recomputed normal sample formula 293.154415/group →294; 20% attrition 368/group=736. Precision half-width p=.3 n323 =.04997634. Preregister numeric false-alarm/calibration release criterion and missing outcome bounds before collecting.

Updated reviewer checks: de91ea96aca371dafc9dfcc21f7b7828e1276a4b, exact checkout 11/11 passed; final 8a520d1e9fbbabe7324af6c94412706dbb170a7a, exact checkout 12/12 test_v5_eval passed (12.662 s), including clean detached candidate worktree, input single-byte snapshot against mutation, and distinct hashed tracked model/background manifest. Both previous hardening findings addressed. No locked evaluation or model fit.
