"""Check that the loss-curve inputs are genuine recorded histories of the selected runs.

Compares results/neural_epochs.csv with the 48 per-fit epoch files of the primary run, and each
selected network's best_epoch / checkpoint flags with its own history (strict-best rule) and with
units/*.json. Usage: python scripts/verify_loss_curves.py RESULTS_DIR [RUN_RESULTS_DIR]
"""
import csv
import json
import sys
from pathlib import Path

out = Path(sys.argv[1])
run_root = Path(sys.argv[2] if len(sys.argv) > 2 else out)
run_dir = run_root / json.loads((run_root / "manifest.json").read_text())["run_directory"]
rows = list(csv.DictReader(open(out / "neural_epochs.csv", newline="")))
files = sorted((run_dir / "epochs").glob("*.csv"))
problems = []
if len(files) != 48:
    problems.append(f"expected 48 epoch files, found {len(files)}")
from_files = []
for f in files:
    from_files += list(csv.DictReader(open(f, newline="")))
key = lambda r: (int(r["fold"]), r["candidate_id"], int(r["epoch"]))  # noqa: E731
if sorted(from_files, key=key) != sorted(rows, key=key):
    problems.append("neural_epochs.csv differs from the per-fit epoch files")
selection = [r for r in csv.DictReader(open(out / "selection.csv")) if r["selected"] == "True"
             and r["family"] in ("cnn", "lstm")]
if len(selection) != 16:
    problems.append(f"expected 16 selected networks, found {len(selection)}")
for s in selection:
    fold, cand = int(s["fold"]), s["candidate_id"]
    unit = json.loads((run_dir / "units" / f"fold{fold}_{s['family']}.json").read_text())
    if unit["selected"] != cand:
        problems.append(f"fold {fold} {s['family']}: unit selected {unit['selected']} != {cand}")
    h = sorted((r for r in rows if int(r["fold"]) == fold and r["candidate_id"] == cand),
               key=lambda r: int(r["epoch"]))
    best, best_epoch = -1.0, None
    for r in h:  # strict improvement keeps the earlier epoch on ties
        if float(r["validation_macro_f1"]) > best:
            best, best_epoch = float(r["validation_macro_f1"]), int(r["epoch"])
    if best_epoch != int(s["best_epoch"]):
        problems.append(f"fold {fold} {cand}: best_epoch {s['best_epoch']} vs recomputed {best_epoch}")
    saved = [int(r["epoch"]) for r in h if r["checkpoint_saved"] == "True"]
    if not saved or saved[-1] != best_epoch:
        problems.append(f"fold {fold} {cand}: last saved checkpoint epoch != best epoch")
print("PASS: curves trace to 48 recorded histories and 16 selected runs" if not problems
      else "FAIL:\n" + "\n".join(problems))
sys.exit(1 if problems else 0)
