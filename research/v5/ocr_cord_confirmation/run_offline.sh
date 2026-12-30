#!/usr/bin/env bash
set -euo pipefail
# Explicit fresh task-local HOME, absolute interpreter and shell-sanitized env.
private_home=$1; shift
test -d "$private_home"
test "$#" -gt 0
case "$1" in /*) ;; *) echo "Absolute interpreter required" >&2; exit 4;; esac
exec unshare --user --map-root-user --net -- env -i "HOME=$private_home" PATH=/usr/bin:/bin LANG=C.UTF-8 LC_ALL=C.UTF-8 ORT_DISABLE_TELEMETRY=1 PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 bash -c '
  set -euo pipefail
  test "$(awk "NR>1{n++} END{print n+0}" /proc/net/route)" = 0
  test "$(awk -F: '"'"'NR>2{gsub(/ /,"",$1); if($1 != "lo") n++} END{print n+0}'"'"' /proc/net/dev)" = 0
  test "$(awk '"'"'$NF != "lo"{n++} END{print n+0}'"'"' /proc/net/ipv6_route)" = 0
  test -d /proc/$$/fd
  for fd in /proc/$$/fd/*; do
    link=$(readlink "$fd") || { echo "Unable to verify inherited descriptor" >&2; exit 4; }
    case "$link" in socket:*) echo "Unexpected inherited socket descriptor" >&2; exit 4;; esac
  done
  test "$ORT_DISABLE_TELEMETRY" = 1
  exec "$@"
' bash "$@"
