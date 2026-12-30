# E1 approved safe model archives

All six model checkpoints use the exact V4c E1 training recipe, V4fix runtime `c359c31559994da42b400b2b0e9afc6de024addc`, protocol SHA `42975a1329a0190bcad4f7f071547e06fcd2c6e0af8b93b80f6cae15a5005b12`. Each ZIP contains exact portable model JSON, exact background JSON, original training manifest JSON. All files under 50 MB. Vocabulary scan found no recognized PII/credential patterns; independent A6 126/126 checks passed across all six.

Restore exact files to a separate directory:

    python -m research.v4c.src.restore_safe_checkpoint \
      --directory research/v4c/results/E1/safe_artifacts \
      --output /tmp/antive-v4c-e1-restored

The command verifies archive SHA-256, exact 3 members and member SHA/bytes, checks training manifest identities, forbids overwrite of differing artifacts, and is idempotent. Tested six restores and six verified cached replays; exit 0.

**Scope:** model + background + manifest; private OOF `predictions.csv` are not in the fold archives. The unchanged training manifests retain the withheld prediction hash/size as provenance. A clean refit under the pinned runner/protocol/data/runtime reconstructs the full fold. The encrypted private archive retains the original full checkpoint for authorized recovery. Do not claim these public ZIPs restore private OOF rows. No human_val results or raw input inside ZIPs.

The E1 result was evaluated separately; preserving checkpoints does NOT imply release or model selection. V4 remains active.
