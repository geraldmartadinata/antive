# Production ONNX Runtime telemetry default (archived patch only)

Target exact production source: main 176eb5332d204e23765d06d79ebf6f3573d43a84 (merge PR #8). This is a separate proposed production patch, **not** applied to the CORD experiment runtime, a remote branch, PR, deployment, or main. Do not merge/deploy until the owner confirms production is on that exact baseline and approves this change.

## Minimal code and import paths

Only the application source file antive/ocr.py changes: add stdlib os import and set ORT_DISABLE_TELEMETRY to the default "1" before the lazy OCR dependency import. No parser rules, weights, OCR model, recognition thresholds, dependency versions, geometry, or application behavior changed. An already explicit environment setting is preserved by setdefault; for production the owner should ensure the deployment variable is absent or explicitly 1.

The source inventory at the exact base has one OCR/ONNX import site:
antive/ocr.py:_reader(): lazy from rapidocr import RapidOCR. No other direct ONNX Runtime import exists in the application source. All available entry paths converge here:

- app.py (Vercel) -> backend.app -> backend.receipts -> antive.ocr
- backend/main.py (standalone API) -> backend.app -> backend.receipts -> antive.ocr
- antive/ai/local.py (local same-origin launcher) -> backend.app -> backend.receipts -> antive.ocr
- direct antive.ocr import -> _reader / read_receipt.

Upstream ONNX Runtime 1.32.0 [privacy documentation](https://github.com/microsoft/onnxruntime/blob/v1.32.0/docs/Privacy.md#disabling-telemetry) describes the pre-initialization variable as the process-lifetime 1DS telemetry opt-out. This patch verifies the setting before the actual dependency imports; it does not itself demonstrate a deployed host's configuration or telemetry behavior.

## Archive and acceptance

production_telemetry.patch contains the minimal application patch plus a new
tests/test_ocr_telemetry.py. The latter is also saved independently here for
review. From a clean detached checkout at exact base:

    git apply --check <archive>/production_telemetry.patch
    git apply <archive>/production_telemetry.patch

No remote ref changes are part of this archive. Actual test order uses
fresh subprocesses with the environment variable initially absent and a meta
path observer before the real RapidOCR and ONNX Runtime import. RapidOCR
3.10.1 lazily initializes ONNX models only on the first image read; a
constructor-only probe did not reach ONNX and was replaced by a stronger
synthetic PNG test. Direct OCR plus all three HTTP launchers exercise the
actual dependency path, require both imports to see the default value 1, and
require HTTP consent/no-store where applicable. An explicit setting is tested
to be preserved rather than overwritten. No real receipts or CORD examples
are used.

## Exact fictional 280-image comparison

Prior synthetic fixture source: commit
6f01b7cc611e564c0064b6a7cf629c8bd0623781, research/v5/ocr/generate.py,
evaluate.py and results/{fixture_manifest.json,checkpoint.jsonl,summary.json}.
Regenerated all 280 PNGs from the same 40 fictional originals x 7 angles with
the same fonts/Pillow and verified the manifest byte-for-byte. Expected
manifest SHA-256 c5432f920138d77ccc9565b747128d0c35d7e13ed7a4bbb762f97d7cf6f3a9d6;
original checkpoint SHA-256 e08488d54f9222923e8b4a84eed01b9eb6dd676307ecad134057275661ec5013.
Use the exact same RapidOCR 3.10.1, ONNX Runtime 1.32.0, Pillow 12.3.0,
NumPy 2.6.0, model SHA-256s and 2 intra-op threads (inter-op 1) as M4.

The replay used OS-level unshare --user --map-root-user --net and fail-closed
procfs checks: loopback alone, no usable IPv4 or IPv6 routes (two kernel
IPv6 reject placeholders), no inherited socket FDs. ORT opt-out set in the
shell environment before the Python process. CPU affinity 7,8, OMP2,
OpenBLAS1, MKL1. A dedicated HOME isolates any local runtime side effects.
offline_gate.py is the exact executed namespace gate. run_offline.sh is its
portable launcher with explicit checkout, benchmark, Python, CPU and work-dir
arguments via environment variables; the executed restricted launcher SHA is
preserved in the evidence metadata rather than hard-coded sandbox paths. No network-dependent fallback was
used. Tested local environment only, not hosted Vercel.

compare_original.py verifies every stable saved field per synthetic fixture:
identity, angle, PNG SHA, gold total, angle estimate, line count, pre/post
geometry prices, and pre/post statuses. Only measured OCR latency is removed
from the per-image equality comparison; the intentionally changed source
SHA is checked separately in the header. The archived M4 checkpoint did not
contain full text, item names or bounding arrays, so no claim is made about
unrecorded fields. This is a deterministic synthetic regression, not real
receipt accuracy or a production performance benchmark.

All evidence remains archival. No CORD data access, real receipt inference,
training, PR, merge, or deploy.

## Executed result (PASS)

- Production source SHA-256 changed only by the four inserted telemetry lines; reversing them reproduces the exact original OCR source.
- Fresh detached patch application and source/test byte equality: PASS. Patch SHA-256 c7870de6a37f9eb658fec4434baf2278031fffd4ae4c15259737271891faaa8c.
- 3 telemetry tests pass, including four actual direct/HTTP fresh-process dependency paths. Existing base Python 110 unique tests: 109 pass, 1 optional XGBoost artifact skipped after separately rerunning 3 Node-path-only skips. Combined 112 pass / 1 skip across 113 unique Python tests; Node 22/22 pass.
- Actual synthetic replay and comparison both exit 0: **280/280 exact stable checkpoint rows**, zero mismatches, 280/280 correct deskew totals. Canonical stable SHA-256 for both prior and replay: 8bd397e32c9e4f4b33f0b15a4fc8ecb9cac8590ef9cfdd6b738de735bfee1ee3. Only elapsed OCR timing excluded; unrecorded fields not claimed identical.
- Evidence, proof logs, synthetic replay checkpoint, and SHA256SUMS included. No hosted verification: archive only.
