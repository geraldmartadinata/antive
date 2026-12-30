# A1 handoff — locked aggregate archive complete

- Exact owner-provided aggregate archived: `research/v5/results/locked/hasil-uji-terkunci-agregat.json` (69,661 bytes; SHA-256 `2c855d43bd6a7ee7a5dd86aa0e07482484c51ee1270e162d1122becb769e1bcb`). Verification metadata in `ARCHIVE_VERIFICATION.json` beside it.
- Candidate `a8e31058d46e6037a48500130e80051fa8a37393`; production V4 `65cabdb553c9c162741453dcf3ae2f29c1e6fa25`; 64 aggregate artifact identities match frozen manifest and Git tree sizes. SHA-256 manifest/evaluator matched independently.
- V4 HTTP macro-F1 .681833, V5 L2 .625542; false-expense 3/80 vs 2/80. Release rejected; retain V4. The 120-row locked input remains owner-held and has now been consumed. No raw locked rows were accessed or published. No further fit, thresholds, model edits, merge or deploy.
- A1 done; coordinator merges only `research/v5/results/locked/*` into ml-v5 (keep centralized HANDOFF). Verify by fetching both aggregate archive and verification record at this branch HEAD.
