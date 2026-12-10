#!/bin/bash
# Docling over a file list via docling_extract.py.
# Usage: DOCS=<corpus root> run-docling.sh <file-list> <out-dir> [extra docling_extract.py args]
# VENV (default ./venv) must hold docling (see pip-freeze.txt) and the ffmpeg Whisper needs.
set -u
: "${DOCS:?set DOCS to the corpus root}"
HERE=$(dirname "$(realpath "$0")")
VENV=$(realpath "${VENV:-$HERE/venv}")
LIST=$1; OUT=$2; shift 2
[ -e "$OUT" ] && { echo "$OUT exists; refusing to overwrite" >&2; exit 1; }
mkdir -p "$OUT/.run-info"
export PATH=$VENV/bin:$PATH
date +%s > "$OUT/.run-info/start"
nice "$VENV/bin/python" -I "$HERE/docling_extract.py" --input-root "$DOCS" --file-list "$LIST" \
  --output-root "$OUT" --sidecar-root "$OUT-sidecars" --workers 4 --threads-per-worker 4 \
  --timeout 600 --max-rss-mb 6000 --log "$OUT/.run-info/docling-run.csv" "$@"
date +%s > "$OUT/.run-info/end"
