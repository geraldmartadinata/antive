# Secondary CORD browser preprocessor → API

See [AMENDMENT_2.md](AMENDMENT_2.md). This is a **post-hoc** secondary measurement, not the primary frozen gate. The browser receives exact transformed bytes from the frozen primary code; original JS controls actual consented upload. Score the same API draft.price, not an artificial user choice. No test until primary candidate frozen and explicit gate. If interrupted, stop without retry.

## Requirements and provenance

- Primary source exact commit `9f11a6b73c076a5101cb62a4d546292526d36e82`, primary protocol SHA `6fc56d563382f5b1cd43c526c18b64d2b32428daba933ef439d11ade8389df5d`.
- Exact baseline runtime checkout `176eb5332d204e23765d06d79ebf6f3573d43a84`, browser JS SHA `a212a8664926c826f49192ef7aad9221fcceafdaac158f0eb23ea0950c949280`. Offline wrapper from AMENDMENT 1 SHA `00419611aef68d196d6a2484c643aded4ea4177cdd7837a89a709c28f06837f2`.
- Browser exact official CfT Headless Shell 151.0.7922.34, Playwright1.62.0, browser executable and archive hashes in `browser_install_receipt.json`. Playwright CDN returned HTTP403; exact official Google release available, not a browser revision swap. Pin and verify executable. Browser can be installed before offline environment without receipt data.
- Python3.12.16 and primary runtime requirements with ONNX hashes; separate local browser package/install. Do not alter or copy private primary evaluation evidence. If using an already-verified primary venv read-only, append Playwright package path after venv import precedence (optional flag) and use separate local HOME/XDG_CACHE_HOME/TMPDIR.
- All actual OCR inference through verified A1 `run_offline.sh`, no direct launch/network fallback. Headless Chromium uses pipe transport inside user/network namespace; no server/listener. Actual synthetic origin requests are intercepted and fulfilled in process. No external egress.

## Execution order

In isolated source checkout containing the committed harness (descendant of frozen primary source, source files byte-pinned), set `H=full-harness-commit`, `S=source-checkout`, `R=baseline-main-checkout`, `B=exact-browser-executable`, `P=python3.12.16-with-exact-primary-pins`, `W=exact-A1-run_offline.sh`, `O=exclusive-private-output-root-outside-repo`, `V=pinned-validation-parquet`. Export private local HOME/cache/tmp first. The source repository must contain amendment remote commit fa7e99653a1344dbec1d771c38570fe87d19f59a for verification; optional `--playwright-package-root` points to Playwright1.62.0 if not installed inside primary venv. Use no symlink for browser or parquet.

```sh
cd "$S"
COMMON="--source-root $S --amendment $S/research/v5/ocr_cord_app_path/AMENDMENT_2.md --harness-commit $H --runtime-root $R --runtime-commit 176eb5332d204e23765d06d79ebf6f3573d43a84 --chromium $B --private-root $O"
bash "$W" "$P" -B -m research.v5.ocr_cord_app_path.evaluate_app --mode smoke $COMMON
# Only after smoke pass:
bash "$W" "$P" -B -m research.v5.ocr_cord_app_path.evaluate_app --mode validation $COMMON --data "$V"
"$P" -B -m research.v5.ocr_cord_app_path.summarize_app --baseline "$O/validation-baseline" --output "$O/validation-aggregate.json"
```

The fixed 20 validation receipts ×5 conditions are not full validation. None of the rows may be inspected for test tuning. To run final secondary test, require frozen primary parser candidate exact commit `K`, candidate source checkout `C`, test bytes `T`, explicit owner/coordinator authorization, complete smoke+validation provenance verified. Two one-shot runs, baseline and candidate, all official test receipts, using `--mode test --role baseline|candidate --test-authorized --frozen-candidate-root "$C" --frozen-candidate-commit "$K" --data "$T"` and source/harness/binary pins as above. For candidate, set `--runtime-root "$C" --runtime-commit "$K"`. No second run after an interruption, no self-retry, no arbitrary partial report. Compare only when both complete:
```sh
"$P" -B -m research.v5.ocr_cord_app_path.summarize_app --baseline "$O/test-baseline" --candidate "$O/test-candidate" --output "$O/test-aggregate.json"
```

Only aggregate report eligible for public handoff after review. No test per-receipt rows, upload hashes/IDs, image contents, original filenames or OCR text are public. Never use test labels/scores to alter parser, normalizer, browser or primary acceptance criteria.

