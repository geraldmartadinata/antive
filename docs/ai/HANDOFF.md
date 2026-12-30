# A1 handoff — post-G1, fold 1 complete
- G1 gate 710dc60a674f278e93ad538f01f9c7760bdea774; corpus dd23e638b6809d978b5cfb85a00129f8fd1bc29ce54024a8da05f806c894e878; protocol 49bc19df663d31f14738c924ff1f8a68e33d4f8742e1a3c245e8d828409c9aa5.
- Done B0/B1/B2/L1 fold1 exit0; results `research/v5/results/oof/FOLD_STATUS.md`, archives+manifest in checkpoints. Raw stage, not HTTP/calibrated. A3 reads exact restored paths and calibrates inner OOF only; A5 HTTP; A2 L2/L3.
- Restore all via shared helper `python -B -m research.v5.src.ablation_checkpoint --root research/v5/results/oof restore-all`; verify manifests and complete hashes. Continue fold2…5 with command in TRAINING_DESIGN adjusting --outer-fold and frozen --baseline-root at 65cabdb. Source integration 4f06a43 unchanged.
- No locked data, no main writes, no final candidate selection yet.
