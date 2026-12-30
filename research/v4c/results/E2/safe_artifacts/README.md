# E2 approved safe model archives

Exact E2 runtime: `54e859d00b50c17bf3c1fb4080e44d210374e05e`; signals SHA `e20224e5b061e2d0b073bd0cb43b906ddd92dd1441b452970a2e192effe19715`. Protocol and fitting data, group plan, feature scales, C and thresholds identical E1. Only preregistered colloquial feature cues changed. No validation-based tuning.

All six deterministic ZIPs each contain exact portable model JSON, exact background JSON and original training manifest JSON. Files <50MB. Independent A6 privacy/artifact audit 126/126 checks, 215,971 vocabulary keys, no recognized PII/credential patterns. Pattern matching is not proof of absence of every possible sensitive value.

Restore exact artifacts to a separate directory:

    python -m research.v4c.src.restore_safe_checkpoint \
      --directory research/v4c/results/E2/safe_artifacts \
      --output /tmp/antive-v4c-e2-restored

Verified six restores and six cached replays exit0, SHA and member sizes exact.

**Scope:** model + background + manifest; private OOF predictions.csv files deliberately omitted from fold ZIPs. Their hash and size remain in original training manifest, which is not a promise of full private checkpoint restoration. A clean refit under pinned runner/protocol/data/runtime reconstructs original fold; owner-private encrypted backup retains full checkpoint. No human_val results or raw human input included.

Model preservation does not imply release. Final validation and model selection are separate.
