# CORD R3 replacement confirmation — final report

**All four confirmation numeric gates PASS.** Separate post-R2 confirmation, not a reversal of the failed original official test gate. No deployment or merge is part of this report.

Exact 300 frozen sampled receipts, no cross-split or within-sample duplicates; 288 eligible, 12 annotation exclusions (missing9, multiple/nonscalar1, ambiguous/noninteger2). Five conditions, 1,500 real attempted units per role including exclusions, 1,440 eligible per role. Both roles completed all12 groups; remote exact24 groups/3,000 units/1,500 paired identities. Only the 1,440 eligible paired outcomes contribute to scored results.

## Counts, rates and 95% intervals

Each cell: count (rate; 95% CI). Per-condition Wilson; pooled whole-receipt cluster bootstrap, 5,000 draws seed20261231, linear percentile95.

| Condition | Baseline correct | R3 correct | Baseline empty | R3 empty | Baseline wrong | R3 wrong |
|---|---:|---:|---:|---:|---:|---:|
| original | 136 (47.22%; 41.53–52.99%) | 170 (59.03%; 53.27–64.55%) | 145 (50.35%; 44.61–56.08%) | 111 (38.54%; 33.11–44.28%) | 7 (2.43%; 1.18–4.93%) | 7 (2.43%; 1.18–4.93%) |
| resolution_40 | 153 (53.12%; 47.36–58.81%) | 187 (64.93%; 59.26–70.21%) | 124 (43.06%; 37.47–48.83%) | 90 (31.25%; 26.17–36.82%) | 11 (3.82%; 2.15–6.71%) | 11 (3.82%; 2.15–6.71%) |
| blur | 134 (46.53%; 40.85–52.30%) | 167 (57.99%; 52.22–63.54%) | 149 (51.74%; 45.98–57.45%) | 116 (40.28%; 34.78–46.03%) | 5 (1.74%; 0.74–4.00%) | 5 (1.74%; 0.74–4.00%) |
| tilt_plus5 | 128 (44.44%; 38.82–50.22%) | 157 (54.51%; 48.74–60.17%) | 147 (51.04%; 45.29–56.76%) | 118 (40.97%; 35.45–46.73%) | 13 (4.51%; 2.66–7.57%) | 13 (4.51%; 2.66–7.57%) |
| photo_sim | 156 (54.17%; 48.40–59.83%) | 194 (67.36%; 61.75–72.52%) | 119 (41.32%; 35.78–47.08%) | 81 (28.12%; 23.25–33.58%) | 13 (4.51%; 2.66–7.57%) | 13 (4.51%; 2.66–7.57%) |
| pooled | 707 (49.10%; 43.96–54.03%) | 875 (60.76%; 55.90–65.69%) | 684 (47.50%; 42.50–52.57%) | 516 (35.83%; 31.04–40.56%) | 49 (3.40%; 2.01–5.00%) | 49 (3.40%; 2.01–5.00%) |

## Paired deltas and transitions

All changed outcomes are baseline empty → R3 correct. No baseline correct outcome was lost, no wrong status changed. Wrong delta is exactly zero in every condition and pooled; CI [0,0] in stored draws. Empty delta equals negative correct delta in every draw because wrong status is identical, so its reported interval is the sign-reversed stored correct interval (derived algebraically, not an additional bootstrap).

| Condition | Correct Δ pp (95% CI) | Empty Δ pp (derived 95% CI) | Wrong Δ pp (95% CI) | R3-only correct | Baseline-only correct |
|---|---:|---:|---:|---:|---:|
| original | +11.81 (+8.33 to +15.62) | -11.81 (-15.62 to -8.33) | +0.00 (+0.00 to +0.00) | 34 | 0 |
| resolution_40 | +11.81 (+8.33 to +15.62) | -11.81 (-15.62 to -8.33) | +0.00 (+0.00 to +0.00) | 34 | 0 |
| blur | +11.46 (+7.99 to +15.28) | -11.46 (-15.28 to -7.99) | +0.00 (+0.00 to +0.00) | 33 | 0 |
| tilt_plus5 | +10.07 (+6.60 to +13.54) | -10.07 (-13.54 to -6.60) | +0.00 (+0.00 to +0.00) | 29 | 0 |
| photo_sim | +13.19 (+9.38 to +17.01) | -13.19 (-17.01 to -9.38) | +0.00 (+0.00 to +0.00) | 38 | 0 |
| pooled | +11.67 (+8.26 to +15.21) | -11.67 (-15.21 to -8.26) | +0.00 (+0.00 to +0.00) | 168 | 0 |

Pooled transition: 707 correct→correct; 168 empty→correct; 516 empty→empty; 49 wrong→wrong; all other cells zero. R3 filled precision 875/(875+49)=94.69697% (baseline 707/(707+49)=93.51852%).

## Gates

- A. Paired pooled correct delta lower95 +8.26389 pp > 0: PASS.
- B. Original correct count 136 → 170: PASS.
- C. Paired pooled wrong delta upper95 0 pp ≤ 2 pp: PASS.
- D. R3 pooled filled precision 94.69697% ≥ 90%: PASS.
- E. Exact same frozen R3 engineering evidence: fictional 280/280, Python 116 pass + 1 prior optional skipped, Node 22/22; A6 engineering audit PASS. No fatal runtime failure in completed study.

## Operational error counts and exclusions

All attempted units (including annotation-excluded receipts) had identical upload-limit errors for each role: original32, resolution0, blur22, tilt31, photo0; total85/1500 per role. Stored aggregate does not stratify error counts by eligible/excluded, so exact eligible-only error counts unavailable without new row inspection. These outcomes stay in their original eligible or excluded mask; eligible errors counted empty. No fatal unexpected error. The primary official test gate remains failed, despite this confirmation pass.

## Disruptions and immutable provenance

- Original one-shot study was interrupted at most recent verified baseline70/1500 completed,71 started, workspace lost after executor key changed (23:48 WIB). No scores seen and no valid result.
- Owner 23:53 explicitly approved one replacement with durable group checkpoints. First incomplete replacement baseline01 attempt lost after last verified61/125 completed,62 started; workspace reset at00:08 WIB. No remote group existed. Restored exact source/dependencies/six shards/300 selection, restarted only that incomplete group under amendment. Remote interruption audit 1d4599fb4b9f49096d0c9130c12a109634c93e1c.
- Replacement all24 finalized groups each once remotely committed and verified before next group; no committed group rerun, no concurrent OCR, no score inspection until full24 and 1,500 pair IDs/hash/mask validated. One frozen complete-only scorer invocation, exit0. No additional inference or scoring recomputation.
- Frozen source archive9c0d7c066d8f504327ec626db8741d59f9ea9a30; amendment2981bc4b69685fbe55832cdfde13434784a4f13a; original protocol00a2e98921ef2b795f5f7880d01fc1397b321494; baseline176eb5332d204e23765d06d79ebf6f3573d43a84; R3 a08c1d38a08af5d84e6036bf6669ba4a3ecb5a2f. Final complete remote checkpoint ed309e05bd742ad54e872dcbff5339b8a267c0e1.
- Pinned HF CORD-v2 revision7f0115a4b758a71d6473b8d085751692da2fef98 (CC BY 4.0); source six SHA pins, original normalization/transforms, sample seed20261231, exact CPython3.12.16+11 packages+3 model SHA pins. No raw source, gold, predicted numbers, OCR text, or receipts in this aggregate report.

Source exact stored aggregate JSON contains per-condition counts, rates, Wilson/cluster intervals, correct/wrong paired intervals, all 3×3 transitions, errors and checkpoint hash manifest. Final-prefix JSON contains only group role/index/path/hash. The original official test-release decision is unchanged; owner decides whether and how to deploy.
