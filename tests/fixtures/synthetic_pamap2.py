"""Synthetic PAMAP2-shaped fixture builder (T03). NON-SCIENTIFIC; never primary data.

Rows have the 54 whitespace-separated columns of the PAMAP2 Protocol files:
timestamp, activity ID, heart rate, then 17 fields for each of three IMUs.
Values come from a seeded generator and are not derived from PAMAP2.
Subject IDs must be >= 900 so the files cannot be mistaken for subject101-109.
Every output directory receives a marker file. Output under the raw data tree
is refused.
"""

from __future__ import annotations

import random
from collections.abc import Iterable
from pathlib import Path

N_COLUMNS = 54
TIMESTAMP_COL = 0
ACTIVITY_COL = 1
MARKER_NAME = "SYNTHETIC_NON_SCIENTIFIC.txt"
MIN_SYNTHETIC_SUBJECT = 900

_REPO_ROOT = Path(__file__).resolve().parents[2]
_RAW_TREE = _REPO_ROOT / "data"


def synthetic_lines(
    activities: Iterable[int],
    *,
    samples_per_run: int = 200,
    dt: float = 0.01,
    seed: int = 42,
    nan_cells: Iterable[tuple[int, int]] = (),
) -> list[str]:
    """Return 54-column rows: one run of ``samples_per_run`` rows per activity ID.

    ``nan_cells`` holds (row, column) pairs written as the literal token ``NaN``.
    Timestamps advance by ``dt`` seconds within the recording.
    """
    rng = random.Random(seed)
    nan_set = set(nan_cells)
    lines: list[str] = []
    t = 0.0
    row = 0
    for activity in activities:
        for _ in range(samples_per_run):
            tokens = [f"{t:.6f}", str(int(activity)), f"{rng.uniform(60, 120):.6f}"]
            tokens += [f"{rng.uniform(-20, 20):.6f}" for _ in range(N_COLUMNS - 3)]
            for col in range(N_COLUMNS):
                if (row, col) in nan_set and col not in (TIMESTAMP_COL, ACTIVITY_COL):
                    tokens[col] = "NaN"
            lines.append(" ".join(tokens))
            t += dt
            row += 1
    return lines


def write_recording(out_dir: str | Path, subject_id: int, lines: list[str]) -> Path:
    """Write ``lines`` as ``synthetic_subject<ID>.dat`` plus the marker file."""
    if subject_id < MIN_SYNTHETIC_SUBJECT:
        raise ValueError(f"synthetic subject IDs must be >= {MIN_SYNTHETIC_SUBJECT}")
    target_dir = Path(out_dir).resolve()
    # Path-independent guard: a clone's data/ may be a symlink to the real tree (resolve() then
    # differs from _RAW_TREE), so also refuse any PAMAP2_Dataset tree or a dir with real subject files.
    real_files = any(target_dir.glob("subject[0-9][0-9][0-9].dat")) if target_dir.is_dir() else False
    if (target_dir == _RAW_TREE or _RAW_TREE in target_dir.parents
            or "PAMAP2_Dataset" in target_dir.parts or real_files):
        raise ValueError("refusing to write synthetic data under the raw data tree")
    target_dir.mkdir(parents=True, exist_ok=True)
    (target_dir / MARKER_NAME).write_text(
        "NON-SCIENTIFIC synthetic fixture. Not PAMAP2 data; not evidence.\n",
        encoding="utf-8")
    path = target_dir / f"synthetic_subject{subject_id}.dat"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path
