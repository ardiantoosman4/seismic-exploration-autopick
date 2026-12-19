"""Horizontal-only moveout, the baseline of V5 §12 (docs/research/kinematics.md §1).

    ΔT_j = p̄_x Δu_j

p̄_x in s/m, Δu_j in m (horizontal distance between adjacent receivers of a branch), ΔT_j in s.
Elevation changes are ignored.
"""

from __future__ import annotations

import numpy as np
from numpy.typing import ArrayLike, NDArray


def horizontal_increment(px_mean: ArrayLike, du: ArrayLike) -> NDArray[np.float64]:
    """Predicted travel-time increment ΔT_j = p̄_x Δu_j (s)."""
    return np.asarray(px_mean, dtype=np.float64) * np.asarray(du, dtype=np.float64)
