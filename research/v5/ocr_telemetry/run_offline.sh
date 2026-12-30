#!/bin/bash
# Portable equivalent of the executed no-egress launch; choose a private
# synthetic-test work directory and exact pinned Python environment.
set -euo pipefail
: "${ANTIVE_PYTHON:?Set to absolute Python executable with the pinned OCR dependencies}"
: "${ANTIVE_REPO:?Set to clean production-patch checkout}"
: "${ANTIVE_BENCH:?Set to fictional benchmark source directory}"
: "${ANTIVE_WORK:?Set to a private temporary test directory}"
: "${ANTIVE_TELEMETRY_CPUS:?Set to one or two allowed CPU IDs (e.g. 7,8)}"
HERE="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$ANTIVE_WORK/home"
exec unshare --user --map-root-user --net -- env -i \
  PATH="$(dirname "$ANTIVE_PYTHON"):/usr/bin:/bin" HOME="$ANTIVE_WORK/home" \
  PYTHONPATH="$ANTIVE_REPO:$ANTIVE_BENCH" ANTIVE_DB=:memory: \
  ORT_DISABLE_TELEMETRY=1 PYTHONDONTWRITEBYTECODE=1 \
  OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
  ANTIVE_TELEMETRY_CPUS="$ANTIVE_TELEMETRY_CPUS" \
  "$ANTIVE_PYTHON" -B "$HERE/offline_gate.py" "$@"
