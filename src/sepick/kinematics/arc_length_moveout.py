"""Surface arc-length moveout, a benchmark only (V5 §19; docs/research/kinematics.md §1).

    ΔT_j = p̄_x Δs_j,    Δs_j = sqrt(Δu_j² + Δz_j²)

p̄_x in s/m, Δu_j and Δz_j in m, ΔT_j in s. The elevation change adds time whether the receiver
moves up or down.
"""

from __future__ import annotations

import numpy as np
from numpy.typing import ArrayLike, NDArray


def arc_length_increment(px_mean: ArrayLike, du: ArrayLike, dz: ArrayLike) -> NDArray[np.float64]:
    """Predicted travel-time increment ΔT_j = p̄_x sqrt(Δu_j² + Δz_j²) (s)."""
    return np.asarray(px_mean, dtype=np.float64) * np.hypot(du, dz)
