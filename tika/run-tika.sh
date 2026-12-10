#!/bin/bash
# Tika batch over a file list, markdown output, one gzipped RMETA JSON per file.
# Usage: DOCS=<corpus root> TIKA_APP=<tika-app jar> run-tika.sh <file-list> <out-dir>
# TIKA_CFG overrides the config; TIKA_N the number of forked parsers (default 8).
set -u
: "${DOCS:?set DOCS to the corpus root}" "${TIKA_APP:?set TIKA_APP to the tika-app jar}"
HERE=$(dirname "$(realpath "$0")")
LIST=$(realpath "$1"); OUT=$2; CFG=$(realpath "${TIKA_CFG:-$HERE/tika-config.json}")
[ -e "$OUT" ] && { echo "$OUT exists; refusing to overwrite" >&2; exit 1; }
mkdir -p "$OUT/.run-info"; OUT=$(realpath "$OUT")
export TIKA_EXTRACTS="$OUT"  # read by the crash reporter in tika-config.json
date +%s > "$OUT/.run-info/start"
nice java -jar "$TIKA_APP" --handler m -n "${TIKA_N:-8}" -c "$CFG" -i "$DOCS" -o "$OUT" --fileList "$LIST"
date +%s > "$OUT/.run-info/end"
