# AMENDMENT 1 — CORD OCR privacy-only replacement baseline

**Owner-authorized one-time replacement run, 2026-12-30.** Original preregistration remains frozen at commit 9f11a6b73c076a5101cb62a4d546292526d36e82, protocol SHA256 6fc56d563382f5b1cd43c526c18b64d2b32428daba933ef439d11ade8389df5d, exact main 176eb5332d204e23765d06d79ebf6f3573d43a84. Protocol, scoring, eligibility labels, transforms, conditions, packages/weights, app parser and acceptance gates are unchanged. The earlier proposed incomplete-run/pooled-mask aggregator is NOT adopted or included in this amendment.

## Interruption record

- Last completed journal write timestamp 2026-12-30 22:06:20.826840555 WIB (+07:00).
- Last started journal write timestamp 2026-12-30 22:06:21.634839232 WIB (+07:00); these are exact durable timestamps, not a claimed tool-rejection timestamp (not supplied).
- Auto-review stopped the process for an unnecessary native Microsoft telemetry connection with unspecified payload. The process is stopped; no evidence confirms any receipt content was sent, and no raw payload is available.
- At stop: 14 started units, 13 completed outcomes, 1 in-flight unknown. Verified unchanged counts at 22:10:39 WIB. **No partial metric, accuracy, per-condition count of correct/wrong, or individual gold/prediction was read. Only journal file line counts and timestamps observed.** Old baseline folder retained unchanged.
- Owner explicitly authorized one clean full baseline run replacing interrupted baseline after privacy-only correction; no resume of old run. The prior draft operational addendum was superseded before any further CORD inference. No partial score is used to change the protocol or select a model.

## Sole operational change

ONNX Runtime v1.32.0 upstream exact documentation https://github.com/microsoft/onnxruntime/blob/v1.32.0/docs/Privacy.md lines 195–200: ORT_DISABLE_TELEMETRY=1 set before ORT initializes disables 1DS uploader/events/identifier for that process. Installed native library contains the flag. API event suppression alone is insufficient for initialization. Set and assert ORT_DISABLE_TELEMETRY=1 before Python starts; keep original Python socket-block guard. Execute under unprivileged user+network namespace; assert only loopback, zero IPv4 routes, IPv6 only loopback, and no inherited socket descriptors before Python. No external network inference or other workaround. If isolation or opt-out fails, stop.

Synthetic-only actual local Antive API smoke with privacy mitigation previously passed exact Rp12.345 HTTP200, same app/package/ONNX hashes. Namespace loopback/zero route proof; syscall trace unavailable (ptrace permission), no packet-capture claim. Final wrapper validated before test. Runtime environment pins and model files unchanged.

## One replacement test, exact parity, stop rules

Keep interrupted original private folder unchanged. Use a **new and empty** private results root, separate from original. Execute the exact frozen evaluator, exact official test bytes, full 100 receipts ×5 conditions, once. If that replacement is interrupted, STOP and report; no resume, self retry, replacement or score-driven adaptation. Same one-shot stop rule for later final frozen candidate. No tuning after test. No test result disclosed to dev; only release dev gate after complete replacement and parity checks.

After complete replacement (500 outcomes), compare every one of the original 13 completed units by matching opaque ID+condition; require identical image_sha256, pred, status, error_kind. Report N/N exact parity and difference count only, not raw old results. Do not compare or impute the unknown original in-flight unit; it is not an original completed outcome. If any of 13 differ, STOP, no selecting candidate. Only if full replacement completed and all old completed results exactly match may it serve as full baseline. Then report per-condition eligible/correct/empty/wrong, Wilson95, exclusion reasons/errors, pooled receipt-cluster CI, and parity. Original acceptance criteria unchanged; paired CI crossing zero means better performance not established.

No test data, images, OCR text or private rows published here. No push/deploy to main.
