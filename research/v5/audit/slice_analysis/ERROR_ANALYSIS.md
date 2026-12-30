# Analisis kesalahan V4 (B1) vs L1, sebelum uji pemilik

TERVERIFIKASI through G1 outer-fold development only, 1,500 synthetic rows/300 held-out families per system from the public frozen corpus. Each fold file and upstream raw/calibrated traces were hash-verified. L1 selected separately by coordinator D06, not from this manual review. Fixed cohort and labels unchanged; no retraining/guard changes or locked set access. B1 is exact historical production V4 from 65cabdb, with older FX and SHAP panel; L1 uses integrated V5 candidate fold runtime and common updated guards. Therefore compare systems end-to-end, not only learned weights.

## Summary by stage

| Stage | B1 observed/correct | B1 F1 | B1 false expense | L1 observed/correct | L1 F1 | L1 false expense |
|---|---:|---:|---:|---:|---:|---:|
| Raw | 1498/1232 | .826549 | 9 | 1500/1363 | .908911 | 27 |
| Threshold | 1498/1207 | .810098 | 5 | 1500/1314 | .878883 | 3 |
| V4 gate | 1498/1161 | .780678 | 4 | 1500/1239 | .830180 | 1 |
| U1 | 1498/1172 | .787917 | 1 | 1500/1242 | .832073 | 0 |
| U2 | 1498/1174 | .789276 | 1 | 1500/1242 | .832050 | 0 |
| U3 | 1498/1169 | .785990 | 1 | 1500/1236 | .827993 | 0 |
| Extract | 1498/1149 | .772657 | 1 | 1500/1217 | .815127 | 0 |
| HTTP | 1500/1151 | .772923 | 1 | 1500/1217 | .815127 | 0 |

B1 two early FX bypasses are gold clarify; they have no raw prediction. Across common 1,500 actual HTTP records, 90 B1-wrong became L1-correct; 24 B1-correct became L1-wrong. L1 removes one B1 false expense (P066-3), introduces zero new. Final 0/1000 nonexpense false-expense is a synthetic development result (descriptive Wilson upper ≈0.383%); not guarantee in production. B1 historical panel mismatches 25, L1 0/1500 and all additivity checks pass. Upstream A1 B1 and A3 L1 raw/threshold parity matches all observed stages. Note raw L1 makes **27** expense mistakes vs historical raw 9; learned accuracy improvement is not safety without calibrated threshold and guard.

## Final-error origin

| Last departure or first observed wrong | B1 count | L1 count |
|---|---:|---:|
| raw model | 242 | 102 |
| threshold | 34 | 78 |
| V4 gate | 46 | 75 |
| U2 | 2 | 3 |
| U3 | 5 | 6 |
| extract | 20 | 19 |
| Total HTTP label errors | 349 | 283 |

Not causal evidence: trace attribution is the last observed departure from correct gold on a final wrong row; if never earlier correct, origin raw. Some wrong model values are repaired. L1 raw→threshold 78 correct lost, 29 recovered; threshold→V4 gate 77 lost, 2 recovered; V4→U1 3 recovered; U1→U2 3 lost and 3 recovered; U2→U3 6 lost; U3→extract 19 lost; extract/draft/HTTP no additional label change. These guard losses can be conservative and intentional. Do not remove guard or lower threshold based on these known rows.

## HTTP by slice (paired same IDs)

| Slice | n | B1 correct | L1 correct |
|---|---:|---:|---:|
| ambigu | 40 | 40 | 40 |
| biaya_jasa | 45 | 34 | 36 |
| di_luar_topik | 75 | 68 | 69 |
| negasi | 135 | 85 | 89 |
| paylater/cicilan | 125 | 100 | 99 |
| pembayaran | 190 | 137 | 135 |
| pembayaran_gagal | 55 | 55 | 55 |
| perencanaan | 245 | 195 | 220 |
| pihak_ketiga | 130 | 111 | 112 |
| promo/FOMO | 130 | 99 | 99 |
| slang/typo | 135 | 103 | 107 |
| tanpa_kata_kerja | 100 | 31 | 64 |
| tanya_informasi | 40 | 39 | 38 |
| transaksi_campuran | 55 | 54 | 54 |

Biggest L1 gains are noun/transaction-record style (without verb) and planning. Net decline in payments (-2), PayLater (-1), informational questions (-1) despite overall gain. Slice sample small and skewed by gold class; use accuracy counts rather than comparing slice macro-F1 with absent classes.

## Manual review of 50 distinct L1 errors

`manual_review_L1_50.csv` records actual public synthetic text, exact ID, label, stage, observed rule, individual reading, and potential label ambiguity. Sampling was fixed by error utility (all false-expense first; none exist, so deterministic rotating stage/slice cells). This is an inspection of 50/283 errors, not random or exhaustive, not a new benchmark. Full error trace for all 283 and selected sample in `L1_errors.json`; all stage and slice counts, uncertainty and paired ID differences in `summary_selected_L1.json`.

Findings across reviewed categories:
- **Unrecognized completed payment and indirect payer evidence.** Examples E035-1 abbreviation "brsan", E041-4 abbreviated "kluar td", E050-3 paid receipt, E055-3 personal share already paid. Raw, threshold, V4 gate, U3 and extractor hold in different cases. Payment evidence cannot be inferred from a product alone; conservative confirmation remains justified on ambiguous phrasing.
- **Negation scope and timing.** P021-2 and P022-1 defer payment now yet retain buying plan; E027-1 negates only PayLater while cash settlement is completed. Distinguish denied *method/current timing* from denied action. C025-3 explicitly denies plans/payment yet raw purchase persists. Do not adapt rules after seeing locked outcome.
- **Information requests and mixed transactions.** C078-2 weather forecast, C039-2 watt specification, C114-2 voucher meaning, C118-3 mixed participant expenses are clarifications, but raw purchase survives all gates. A clearer intention/actor/status boundary is needed.
- **Checkout without settled funds.** C017-1/4 completed PayLater checkout with future bill classified purchase, while the locked label guide defines these as clarification. Not an automatic payment; preserve no transaction write.
- **Ambiguity in gold wording.** E077-1/4 lack unambiguous tense; E015-1 "Bulan ini ... bayar" can describe pending schedule; E017-1 "Aku lunasi..." may be completed or future; P087-2 may be product consideration or general research. The author-label guide fixes labels for this test; no relabeling after observation. These limitations mean upper performance does not prove all examples are determinate.

Recommended next study only: expand consented independent authored paraphrases for these slices, review tense/agency ambiguity against explicit written label definitions and preserve abstention. A5 evaluates the actual final frozen candidate separately; this OOF audit cannot establish calibration, final deployment performance or real-world behavioral effect.
