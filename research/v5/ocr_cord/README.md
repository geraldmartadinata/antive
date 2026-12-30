# CORD OCR evaluator

See PROTOCOL.md; freeze commit before test. Use a Python 3.12.16 isolated env with requirements.txt. Baseline app files must exactly match 176eb533. Source audit includes A2 validation schema (no test).

From protocol checkout, after local commit:

    PROTOCOL_COMMIT=$(git rev-parse HEAD)
    PROTOCOL_SHA=$(sha256sum research/v5/ocr_cord/PROTOCOL.md | cut -d' ' -f1)
    export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1

    python -m unittest research.v5.ocr_cord.test_protocol
    python -m research.v5.ocr_cord.evaluate --role baseline --runtime-root "$PWD" \
      --runtime-commit "$PROTOCOL_COMMIT" --protocol-commit "$PROTOCOL_COMMIT" --protocol-sha "$PROTOCOL_SHA" --smoke-only

    python -m research.v5.ocr_cord.download --split test --private-directory /tmp/cord-sealed-test \
      --protocol-commit "$PROTOCOL_COMMIT" --protocol-sha "$PROTOCOL_SHA"

    python -m research.v5.ocr_cord.evaluate --role baseline --runtime-root "$PWD" \
      --runtime-commit "$PROTOCOL_COMMIT" --protocol-commit "$PROTOCOL_COMMIT" --protocol-sha "$PROTOCOL_SHA" \
      --data /tmp/cord-sealed-test/test-00000-of-00001-9c204eb3f4e11791.parquet --private-root /tmp/cord-private-results

    python -m research.v5.ocr_cord.summarize --baseline /tmp/cord-private-results/baseline \
      --output /tmp/cord-private-results/baseline_summary

Dev owner may use only common.gold_total and common.transform on validation split after A1 reports baseline complete; no test results/error analysis. Candidate run uses exact frozen candidate commit and checkout arguments, role candidate, same protocol/data/private-root; compare via summarize --candidate path. No second candidate test. Resume exact command for unfinished units only, never reopen test to tune.
