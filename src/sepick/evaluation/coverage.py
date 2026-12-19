"""Picking coverage and trace-QC agreement (V5 §14.2; M5)."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray


def coverage(accepted: NDArray[np.bool_]) -> float:
    """Coverage = N_accepted / N_total (V5 §14.2), over every trace of the gather."""
    accepted = np.asarray(accepted, dtype=bool)
    if accepted.size == 0:
        raise ValueError("Coverage needs at least one trace.")
    return float(accepted.mean())


@dataclass(frozen=True)
class QCAgreement:
    """Traces flagged by QC against the traces known to be dead, by receiver ID."""

    flagged_and_known: tuple[int, ...]
    missed: tuple[int, ...]
    """Known dead, not flagged."""
    extra: tuple[int, ...]
    """Flagged, not known dead."""

    @property
    def exact(self) -> bool:
        return not (self.missed or self.extra)


def qc_agreement(
    flagged: NDArray[np.bool_], receiver_id: NDArray[np.integer], known_dead: set[int]
) -> QCAgreement:
    """Compare the QC flags (True = unusable) with the known dead receiver IDs."""
    ids = [int(r) for r in np.asarray(receiver_id)]
    unknown = sorted(known_dead - set(ids))
    if unknown:
        raise ValueError(f"Known dead receiver(s) {unknown} are not in the gather.")
    flagged_ids = {r for r, f in zip(ids, np.asarray(flagged, dtype=bool), strict=True) if f}
    return QCAgreement(
        flagged_and_known=tuple(sorted(flagged_ids & known_dead)),
        missed=tuple(sorted(known_dead - flagged_ids)),
        extra=tuple(sorted(flagged_ids - known_dead)),
    )
