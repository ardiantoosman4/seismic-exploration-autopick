"""Reference first-break files (data/README.md, *Reference first-break times*).

Columns ``shot_id``, ``receiver_id`` and ``first_break_ms`` (ms after the source origin time; an
empty cell means no value). Comment lines starting with ``#`` may precede the header. Times are
returned in seconds after the source origin time.

Optional columns read since amendment 2 of ``crossover`` (R-005; data/README.md, *Optional
slowness and path columns*), as forward-modelling-seismic's format version 2 writes them:
``px_ms_per_m`` and ``pelev_ms_per_m``, the travel-time gradient ∂T/∂x and ∂T/∂z (z the
elevation, positive up), returned in s/m; and ``path``, the kind of first arrival. Other columns
are ignored, so version 1 and version 2 files are read the same way.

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
DTDX_COLUMN = "px_ms_per_m"
DTDZ_COLUMN = "pelev_ms_per_m"
PATH_COLUMN = "path"


class ReferenceFileError(ValueError):
    """A reference first-break file does not follow the format of data/README.md."""


@dataclass(frozen=True)
class ReferenceTimes:
    """Reference first-break times, one per row of the file."""

    shot_id: NDArray[np.int64]
    receiver_id: NDArray[np.int64]
    time_s: NDArray[np.float64]
    """Seconds after the source origin time; NaN where the file gives no value."""
    comments: tuple[str, ...]
    """Text of the ``#`` lines before the header, without the ``#``."""
    dtdx_s_per_m: NDArray[np.float64] | None = None
    """∂T/∂x per row (s/m), NaN where empty; None when the file has no such column."""
    dtdz_s_per_m: NDArray[np.float64] | None = None
    """∂T/∂z per row (s/m), z the elevation; NaN where empty; None without the column."""
    path: tuple[str, ...] | None = None
    """Kind of first arrival per row ('' where empty); None when the file has no such column."""

    @property
    def has_slowness(self) -> bool:
        """Whether the file gives both travel-time gradient columns."""
        return self.dtdx_s_per_m is not None and self.dtdz_s_per_m is not None

    def _rows(self, shot_id: int, receiver_id: NDArray[np.int64]) -> list[int | None]:
        table = {
            int(r): i
            for i, (s, r) in enumerate(zip(self.shot_id, self.receiver_id, strict=True))
            if s == shot_id
        }
        return [table.get(int(r)) for r in receiver_id]

    def _values(self, column: NDArray[np.float64], rows: list[int | None]) -> NDArray[np.float64]:
        return np.array([np.nan if i is None else column[i] for i in rows], dtype=np.float64)

    def lookup(self, shot_id: int, receiver_id: NDArray[np.int64]) -> NDArray[np.float64]:
        """Times for these receivers of one shot (s); NaN where the file has no row or no value."""
        return self._values(self.time_s, self._rows(shot_id, receiver_id))

    def lookup_slowness(
        self, shot_id: int, receiver_id: NDArray[np.int64]
    ) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
        """∂T/∂x and ∂T/∂z (s/m) for these receivers of one shot; NaN where no row or no value.
        Raises ReferenceFileError when the file has no slowness columns."""
        if self.dtdx_s_per_m is None or self.dtdz_s_per_m is None:
            raise ReferenceFileError(
                f"The reference file has no {DTDX_COLUMN} and {DTDZ_COLUMN} columns. Write the "
                "travel-time gradient at each receiver into them (data/README.md, *Optional "
                "slowness and path columns*)."
            )
        rows = self._rows(shot_id, receiver_id)
        return self._values(self.dtdx_s_per_m, rows), self._values(self.dtdz_s_per_m, rows)

    def lookup_path(self, shot_id: int, receiver_id: NDArray[np.int64]) -> tuple[str, ...] | None:
        """Kind of first arrival for these receivers ('' where none); None without the column."""
        if self.path is None:
            return None
        return tuple("" if i is None else self.path[i] for i in self._rows(shot_id, receiver_id))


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
            f"{path}: missing column(s) {missing}. The format needs a header row with "
            f"{', '.join(REQUIRED_COLUMNS)}, comma-separated (data/README.md)."
        )

    has_dtdx, has_dtdz = DTDX_COLUMN in columns, DTDZ_COLUMN in columns
    if has_dtdx != has_dtdz:
        raise ReferenceFileError(
            f"{path}: {DTDX_COLUMN} and {DTDZ_COLUMN} come together; the file has only one of "
            "them. Add the other, or remove both."
        )
    has_path = PATH_COLUMN in columns

    def from_milli(row: dict[str, str], column: str) -> float:
        cell = (row[column] or "").strip()
        return float(cell) / 1e3 if cell else np.nan

    shot, receiver, time, dtdx, dtdz, kinds = [], [], [], [], [], []
    for number, row in enumerate(reader, start=len(comments) + 2):
        try:
            shot.append(int(row["shot_id"]))
            receiver.append(int(row["receiver_id"]))
            time.append(from_milli(row, "first_break_ms"))
            if has_dtdx:
                dtdx.append(from_milli(row, DTDX_COLUMN))
                dtdz.append(from_milli(row, DTDZ_COLUMN))
        except (TypeError, ValueError) as exc:
            raise ReferenceFileError(
                f"{path}, line {number}: {exc}. IDs are integers; times and slownesses use a dot "
                "as the decimal separator, or an empty cell for no value."
            ) from exc
        if has_path:
            kinds.append((row[PATH_COLUMN] or "").strip())
    keys = list(zip(shot, receiver, strict=True))
    if len(set(keys)) != len(keys):
        raise ReferenceFileError(f"{path}: a (shot_id, receiver_id) pair appears twice.")
    return ReferenceTimes(
        shot_id=np.array(shot, dtype=np.int64),
        receiver_id=np.array(receiver, dtype=np.int64),
        time_s=np.array(time, dtype=np.float64),
        comments=tuple(comments),
        dtdx_s_per_m=np.array(dtdx, dtype=np.float64) if has_dtdx else None,
        dtdz_s_per_m=np.array(dtdz, dtype=np.float64) if has_dtdz else None,
        path=tuple(kinds) if has_path else None,
    )
