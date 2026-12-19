"""First-break accuracy against reference times (V5 §14.1; M5).

Over the traces that have both a pick and a reference time, with the error e_j = t_pick - t_ref:
MAE = mean |e|, RMSE = sqrt(mean e^2), the median |e|, the share of |e| within one sample, within
two samples and within a fixed tolerance, and the signed mean and median of e, which show a
systematic offset (R-007). Times in s; shares are fractions in [0, 1].
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
from numpy.typing import NDArray

# A pick on the sample grid is "within n samples" when |e| <= n dt; this allows for the rounding
# of times that are stored in milliseconds with three decimals.
GRID_SLACK = 1e-6


@dataclass(frozen=True)
class Accuracy:
    n: int
    """Traces scored: those with both a pick and a reference time."""
    mae_s: float
    rmse_s: float
    median_abs_s: float
    mean_signed_s: float
    median_signed_s: float
    within_1_sample: float
    within_2_samples: float
    within_tolerance: float

    def as_ms(self) -> dict[str, float | int]:
        """The values with times in ms, for metrics files."""
        out: dict[str, float | int] = {}
        for key, value in asdict(self).items():
            out[key.removesuffix("_s") + "_ms" if key.endswith("_s") else key] = (
                value * 1e3 if key.endswith("_s") else value
            )
        return out


def accuracy(
    pick_s: NDArray[np.floating],
    reference_s: NDArray[np.floating],
    dt_s: float,
    tolerance_s: float,
) -> Accuracy:
    """V5 §14.1 metrics; NaN in either array leaves the trace out. All values NaN when n is 0."""
    pick = np.asarray(pick_s, dtype=np.float64)
    reference = np.asarray(reference_s, dtype=np.float64)
    if pick.shape != reference.shape:
        raise ValueError(f"pick_s {pick.shape} and reference_s {reference.shape} differ in shape.")
    both = np.isfinite(pick) & np.isfinite(reference)
    error = pick[both] - reference[both]
    if error.size == 0:
        nan = float("nan")
        return Accuracy(0, nan, nan, nan, nan, nan, nan, nan, nan)
    absolute = np.abs(error)

    def share(limit_s: float) -> float:
        return float(np.mean(absolute <= limit_s + GRID_SLACK * dt_s))

    return Accuracy(
        n=int(error.size),
        mae_s=float(absolute.mean()),
        rmse_s=float(np.sqrt(np.mean(error**2))),
        median_abs_s=float(np.median(absolute)),
        mean_signed_s=float(error.mean()),
        median_signed_s=float(np.median(error)),
        within_1_sample=share(dt_s),
        within_2_samples=share(2 * dt_s),
        within_tolerance=share(tolerance_s),
    )


def hit_share(
    pick_s: NDArray[np.floating],
    reference_s: NDArray[np.floating],
    dt_s: float,
    tolerance_s: float,
) -> float:
    """Share of the traces with a reference time that are picked within ``tolerance_s`` of it.

    Unlike ``accuracy(...).within_tolerance``, a trace without a pick counts as a miss, so
    coverage and accuracy count together (filter_picker_tuning design). NaN if no trace has a
    reference time.
    """
    pick = np.asarray(pick_s, dtype=np.float64)
    reference = np.asarray(reference_s, dtype=np.float64)
    if pick.shape != reference.shape:
        raise ValueError(f"pick_s {pick.shape} and reference_s {reference.shape} differ in shape.")
    has_reference = np.isfinite(reference)
    if not has_reference.any():
        return float("nan")
    error = np.abs(pick[has_reference] - reference[has_reference])
    hit = np.isfinite(error) & (error <= tolerance_s + GRID_SLACK * dt_s)
    return float(hit.mean())
