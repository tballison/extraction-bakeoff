#!/bin/bash
# tika-eval Compare of two extract sets; writes <name>.mv.db, reports-<name>/ and <name>.log here.
# Usage: EVAL_CP=<tika-eval-app jar>[:<h2 jar>] compare.sh <name> <extractsA> <extractsB> [-n threads] [Compare args]
# Crash ledgers are read from <extracts>/.run-info/. JAVA_OPTS sets the heap.
set -uo pipefail
: "${EVAL_CP:?set EVAL_CP to the tika-eval-app jar}"
[ $# -ge 3 ] || { sed -n '2,4p' "$0" >&2; exit 2; }
NAME=$1; A=$2; B=$3; shift 3
[ -e "$NAME.mv.db" ] && { echo "$NAME.mv.db exists; refusing to overwrite" >&2; exit 1; }
N=10; ARGS=()
while [ $# -gt 0 ]; do
  case "$1" in
    -n) N=$2; shift 2 ;;
    *) ARGS+=("$1"); shift ;;
  esac
done
java ${JAVA_OPTS:-} -cp "$EVAL_CP" org.apache.tika.eval.app.TikaEvalCLI Compare \
  -a "$A" -b "$B" -d "$NAME" -n "$N" -r -rd "reports-$NAME" -z "${ARGS[@]}" > "$NAME.log" 2>&1
