"""Reference first-break files, format 1 (data/README.md, *Reference first-break times*).

Columns ``shot_id``, ``receiver_id`` and ``first_break_ms`` (ms after the source origin time; an
empty cell means no value). Comment lines starting with ``#`` may precede the header; other
columns are ignored. Times are returned in seconds after the source origin time.

Brought forward from M4 for the geometry check of M1; M4 adds the checks against a gather and
writing picks in the V5 §15 format.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

REQUIRED_COLUMNS = ("shot_id", "receiver_id", "first_break_ms")


class ReferenceFileError(ValueError):
    """A reference first-break file does not follow format 1."""


@dataclass(frozen=True)
class ReferenceTimes:
    """Reference first-break times, one per row of the file."""

    shot_id: NDArray[np.int64]
    receiver_id: NDArray[np.int64]
    time_s: NDArray[np.float64]
    """Seconds after the source origin time; NaN where the file gives no value."""
    comments: tuple[str, ...]
    """Text of the ``#`` lines before the header, without the ``#``."""

    def lookup(self, shot_id: int, receiver_id: NDArray[np.int64]) -> NDArray[np.float64]:
        """Times for these receivers of one shot (s); NaN where the file has no row or no value."""
        table = {
            int(r): float(t)
            for s, r, t in zip(self.shot_id, self.receiver_id, self.time_s, strict=True)
            if s == shot_id
        }
        return np.array([table.get(int(r), np.nan) for r in receiver_id], dtype=np.float64)


def read_reference_times(path: Path) -> ReferenceTimes:
    """Read a format-1 reference file."""
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(
            f"Reference file not found: {path}. It sits next to its SEG-Y file as "
            "<gather>.firstbreaks.csv (data/README.md)."
        )
    with path.open(encoding="utf-8", newline="") as f:
        lines = f.read().splitlines()
    comments = []
    while lines and lines[0].startswith("#"):
        comments.append(lines.pop(0)[1:].strip())
    reader = csv.DictReader(lines)
    columns = [name.strip() for name in reader.fieldnames or []]
    reader.fieldnames = columns
    missing = [c for c in REQUIRED_COLUMNS if c not in columns]
    if missing:
        raise ReferenceFileError(
            f"{path}: missing column(s) {missing}. Format 1 needs a header row with "
            f"{', '.join(REQUIRED_COLUMNS)}, comma-separated (data/README.md)."
        )

    shot, receiver, time = [], [], []
    for number, row in enumerate(reader, start=len(comments) + 2):
        try:
            shot.append(int(row["shot_id"]))
            receiver.append(int(row["receiver_id"]))
            cell = (row["first_break_ms"] or "").strip()
            time.append(float(cell) / 1e3 if cell else np.nan)
        except (TypeError, ValueError) as exc:
            raise ReferenceFileError(
                f"{path}, line {number}: {exc}. IDs are integers; times use a dot as the "
                "decimal separator, or an empty cell for no value."
            ) from exc
    keys = list(zip(shot, receiver, strict=True))
    if len(set(keys)) != len(keys):
        raise ReferenceFileError(f"{path}: a (shot_id, receiver_id) pair appears twice.")
    return ReferenceTimes(
        shot_id=np.array(shot, dtype=np.int64),
        receiver_id=np.array(receiver, dtype=np.int64),
        time_s=np.array(time, dtype=np.float64),
        comments=tuple(comments),
    )
