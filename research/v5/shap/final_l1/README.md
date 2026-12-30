# L1 C=2 development candidate: not release-approved

Exact calibrated model SHA dba5e842afe78743e891b4da4316070da6261ce4975b5e48850a78b1779c6baf,
background SHA 174ce24e9147e170391eb45fa477ff8286721369b0565f356c1beb803e091d9f,
runtime SHA b82014cdbafbb600d30128784d75f259df3cf049b04bce4a670535c5c7f15ab4.
Temporary manifest SHA 0d7723dee203580f5b3e32c87525f231cb6f33b23e958ff2dbd798376d328ab1,
source adbffe83804c469572e79936e823778aaaddd30b (actual app and runtime
same as integrated eedf708e). A3 selected final train-only calibration
T=.976617700350258, thresholds purchase=.55 expense=.85. No locked access.

## Regression (exit 1)
V4 -> L1 actual HTTP (FE numerator/true non-expense denominator):

| Set | V4 F1 | L1 F1 | V4 FE | L1 FE |
|---|---:|---:|---:|---:|
| old150 | .841037 | .781181 | 0/100 | 0/100 |
| recovered466 | .881675 | .831265 | 0/311 | 2/311 |
| U3 120 | .975102 | .966768 | 0/80 | 0/80 |
| G1 dev150 | .746394 | .824337 | 0/100 | 2/100 |

All four newly wrong FE raw expense through threshold, V4 guard, U1/U2/U3
and final HTTP, reason pascabeli, FX none. V5 SHAP exact 886/886;
V4 historic panel mismatches and 14 model bypasses preserved. Candidate
parser fixes changed previous FX bypasses; matched Dec26/Dec18 snapshot,
not actual current FX. Full 1,295,612-byte report compressed deterministically
to 28,512 bytes; summary contains both SHA and full reconstruction.

## Operational checks (exit 0, does not override safety failure)
One prescribed audit: 660/660 actual HTTP SHAP label/raw rank/additivity
(max 1.776e-15), 3,509,912 bytes, predictor warm p95 7.239076 ms
(95% bootstrap 6.308925–8.843933), local ASGI HTTP p95 21.730269ms.
AMD EPYC 7763, 9 visible CPUs, load before 1.04 and after 0.96;
shared host, no A5 parallel process and no repeated/cherry-picked timing.
50 deletion pairs mean signed top-minus-uniform drop 3.168114
CI [2.682431, 3.653797], 46/50 positive.
Each perturbation category 50 pairs: item and amount no final label change;
negation/time all 50 final label changes. Stability is descriptive on
authored templates, not clinical/user or causal model validation.

Benchmark reproduced via audit_candidate.run_audit(temp_manifest,root=temp_root)
and exact registered fixture set; detailed CSV/JSON retained including hardware.
No final manifest, deployment or release authorization.
