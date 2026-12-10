#!/usr/bin/env bash
# Build two upload-ready Overleaf projects from COMMITTED files: report and slides (self-contained).
# Usage: scripts/make_overleaf_packages.sh [commit] [outdir]   (default: HEAD, ~/backups/wearsense/share)
set -euo pipefail
cd "$(dirname "$0")/.."
REF=${1:-HEAD}; OUT=${2:-$HOME/backups/wearsense/share}; mkdir -p "$OUT"
SHA=$(git rev-parse --short "$REF"); T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
git archive "$REF" report slides | tar -x -C "$T"
# report package: report.tex + tables/ + figures/
( cd "$T/report" && zip -qr "$OUT/wearsense-overleaf-report-$SHA.zip" report.tex tables figures )
# slides package: figures copied beside slides.tex, graphicspath adjusted
mkdir -p "$T/s/figures"; cp "$T/report/figures/"*.png "$T/s/figures/"
sed 's#\\graphicspath{{../report/figures/}}#\\graphicspath{{figures/}}#' "$T/slides/slides.tex" > "$T/s/slides.tex"
( cd "$T/s" && zip -qr "$OUT/wearsense-overleaf-slides-$SHA.zip" slides.tex figures )
for f in "$OUT"/wearsense-overleaf-*-"$SHA".zip; do unzip -tq "$f" >/dev/null && sha256sum "$f"; done
