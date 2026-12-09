#!/usr/bin/env bash
# Build the code-and-results ZIP from COMMITTED files only (nothing untracked, no secrets, no raw data).
# Usage: scripts/make_submission_zip.sh [commit] [outdir]   (default: HEAD, ~/backups/wearsense/share)
set -euo pipefail
cd "$(dirname "$0")/.."
REF=${1:-HEAD}; OUT=${2:-$HOME/backups/wearsense/share}; mkdir -p "$OUT"
SHA=$(git rev-parse --short "$REF")
ZIP="$OUT/wearsense-code-and-results-$SHA.zip"
git archive --format=zip --prefix=wearsense/ -o "$ZIP" "$REF"
unzip -tq "$ZIP" >/dev/null && sha256sum "$ZIP" | tee "$ZIP.sha256"
echo "files: $(unzip -Z1 "$ZIP" | wc -l), size: $(du -h "$ZIP" | cut -f1); raw PAMAP2 data and model files are NOT included"
