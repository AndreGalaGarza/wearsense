#!/usr/bin/env bash
# Build the Canvas code-and-data ZIP: COMMITTED files + the 8 raw PAMAP2 files actually used + selected models.
# Instructor rule (planning/ASSIGNMENT_INSTRUCTIONS.md): "compressed ZIP folder of any code and data that you used";
# individual files > 1 GB are excluded (none here: largest raw file is 207 MB). PAMAP2 is CC BY 4.0 (attribution in README/report).
# Model weights are NOT an instructor requirement; the 24 selected models of the primary run are included for
# reproducibility of the post-hoc analyses (hashes in results/manifest.json). Disable with WITH_MODELS=0.
# Usage: scripts/make_submission_zip.sh [commit] [outdir] [data_root] [run_models_dir]
set -euo pipefail
cd "$(dirname "$0")/.."
REF=${1:-HEAD}; OUT=${2:-$HOME/backups/wearsense/share}; DATA=${3:-data/PAMAP2_Dataset}
MODELS=${4:-$HOME/projects/wearsense-run/results/primary/ff1a7a24e9cd4f56/models}
mkdir -p "$OUT"; SHA=$(git rev-parse --short "$REF")
ZIP="$OUT/wearsense-code-and-results-$SHA.zip"; rm -f "$ZIP"
git archive --format=zip --prefix=wearsense/ -o "$ZIP" "$REF"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT; mkdir -p "$T/wearsense/data/PAMAP2_Dataset/Protocol"
# raw files used (101-108): verify size and SHA-256 against the committed source manifest, then add
while IFS=, read -r rt sid rel size sha doi; do
  [ "$rt" = source ] || continue
  case "$sid" in 101|102|103|104|105|106|107|108) ;; *) continue;; esac
  f="$DATA/$rel"; [ "$(stat -c %s "$f")" = "$size" ] && [ "$(sha256sum "$f" | cut -d' ' -f1)" = "$sha" ] \
    || { echo "hash/size mismatch: $f" >&2; exit 1; }
  [ "$size" -lt 1073741824 ] || { echo "file >1 GB excluded: $f" >&2; continue; }
  ln -s "$(realpath "$f")" "$T/wearsense/data/PAMAP2_Dataset/$rel"
done < results/data_audit/source_manifest.csv
for d in readme.pdf DataCollectionProtocol.pdf DescriptionOfActivities.pdf PerformedActivitiesSummary.pdf subjectInformation.pdf; do
  [ -f "$DATA/$d" ] && ln -s "$(realpath "$DATA/$d")" "$T/wearsense/data/PAMAP2_Dataset/$d"; done
if [ "${WITH_MODELS:-1}" = 1 ] && [ -d "$MODELS" ]; then
  mkdir -p "$T/wearsense/results/primary/ff1a7a24e9cd4f56/models"
  python3 - "$MODELS" "$T/wearsense/results/primary/ff1a7a24e9cd4f56/models" <<'PY'
import json, os, sys
src, dst = sys.argv[1:]
for m in json.load(open("results/manifest.json"))["models"]:
    name = os.path.basename(m["model_path"])
    for n in (name, name.rsplit(".", 1)[0] + ".json"):
        if os.path.exists(f"{src}/{n}"): os.symlink(os.path.realpath(f"{src}/{n}"), f"{dst}/{n}")
PY
fi
( cd "$T" && zip -qr -g "$ZIP" wearsense )   # symlinks are followed: file contents are stored
unzip -tq "$ZIP" >/dev/null && sha256sum "$ZIP" | tee "$ZIP.sha256"
echo "files: $(unzip -Z1 "$ZIP" | wc -l), size: $(du -h "$ZIP" | cut -f1); largest entry: $(unzip -Zl "$ZIP" | sort -k4 -n -r | head -1 | awk '{print $4, $NF}')"
