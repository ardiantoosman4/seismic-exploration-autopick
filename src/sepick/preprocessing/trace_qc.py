"""Trace quality control: which traces can be picked (V5 §9.1; M5).

The QC mask $q_j$ (code name ``valid``, notation.md) is False for a trace that is unusable. The
rules are those of the single_trace_onset design (docs/experiments/single_trace_onset/README.md,
Method, step 1). A trace is unusable when it:
- is marked dead in its header (SEG-Y trace identification code 2);
- has a non-finite sample;
- is all zeros;
- is flat: its standard deviation is at most ``flat_relative_std`` times the median standard
  deviation of the usable traces of the gather (those that pass the first three rules).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

REASONS = ("marked_dead", "non_finite", "all_zero", "flat")


@dataclass(frozen=True)
class TraceQC:
    """QC flags per trace, in file order. Each flag is True where its rule applies."""

    marked_dead: NDArray[np.bool_]
    non_finite: NDArray[np.bool_]
    all_zero: NDArray[np.bool_]
    flat: NDArray[np.bool_]

    @property
    def valid(self) -> NDArray[np.bool_]:
        """The QC mask q_j: True where no rule applies."""
        return ~(self.marked_dead | self.non_finite | self.all_zero | self.flat)

    def reasons(self, trace: int) -> tuple[str, ...]:
        """The rules that flag trace ``trace`` (0-based), in the order of ``REASONS``."""
        return tuple(name for name in REASONS if bool(getattr(self, name)[trace]))


def trace_qc(
    data: NDArray[np.floating], marked_valid: NDArray[np.bool_], flat_relative_std: float
) -> TraceQC:
    """Apply the QC rules to a gather.

    ``data`` has shape (n_traces, n_samples). ``marked_valid`` is False where the header marks
    the trace dead (``ShotGather.valid``). ``flat_relative_std`` is dimensionless.
    """
    data = np.asarray(data, dtype=np.float64)
    if data.ndim != 2:
        raise ValueError(f"data has shape {data.shape}; expected (n_traces, n_samples).")
    marked_dead = ~np.asarray(marked_valid, dtype=bool)
    if marked_dead.shape != (data.shape[0],):
        raise ValueError(f"marked_valid has shape {marked_dead.shape}; expected one per trace.")
    if not flat_relative_std >= 0:
        raise ValueError(f"flat_relative_std is {flat_relative_std}; it must be >= 0.")

    finite = np.isfinite(data)
    non_finite = ~finite.all(axis=1)
    all_zero = ~non_finite & (np.where(finite, data, 0.0) == 0.0).all(axis=1)
    std = np.full(data.shape[0], np.nan)
    std[~non_finite] = data[~non_finite].std(axis=1)
    usable = ~(marked_dead | non_finite | all_zero)
    reference = float(np.median(std[usable])) if usable.any() else np.nan
    flat = (
        usable & (std <= flat_relative_std * reference)
        if np.isfinite(reference)
        else (np.zeros_like(usable))
    )
    return TraceQC(marked_dead=marked_dead, non_finite=non_finite, all_zero=all_zero, flat=flat)
