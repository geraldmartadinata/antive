# Independent review of V4 archive (A3, no fit)

Tanggal 2026-12-30. Status **TERVERIFIKASI**: read-only audit on public branch A1 commit c385a8a6fbab1450e50698812d464789f91f2dab, exact Git blob bytes. Never instantiated or fitted classifier; no set locked V5 access. A1 later branch may have additional documentation; audited member bytes remain pinned to this SHA.

## Reproduction and results

`git fetch origin ml-v5-a1` then `git show <SHA>:research/v5/wip/archive/v4/training/<file> | sha256sum` (uses public committed copy, not original private ZIP). SHA-256 matched all 11 reported files:

| File | Bytes | SHA-256 |
|---|---:|---|
| fit.csv | 397508 | 4bb6b006edffe3438d9aa69301d69fdc8af752b368c9987caaab48d0e580823b |
| development.csv | 48091 | 3878e07b8118ebab69ded214bf361f8afa9bcc9cd333e11af8d44975a2b2e0d7 |
| train.py | 7397 | bb92263cf1b99a60ec828461bb6284e8eea85d04c08d334f81372a6b953f9dbf |
| grid.csv | 9718 | eb5a98816824f66d439c46f5f1b7e520095d57e357fdd5d69ab244bcb4fd015e |
| dev_metrics.json | 7184 | 20fc7882d6ec0a89717ee27344276758da92ffe298fcf79dee42aac3de066048 |
| requirements.txt | 82 | f2872d684d500097760266c5eb6598e21c65178b1afe15bf3443d4bc31f37c03 |
| v3_train.csv | 376949 | 28e00a827fff91c0f4be85485848beb654d13e3bc491883817ce1329b2340472 |
| v3_dev.csv | 42154 | d11c70d94483d20631c1f6e8b353bcb314cb49412bd890ac0e0edad724c00398 |
| extra_train.psv | 11243 | 7bcf691951f4559686e4b320200598add6bf4e0de19db036cd13c626b8e7c00d |
| extra_dev.psv | 3075 | 1d932eb6741545fa328223eb2ed6053d55ffbb3b0b178d14954250e586a4d1d7 |
| predictions_dev.csv | 59786 | 1ccdc1d9e0a01f4ad3bad28fbbc67d0ae4792d4b836759cc9f242d57b01d9283 |

Parsing bytes via Python csv.DictReader and collections.Counter (no text printed):
- fit 4089: clarify 1378, expense 1356, purchase 1355. 487 unique historical group IDs. dev 466: clarify 156, expense 155, purchase 155; 177 historical group IDs. Group overlap 0, raw exact text overlap 0. Calling only base.normalized from current inherited V4 code: normalized unique fit 4089/dev466; cross overlap 0. Historical group ≠ proof of semantically independent families.
- 11 source tags: core1030, extra720, v3_thing720, repo500, v1add384, v3_food378, ID_student99, ID_worker99, v3_drink75, v3_service60, v3_general24. 198 ID rows weight3, total effective weight4485, not new unique examples. The archived script reads V3 3891 + ID 198 (33 student and 33 worker groups ×3) for fit; dev 406 + ID 60 (10 student and 10 worker groups ×3). In-memory replay of *serialization only* using extra() semantics, csv.DictWriter with newline="" and exact field order produced byte-identical fit and dev, same hashes. No replacement dataset was created. Label assignment for extra rows is by ordered position (purchase,expense,clarify) within a triplet; semantic truth/human verification not established.
- V4 historical class order = (clarify, expense, purchase). New evaluator explicit canonical order = (purchase, expense, clarify). Do not copy confusion matrix without reordering axes.
- Archived predictions_dev rows match development.csv identity, group, label, text in order 466/466. Candidate confusion (historic order): [[143,0,13],[13,140,2],[10,0,145]]. Correct 428/466, macro-F1=.919329, 0/311 false expense, expense recall140/155=.903226. Before guard 3/311 false expense; same 428 correct. These are historical tuning/development results, not held-out performance. Archived source and prediction agreement do not prove today retraining reproduces weights; no training before G1.

## Selection protocol (verified original source)

`train.py`: DictVectorizer and sublinear TfidfTransformer per five blocks, train-only document-count threshold≥2, default L2 normalization and smoothed IDF; per-block coefficients incorporate scale at export. LogisticRegression C 2 or 6, max_iter500, tol1e-5, random_state1216, weighted ID samples. Solver is not explicit, default of recorded sklearn 1.8.0 (lbfgs); Python3.12.16, NumPy2.3.5, SciPy1.17.0. Threads set1. The 120 configurations are **six actual LR fits** (3 scale vectors ×2 C) ×20 threshold pairs (expense .55/.65/.72/.80/.85 × purchase .4/.5/.6/.7). CSV has 120 unique combinations, all eligible. Selection eligibility: maximum false-expense rate of legacy/student/worker ≤.05 and minimum expense recall≥.70; score = .50×legacy macro-F1 + .25×(student+worker macro-F1) − .55×max FPR − .15×max(0,.75−min recall), rounded 8 decimals; then lower worst FPR, higher minimum recall. Unique highest eligible logged score .953768; selected scales .70/.95/1.30/1.05/1.15, C2, expense .55, purchase .70. Recomputed selected score from archived subgroup metrics: .50×.907536 + .25×(1+1) = .953768, worst FPR0 and minimum expense recall .888889. Grid only logs overall confusion proxies, not all subgroup values for each of 120; unique highest objective means logged order is unambiguous, not independent rerun of fitting.

## Provenance limits (T3)
- Git history `git log --format='%H %ad %s' --date=iso-strict --diff-filter=A -- <path>`: research/intent-examples.csv added e0adce5dcb9bd45682e320c8c9f20c9eba56d035 2026-12-06 11:32:02+07; antive/ai/ml/antive_intent/signals.py added 99475c536bf14807414f0ff8d77a9764028178b9 2026-12-19 16:02:01+07. Thus old150 test file publicly existed before first commit of signals.py. Actual original writing time, author access or whether regex explicitly tuned to these examples: **TIDAK DIKETAHUI**. Treat all old test sets as development/regression; no independent performance claim.
- Exact author/LLM, prompt, independent labeler, rationale for 3 vectors and ×3 ID weight, creation of blind72 by same/different LLM, and historical semantic near-duplicate review: **TIDAK DIKETAHUI** from reviewed script/grid. Source tags and ordered label generation do not settle these questions.
- No fit run, no re-ranking based on locked set, no raw text in report; all verification limited to committed synthetic archive and actual archived selection metadata.
