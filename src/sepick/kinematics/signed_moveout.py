"""Signed topographic moveout, the proposed model (V5 §4.1, §4.4; docs/research/kinematics.md §1).

    ΔT_j = p̄_x Δu_j + p̂_z Δz_j,    p̄_x = (p_x,j-1 + p_x,j) / 2

p̄_x and p̂_z in s/m, Δu_j and Δz_j in m (Δz_j > 0 when receiver j is higher), ΔT_j in s. With
p̂_z > 0, moving uphill adds time and moving downhill removes it. The candidates C1, C2 and C3
differ only in p̂_z (V5 §4.4): pass one value (C1) or one value per receiver pair (C2, C3).
"""

from __future__ import annotations

import numpy as np
from numpy.typing import ArrayLike, NDArray


def adjacent_mean(values: ArrayLike) -> NDArray[np.float64]:
    """Mean of each pair of adjacent values, (v_j-1 + v_j) / 2; length n - 1 (V5 §4.4, §8)."""
    v = np.asarray(values, dtype=np.float64)
    return 0.5 * (v[:-1] + v[1:])


def signed_increment(
    px_mean: ArrayLike, du: ArrayLike, dz: ArrayLike, pz_model: ArrayLike
) -> NDArray[np.float64]:
    """Predicted travel-time increment ΔT_j = p̄_x Δu_j + p̂_z Δz_j (s)."""
    px = np.asarray(px_mean, dtype=np.float64)
    pz = np.asarray(pz_model, dtype=np.float64)
    return px * np.asarray(du, dtype=np.float64) + pz * np.asarray(dz, dtype=np.float64)
