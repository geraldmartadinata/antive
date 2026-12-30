# L2 C=0.5 last development fallback: rejected for release

Exact calibrated model SHA 3fb6da255762cf27a2aec010089b66fd429c5f06924263ee01fba7eb3a978c98,
background SHA 5bcc588239836c21e2e5177b1b2ce876f9d340e99e631b2490b1ae81b7735027,
runtime SHA b82014cdbafbb600d30128784d75f259df3cf049b04bce4a670535c5c7f15ab4.
Temporary manifest SHA 40691dcdf74c4f5655f983ebec57fbccec0e8b2779aa6c4ac6f3fc8a43e823d7,
approved source 46939e73000df05c683a8a5f2a1ff1263526d5b2 (actual app/runtime
same as L1; regression script copied byte-identical from 76c3845).
A3 final train-only T=.8096070778971628, thresholds purchase=.60 expense=.85.
Same frozen procedural fixture sets and same historical offline FX
context as L1. No locked evaluation or tuning.

## Regression (exit 1)
V4 -> L2 actual HTTP (FE numerator/true non-expense denominator):

| Set | V4 F1 | L2 F1 | V4 FE | L2 FE |
|---|---:|---:|---:|---:|
| old150 | .841037 | .776544 | 0/100 | 0/100 |
| recovered466 | .881675 | .821972 | 0/311 | 1/311 |
| U3 120 | .975102 | .966768 | 0/80 | 0/80 |
| G1 dev150 | .746394 | .805280 | 0/100 | 2/100 |

All three newly wrong FE are raw expense surviving threshold, V4 guard,
U1/U2/U3 and final HTTP, reason pascabeli, FX none. V5 SHAP exact 886/886;
V4 historic panel mismatches and 14 model bypasses preserved. Full report
compressed deterministically; summary contains both SHA and reconstruction.
Both L1 and L2 fail preregistered release gate. Keep V4, no further
candidate retries or guard/threshold changes. Coordinator may freeze one
rejected artifact research-only for external independent follow-up; it
remains rejected regardless of a later locked result.

## Operational checks (exit 0, do not override safety)
One prescribed audit: 660/660 actual HTTP raw rank/final SHAP label/additivity
(max 1.776e-15), 252,555 bytes (2,060 feature coordinates), predictor p95
24.875754ms (95% bootstrap 20.762566–38.538471), local ASGI HTTP p95
88.531485ms. Predictor max 302.3485ms and HTTP max 474.783165ms retained;
shared-host timing, no repeated/cherry-picked run, not Vercel latency.
AMD EPYC 7763, 9 visible CPUs, host load before 1.23 and after 1.36;
one sequential A5 process. No assertion that the smaller model is faster.
50 deletion cases mean difference top-minus-uniform 2.935924
CI [2.481204,3.390643], 45/50 positive. Each perturbation category 50
pairs: item/amount 0 margin and no final label change; negation/time
50/50 final label changed. Descriptive on authored fixtures; not causal,
clinical, or real-world generalization evidence.

Benchmark audit_candidate.run_audit(temp_manifest,root=temp_root).
Detailed CSV/JSON preserved. No final manifest, deployment, or promotion.
