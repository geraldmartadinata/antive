# A1 handoff — all model card technical evidence complete

- Both proposed architectures (L1 and sole L2 fallback) REJECTED FOR RELEASE (actual HTTP FE regression). No further training/tuning, V4 active.
- MODEL_CARD_V5_DRAFT.md (L1), MODEL_CARD_V5_L2_DRAFT.md (L2) include exact final model/refit/calibration/actual HTTP negative findings, local operational evidence including p95 and outliers, no production or locked claims.
- L2 A5 operational pass: 660/660 SHAP, 252555 B, CPU predictor p95 24.875754ms, local ASGI p95 88.531485ms. Not Vercel. Research-only freeze solely coordinator.
- A1 finished. Root integrates, retains HANDOFF coordination. No locked, main, deployment.