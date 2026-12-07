"""Synthetic eight-person, 11-class PAMAP2-shaped cohort. NON-SCIENTIFIC.

Values are seeded random numbers with a class-dependent offset; nothing is
derived from PAMAP2. Used only for preflight tests and the smoke pipeline.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from wearsense.config import Protocol
from wearsense.data import PROTOCOL_DIR, SOURCE_PATTERN
from wearsense.preflight import SYNTHETIC_MARKER


def write_cohort(data_root: Path, protocol: Protocol, *, rows_per_activity: int = 450,
                 seed: int = 42) -> Path:
    """Write ``Protocol/subject101-108.dat`` under a ``smoke`` directory.

    Each activity run is preceded by 10 rows of activity 0, and the third row
    of every run has one internal NaN in the first selected channel.
    """
    root = Path(data_root).resolve()
    if "smoke" not in root.parts and not any(p.startswith("pytest-") for p in root.parts):
        raise ValueError(f"synthetic data must be written under a smoke directory: {root}")
    (root / PROTOCOL_DIR).mkdir(parents=True, exist_ok=True)
    (root / SYNTHETIC_MARKER).write_text(
        "NON-SCIENTIFIC synthetic fixture. Not PAMAP2 data; not evidence.\n",
        encoding="utf-8")
    channels = [c["raw_index"] for c in protocol["sensors"]["channels"]]
    n_columns = protocol["raw_schema"]["n_columns"]
    for subject in protocol["cohort"]["subjects"]:
        rng = np.random.default_rng([seed, subject])
        blocks, activities = [], []
        for mapping in protocol["classes"]["mapping"]:
            for activity, n_rows in ((0, 10), (mapping["activity_id"], rows_per_activity)):
                block = rng.normal(0.0, 1.0, size=(n_rows, n_columns))
                if activity:
                    # Class signature spread over channels, plus noise.
                    offsets = np.cos(np.arange(18) * (mapping["class_id"] + 1))
                    block[:, channels] += 2.0 * offsets
                    block[2, channels[0]] = np.nan
                blocks.append(block)
                activities.extend([activity] * n_rows)
        values = np.concatenate(blocks)
        values[:, protocol["raw_schema"]["timestamp_index"]] = np.arange(len(values)) * 0.01
        values[:, protocol["raw_schema"]["activity_index"]] = activities
        activity_column = protocol["raw_schema"]["activity_index"]
        with open(root / PROTOCOL_DIR / SOURCE_PATTERN.format(subject_id=subject), "w",
                  encoding="ascii") as handle:
            for row in values:
                tokens = ["NaN" if v != v else f"{v:.6f}" for v in row]
                tokens[activity_column] = str(int(row[activity_column]))
                handle.write(" ".join(tokens) + "\n")
    return root
