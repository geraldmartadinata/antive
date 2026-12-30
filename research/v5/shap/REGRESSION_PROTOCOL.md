# Open-set paired final-candidate regression

The registered four sources have fixed SHA-256 checks and counts:
old repository test150, recovered historical development466, historical U3
120, and **only** the G1 new dev150 (30 families, 50 each label). The
last is development, not locked; training1500 is never selected here.
Historical annotations are kept unchanged, not treated as independent or
newly harmonized labels. Each compares exact historical production commit
65cabdb553c9c162741453dcf3ae2f29c1e6fa25 in a separate interpreter
against the selected portable candidate via the actual ASGI /api/parse.
No external network or transaction writes; all candidate model/background/
runtime hashes verified. The same Dec26 profile date and Dec18 reference
FX bytes used historically are patched in both, therefore age eight days
and stale at a seven-day lifetime. This is historical parity, not present-day
FX performance. Current production/test candidate references may differ.
 
Report actual HTTP confusion/metrics, paired family bootstrap, FE counts and
IDs, new FE IDs even if total is unchanged, FX status changes, per-stage
predictions, and SHAP parity/additivity, no text or extracted private slots.
Bypassed requests must have no model and no SHAP. Any higher FE count in
an individual set or SHAP failure fails this regression gate. Historical V4
panel mismatches are preserved, not fixed retroactively. Negative results
must be written before nonzero exit; no retry with a different candidate
after observing the independent locked set.

Run from the integrated candidate source:
```sh
python -B -m research.v5.shap.audit_regression --baseline /path/to/exact-v4 \
 --manifest /path/to/development-manifest.json --model-root /path/to/model-root \
 --output /tmp/open-regression.json
```
The manifest may be temporary, not the final frozen manifest. No fitting.
