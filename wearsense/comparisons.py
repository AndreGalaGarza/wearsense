"""T31 (Member 2): descriptive model comparisons and top activity-pair confusions.

Reads only the T30 metric files (``pooled.csv``, ``by_subject.csv``,
``by_class.csv``, ``confusion_<model>_raw.csv``) and checks each against the
fingerprints in ``analysis_manifest.json``. Nothing is refitted, no raw data or
OOF row is read again, and no significance test is computed: windows are
clustered within only eight participants (SPEC 8.6, D22).

Writes into the same metrics folder (or ``--out-dir``):

- ``model_ranking.csv``: models sorted by **pooled** fixed-11 macro-F1 only (REQ-033);
- ``model_differences.csv``: RF-CNN, RF-LSTM, CNN-LSTM pooled differences,
  signed (first minus second) and absolute;
- ``paired_by_subject.csv``: the same eight held-out participants, score of each
  model, difference (first minus second) and win/loss/tie for the first model;
- ``paired_summary.csv``: wins, losses, ties and the range of differences per pair;
- ``top_confusions.csv``: per model the three largest unordered off-diagonal
  pairs ranked by ``CM[a,b] + CM[b,a]``, ties by ascending original activity IDs,
  with both directions and both supports (REQ-032);
- ``comparison_notes.md``: the facts above in words, plus a section where the
  students record hypotheses (not causes);
- ``comparisons_manifest.json``: input and output fingerprints.

Usage: ``python -m wearsense.comparisons --metrics-dir results/metrics [--out-dir DIR]``
"""

from __future__ import annotations  # allow modern type hints on Python 3.11

import argparse  # command-line options
import csv  # reading T30 tables and writing outputs
import hashlib  # SHA-256 fingerprints
import json  # manifests
import sys  # error messages to stderr
from datetime import datetime, timezone  # timestamp for the manifest
from itertools import combinations  # model pairs
from pathlib import Path  # file paths

PAIRS = [("rf", "cnn"), ("rf", "lstm"), ("cnn", "lstm")]  # fixed order and sign convention (PLAN T31)
METRICS = ["macro_f1_supported", "accuracy"]  # participant scores compared (REQ-027 columns)
TIE_TOLERANCE = 1e-12  # differences this small count as ties (floating-point noise only)
TOP_K = 3  # confusion pairs reported per model (REQ-032)


class ComparisonError(Exception):
    """The T30 inputs cannot be compared as they are (comparison refuses)."""


# ---------------------------------------------------------------- inputs

def sha256(path: Path) -> str:
    """SHA-256 fingerprint of a file."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()  # whole-file hash (files are small)


def read_csv(path: Path) -> list[dict[str, str]]:
    """All rows of a CSV file as dictionaries of strings."""
    with open(path, newline="", encoding="utf-8") as handle:  # open the table
        return list(csv.DictReader(handle))  # one dictionary per row


def load_inputs(metrics_dir: Path) -> dict:
    """Read the T30 tables after checking them against analysis_manifest.json."""
    folder = Path(metrics_dir)  # T30 output folder
    manifest_path = folder / "analysis_manifest.json"  # T30 provenance record
    if not manifest_path.is_file():  # T30 has not been run here
        raise ComparisonError(f"{manifest_path} not found; run the T30 analysis first")  # refuse
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))  # T30 record
    recorded = manifest.get("outputs_sha256", {})  # fingerprints T30 wrote
    models = ["rf", "cnn", "lstm"]  # fixed protocol order for every output (the manifest stores keys sorted)
    if sorted(manifest.get("counts", {})) != sorted(models):  # T30 must have scored exactly these
        raise ComparisonError(f"T30 scored models {sorted(manifest.get('counts', {}))}, expected rf, cnn and lstm")  # refuse
    needed = ["pooled.csv", "by_subject.csv", "by_class.csv"] + [f"confusion_{m}_raw.csv" for m in models]  # inputs used
    for name in needed:  # each input
        path = folder / name  # its location
        if not path.is_file():  # absent
            raise ComparisonError(f"{path} not found")  # refuse
        if sha256(path) != recorded.get(name):  # changed since T30 wrote it
            raise ComparisonError(f"{name} differs from the hash in analysis_manifest.json")  # refuse
    return {"models": models, "run_id": manifest.get("run_id"),  # identity
            "pooled": read_csv(folder / "pooled.csv"), "by_subject": read_csv(folder / "by_subject.csv"),  # scores
            "by_class": read_csv(folder / "by_class.csv"),  # supports and names
            "confusion": {m: read_csv(folder / f"confusion_{m}_raw.csv") for m in models},  # raw matrices
            "inputs_sha256": {**{n: recorded[n] for n in needed}, "analysis_manifest.json": sha256(manifest_path)}}  # provenance


# ---------------------------------------------------------------- comparisons

def _outcome(difference: float) -> str:
    """Win, loss or tie for the first model of a pair."""
    if abs(difference) <= TIE_TOLERANCE:  # equal up to rounding noise
        return "tie"  # neither higher
    return "win" if difference > 0 else "loss"  # sign of first minus second


def rank_models(pooled: list[dict[str, str]]) -> list[dict]:
    """Models sorted by pooled macro-F1, highest first; equal scores share a rank."""
    scores = sorted(((float(r["macro_f1_fixed11"]), float(r["accuracy"]), r["model"]) for r in pooled),  # (F1, acc, model)
                    key=lambda t: (-t[0], t[2]))  # highest F1 first; model name only orders the display of ties
    ranked = []  # result rows
    for i, (f1, acc, model) in enumerate(scores):  # in rank order
        rank = ranked[-1]["rank"] if ranked and abs(ranked[-1]["macro_f1_fixed11"] - f1) <= TIE_TOLERANCE else i + 1  # shared rank on ties
        ranked.append({"rank": rank, "model": model, "macro_f1_fixed11": f1, "accuracy": acc,  # scores
                       "note": "best observed under this protocol" if rank == 1 else ""})  # REQ-033 wording
    return ranked  # three rows


def pooled_differences(pooled: list[dict[str, str]]) -> list[dict]:
    """Signed (first minus second) and absolute pooled differences for the three pairs."""
    score = {r["model"]: (float(r["macro_f1_fixed11"]), float(r["accuracy"])) for r in pooled}  # model -> scores
    rows = []  # result rows
    for a, b in PAIRS:  # fixed pair order
        d_f1, d_acc = score[a][0] - score[b][0], score[a][1] - score[b][1]  # first minus second
        rows.append({"pair": f"{a}-{b}", "first": a, "second": b,  # identity
                     "macro_f1_first": score[a][0], "macro_f1_second": score[b][0],  # pooled F1s
                     "macro_f1_difference": d_f1, "macro_f1_abs_difference": abs(d_f1),  # REQ-033 differences
                     "accuracy_first": score[a][1], "accuracy_second": score[b][1],  # pooled accuracies
                     "accuracy_difference": d_acc, "accuracy_abs_difference": abs(d_acc)})  # differences
    return rows  # three rows


def paired_by_subject(by_subject: list[dict[str, str]], models: list[str]) -> tuple[list[dict], list[dict]]:
    """Per-participant paired differences on matched people, and a summary per pair and metric."""
    table = {}  # (model, subject) -> row
    for r in by_subject:  # each participant row
        key = (r["model"], int(r["subject_id"]))  # identity
        if key in table:  # the same person twice for one model
            raise ComparisonError(f"by_subject.csv: {key} appears twice")  # refuse
        table[key] = r  # keep it
    people = {m: {s: table[(m, s)]["fold"] for (mm, s) in table if mm == m} for m in models}  # model -> {subject: fold}
    reference = people[models[0]]  # first model's participants and folds
    for m in models[1:]:  # all models must cover the same people in the same folds
        if people[m] != reference:  # different set or fold assignment
            raise ComparisonError(f"{m} and {models[0]} were not evaluated on the same participants and folds")  # refuse
    rows, summary = [], []  # outputs
    for a, b in PAIRS:  # fixed pair order
        for metric in METRICS:  # supported macro-F1, then accuracy
            diffs = []  # this pair's differences
            for s in sorted(reference):  # same eight people, fixed order
                x, y = float(table[(a, s)][metric]), float(table[(b, s)][metric])  # both models' scores
                d = x - y  # first minus second
                diffs.append(d)  # keep it
                rows.append({"pair": f"{a}-{b}", "metric": metric, "subject_id": s, "fold": reference[s],  # identity
                             "score_first": x, "score_second": y, "difference": d, "outcome_first": _outcome(d)})  # comparison
            outcomes = [_outcome(d) for d in diffs]  # per-person outcomes
            ordered = sorted(diffs)  # for the median and range
            n = len(ordered)  # number of people (eight)
            median = (ordered[n // 2] + ordered[(n - 1) // 2]) / 2  # middle value (mean of the two middles when even)
            summary.append({"pair": f"{a}-{b}", "metric": metric, "n_participants": n,  # identity
                            "wins_first": outcomes.count("win"), "losses_first": outcomes.count("loss"),  # counts
                            "ties": outcomes.count("tie"), "median_difference": median,  # center
                            "min_difference": ordered[0], "max_difference": ordered[-1]})  # range
    return rows, summary  # 48 paired rows, 6 summaries


def top_confusions(confusion: list[dict[str, str]], model: str, k: int = TOP_K) -> list[dict]:
    """The k largest unordered off-diagonal pairs of one raw matrix.

    Rank by CM[a,b] + CM[b,a]; ties by ascending original activity IDs (lower ID
    first, then the other). Pairs with no errors are not confusions and are left out.
    """
    activity = [int(r["true_activity_id"]) for r in confusion]  # row order = class order
    name = [r["true_activity_name"] for r in confusion]  # activity names
    support = [int(r["row_total"]) for r in confusion]  # true windows per class
    matrix = [[int(r[f"pred_{a}"]) for a in activity] for r in confusion]  # CM[true][pred]
    errors = sum(matrix[i][j] for i in range(len(matrix)) for j in range(len(matrix)) if i != j)  # all off-diagonal counts
    candidates = []  # every unordered pair a < b (diagonal never included)
    for i, j in combinations(range(len(activity)), 2):  # i < j only
        lo, hi = (i, j) if activity[i] < activity[j] else (j, i)  # order the pair by original activity ID
        combined = matrix[lo][hi] + matrix[hi][lo]  # both directions
        if combined > 0:  # an actual confusion
            candidates.append((-combined, activity[lo], activity[hi], lo, hi))  # sort key and indices
    rows = []  # result rows
    for rank, (neg, _, _, lo, hi) in enumerate(sorted(candidates)[:k], start=1):  # largest first, ID tie-break
        rows.append({"model": model, "rank": rank,  # identity
                     "class_a": lo, "activity_a": activity[lo], "name_a": name[lo],  # lower original ID
                     "class_b": hi, "activity_b": activity[hi], "name_b": name[hi],  # higher original ID
                     "count_a_as_b": matrix[lo][hi], "count_b_as_a": matrix[hi][lo], "combined": -neg,  # directions and sum
                     "support_a": support[lo], "support_b": support[hi],  # true windows of each class
                     "rate_a_as_b": matrix[lo][hi] / support[lo] if support[lo] else 0.0,  # share of a's windows called b
                     "rate_b_as_a": matrix[hi][lo] / support[hi] if support[hi] else 0.0,  # share of b's windows called a
                     "share_of_model_errors": -neg / errors if errors else 0.0})  # share of all this model's errors
    return rows  # up to k rows


# ---------------------------------------------------------------- outputs

def _write(path: Path, rows: list[dict]) -> None:
    """Write dictionaries as CSV; floats keep full precision."""
    with open(path, "w", newline="", encoding="utf-8") as handle:  # overwrite the file
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")  # columns from the first row
        writer.writeheader()  # column names
        writer.writerows([{k: repr(v) if isinstance(v, float) else v for k, v in r.items()} for r in rows])  # data


def notes(ranking, differences, summary, confusions, run_id) -> str:
    """Neutral facts in words, generated from the tables; hypotheses left to the students."""
    lines = [f"# T31 comparison notes (run `{run_id}`)", "",  # title
             "Generated from the T30 metric files. Descriptive only: no significance test was run, because the "
             "windows are clustered within eight participants (SPEC 8.6, D22).", "",  # scope statement
             "## Ranking by pooled fixed-11 macro-F1", ""]  # section
    for r in ranking:  # each model
        lines.append(f"- Rank {r['rank']}: {r['model'].upper()}, macro-F1 {r['macro_f1_fixed11']:.4f}, "
                     f"accuracy {r['accuracy']:.4f}{' (' + r['note'] + ')' if r['note'] else ''}")  # one line
    lines += ["", "## Pooled differences (first minus second)", ""]  # section
    for d in differences:  # each pair
        lines.append(f"- {d['first'].upper()} - {d['second'].upper()}: macro-F1 {d['macro_f1_difference']:+.4f}, "
                     f"accuracy {d['accuracy_difference']:+.4f}")  # one line
    lines += ["", "## Same eight participants, paired", ""]  # section
    for s in summary:  # each pair and metric
        first, second = s["pair"].split("-")  # model names
        lines.append(f"- {first.upper()} vs {second.upper()} ({s['metric']}): {first.upper()} higher for "
                     f"{s['wins_first']} of {s['n_participants']}, lower for {s['losses_first']}, tied {s['ties']}; "
                     f"differences {s['min_difference']:+.4f} to {s['max_difference']:+.4f} (median {s['median_difference']:+.4f})")  # one line
    lines += ["", "## Three largest activity-pair confusions per model", ""]  # section
    for c in confusions:  # each pair
        lines.append(f"- {c['model'].upper()} #{c['rank']}: {c['name_a']} ({c['activity_a']}) and {c['name_b']} "
                     f"({c['activity_b']}): {c['combined']} windows; {c['name_a']} called {c['name_b']} "
                     f"{c['count_a_as_b']} of {c['support_a']} ({c['rate_a_as_b']:.1%}), {c['name_b']} called "
                     f"{c['name_a']} {c['count_b_as_a']} of {c['support_b']} ({c['rate_b_as_a']:.1%})")  # one line
    lines += ["", "## Hypotheses (to be written and agreed by both students)", "",  # student section
              "Possible movement-based explanations for the confusions above are hypotheses, not established "
              "causes; this analysis cannot test them. Record each with the evidence that would support or "
              "weaken it.", "", "- _Pending._", ""]  # placeholder
    return "\n".join(lines)  # whole document


def compare(metrics_dir: Path, out_dir: Path | None = None) -> dict:
    """Read T30 outputs, compute T31 tables and write them; returns a summary."""
    data = load_inputs(metrics_dir)  # verified T30 tables
    models = data["models"]  # rf, cnn, lstm
    ranking = rank_models(data["pooled"])  # REQ-033 ranking
    differences = pooled_differences(data["pooled"])  # REQ-033 pooled differences
    paired, summary = paired_by_subject(data["by_subject"], models)  # REQ-033 paired comparison
    confusions = [row for m in models for row in top_confusions(data["confusion"][m], m)]  # REQ-032
    supports = {(r["model"], int(r["class_id"])): int(r["support"]) for r in data["by_class"]}  # T30 class supports
    for c in confusions:  # supports quoted must equal the T30 class table
        for side in ("a", "b"):  # both classes
            if c[f"support_{side}"] != supports[(c["model"], c[f"class_{side}"])]:  # disagreement
                raise ComparisonError(f"{c['model']} class {c[f'class_{side}']}: matrix support differs from by_class.csv")  # refuse
    folder = Path(out_dir) if out_dir is not None else Path(metrics_dir)  # where to write
    folder.mkdir(parents=True, exist_ok=True)  # create if needed
    tables = {"model_ranking.csv": ranking, "model_differences.csv": differences,  # REQ-033
              "paired_by_subject.csv": paired, "paired_summary.csv": summary,  # REQ-033
              "top_confusions.csv": confusions}  # REQ-032
    for name, rows in tables.items():  # each table
        _write(folder / name, rows)  # write it
    (folder / "comparison_notes.md").write_text(notes(ranking, differences, summary, confusions, data["run_id"]),  # notes
                                                encoding="utf-8")  # as text
    hashes = {n: sha256(folder / n) for n in [*tables, "comparison_notes.md"]}  # output fingerprints
    meta = {"task": "T31", "source": "T30 metric files only; no refit, no raw data, no significance tests",  # what this is
            "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "run_id": data["run_id"],  # when, which run
            "conventions": {"pairs": [f"{a}-{b}" for a, b in PAIRS], "difference": "first minus second",  # sign convention
                            "outcome": "win/loss/tie for the first model; tie if |difference| <= 1e-12",  # tie rule
                            "ranking": "descending pooled fixed-11 macro-F1 only",  # REQ-033
                            "confusion_pairs": "unordered a<b off-diagonal, CM[a,b]+CM[b,a] descending, "
                                               "ties by ascending original activity IDs; zero pairs excluded"},  # REQ-032
            "code_sha256": {"wearsense/comparisons.py": sha256(Path(__file__))},  # this module
            "inputs_sha256": data["inputs_sha256"], "outputs_sha256": hashes}  # provenance
    (folder / "comparisons_manifest.json").write_text(json.dumps(meta, indent=2, sort_keys=True) + "\n", encoding="utf-8")  # write
    return {"run_id": data["run_id"], "out_dir": str(folder), "ranking": ranking, "outputs_sha256": hashes}  # summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m wearsense.comparisons",  # command-line options
                                     description="T31 descriptive comparisons from T30 metric files.")
    parser.add_argument("--metrics-dir", type=Path, default=Path("results/metrics"), help="T30 output folder")  # inputs
    parser.add_argument("--out-dir", type=Path, default=None, help="output folder (default: the metrics folder)")  # outputs
    args = parser.parse_args(argv)  # read the options
    try:  # refusals become a clear message and exit code 1
        summary = compare(args.metrics_dir, args.out_dir)  # do the work
    except (ComparisonError, OSError, KeyError, ValueError, json.JSONDecodeError) as error:  # bad or missing inputs
        print(f"error: comparison refused: {error}", file=sys.stderr)  # explain
        return 1  # failure
    print(json.dumps(summary, indent=2))  # show ranking and fingerprints
    return 0  # success


if __name__ == "__main__":  # run as a script
    raise SystemExit(main())  # exit with the command's code
