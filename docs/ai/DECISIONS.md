# Keputusan teknis V5 (koordinator)

| ID | Status | Pilihan dan alasan | Alternatif ditolak / batas | Sumber |
|---|---|---|---|---|
| D01 | TERVERIFIKASI | V4 tetap production; kandidat baru branch ml-v5 saja; checkpoint 15 menit, semua klaim dapat dilacak. | Main merge/deployment tanpa persetujuan; ad hoc retraining. | Smoke HTTP 30 Des; initial commit 15dd1bea; HANDOFF. |
| D02 | TERVERIFIKASI | Freeze V4 artifact, cari korpus historis exact hash; tidak menyusun ulang lalu menamai V4. | Menganggap data hilang sebelum pencarian Library; memakai set lama sebagai final holdout. | docs/ai-handoff.md, hasil A1 akan disimpan. |
| D03 | RENCANA TERKUNCI SEBELUM FIT | Nested StratifiedGroupKFold; family sama tidak menyeberang train/test; model linear vs rules dan SVM dengan budget konsisten. | Random split yang menghafal templat; deep model tidak wajib. | [Scikit-learn grouped split](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.StratifiedGroupKFold.html), EVAL_PROTOCOL.md (A3). |
| D04 | RENCANA | Apabila candidate logistic linear disahkan, SHAP eksak pada logit/margin; decision trace terpisah dari raw margin. | Menafsirkan SHAP sebagai kausalitas perilaku. | [Lundberg & Lee, 2017](https://papers.nips.cc/paper_files/paper/2017/hash/8a20a8621978632d76c43dfd28b67767f-Abstract.html); kode antive/ai/explain. |
| D05 | RENCANA | Studi perilaku observasional prospektif dan RCT terpisah; tidak ada fit impulsivity baru di M0–M5. | Label DTI, Regret Lab, dataset survei agregat per orang sebagai outcome transaksi. | [Verplanken & Herabadi](https://doi.org/10.1002/per.423), [Moser et al.](https://yardi.people.si.umich.edu/pubs/Schoenebeck_ImpulseBuying19.pdf), [Riley](https://www.bmj.com/content/368/bmj.m441.full), IMPULSIVITY_STUDY_PROTOCOL.md. |

## D06 — final candidate decision, before pooled outer results

Use existing locked EVAL_PROTOCOL cost matrix, not a new outcome-dependent metric. Compare the four primary candidates B2/L1/L2/L3 on **all** 5 outer folds and actual HTTP pipeline (n=1500), with fixed fold-specific inner calibration/threshold; no locked data; do not select from only current partial folds. Candidate ranking: minimize false-expense count on the full HTTP outer development predictions as primary risk gate; among tied, lowest mean predeclared cost; then higher macro-F1; then smaller artifact/ simpler feature set if exact tie. This operational choice reflects user requirement to avoid false-expense; report all scores, even when V4 or simple models beat candidate. Candidates must support valid exact SHAP/hash and runtime tests, size/latency gate applied before locked eval. If strongest candidate fails engineering gate, report and choose next ranked only before freeze and no locked access. If no candidate qualifies, freeze decision not to install V5; do not lower M5 gates. This is a selection rule recorded after first few outer-fold partial diagnostics existed but before pooled complete architecture metrics; it does not change the locked protocol or tune on owner set. Full locked release criteria stay unchanged.

For chosen architecture, final C is selected from pooled **inner** OOF grid reports (mean predeclared raw misclassification cost across five outer-train runs; tied higher average macro-F1, then smaller C). All train folds use identical counts; retain per-fold chosen values and full grid, no outer-based retune. Then full training group OOF used for final T/threshold, refit train-only, dev150 as descriptive and regression old sets as safety checks. Log exact C choice and alternatives. Do not tune on dev/locked after freeze.

## D06 result, independently checked (not locked)

| System | HTTP 1500 OOF F1 | False exp /1000 | Mean cost | Inner chosen final C |
|---|---:|---:|---:|---:|
| B1 V4 production | .77292254 | 1 | .25 | frozen |
| B2 | .78265682 | 2 | .242 | 1 |
| L1 | .81512749 | 0 | .20266667 | 2 |
| L2 | .80214089 | 0 | .22066667 | .5 |
| L3 | .82366115 | 2 | .20466667 | .5 |

A6 independently verified exact complete 25 local actual HTTP reports SHA markers, each 1500 IDs/300 heldout families, gold/corpus and calibrated raw/threshold alignment; all candidate SHAP labels and additive parity 1500/1500 (V4 production 1473/1500 label match). A6 independent L1 C=2 across 5 inner grids total cost1963/6000 repeated inner OOF, mean .32716667, average macro-F1 .899655; this is tuning, not independent. Source remote reports to be merged after final per-agent checkpoint. **L1 selected for final candidate refit** by risk-first D06 (zero false expense, lowest cost among L1/L2). L3 has higher descriptive macro-F1 but 2 false-expense; not chosen. No gate release claim yet, no locked access. Final A3 full-train grouped OOF T/threshold + refit using A1 shared training core; candidate artifact held private to development until manifest/freeze with all acceptance. Keep V4 currently served.
