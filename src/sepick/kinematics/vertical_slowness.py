"""Vertical-slowness models p̂_z(u) for the signed moveout (V5 §4.4; kinematics.md §5).

The signed moveout predicts ΔT_j = p̄_x Δu_j + p̂_z,j Δz_j (``signed_moveout``), with one value
p̂_z,j per pair of adjacent receivers j-1, j. The models draw on three parameters estimated from
the branch's own apparent slownesses (kinematics.md §5.2): the top-layer velocity v1, the
refractor velocity v2 and the crossover u_c. With p_z,r = sqrt(1/v1² - 1/v2²), the refracted
value (kinematics.md §2), the receiver values p̂_z(u) are:

- C1:  p̂_z = p_z,r on the whole branch;
- C2a: p̂_z = 0 for u < u_c, p_z,r for u >= u_c;
- C2b: p̂_z = (z - z_s) / (v1 D) for u < u_c, with D = sqrt(u² + (z - z_s)²) the straight-ray
  distance from the source, and p_z,r for u >= u_c.

The pair value is p̂_z(u_j) for C1, C2a and C2b (V5 §4.4, Model C2), and the mean
p̄_z,j = (p̂_z(u_j-1) + p̂_z(u_j)) / 2 of the C2b values for C3b (V5 §4.4, Model C3; R-004).

On a branch with no refracted regime every receiver lies before u_c, so C2a, C2b and C3b need only
v1, and C1, which uses p_z,r everywhere, is not defined (``pair_vertical_slowness_direct``;
crossover amendment 2, deviation 1).

Units: velocities in m/s, slownesses in s/m, u and z in m (u is the horizontal distance from the
shot along the profile; z is positive up). C3e (kinematics.md §5.4) is held back by the crossover
design and is not implemented.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike, NDArray

from sepick.kinematics.signed_moveout import adjacent_mean

RECEIVER_MODELS = ("C1", "C2a", "C2b")
"""Models defined by a value at each receiver."""
MODELS = (*RECEIVER_MODELS, "C3b")
"""Every model, in the order the crossover decision rule takes them."""
DIRECT_MODELS = ("C2a", "C2b", "C3b")
"""Models defined on a branch with no refracted regime: they need only v1."""
MAX_ITERATIONS = 20


@dataclass(frozen=True)
class SlownessParameters:
    """The parameters every model draws from (kinematics.md §5.2)."""

    v1: float
    """Top-layer velocity (m/s)."""
    v2: float
    """Refractor velocity (m/s), greater than v1."""
    u_crossover: float
    """u_c: horizontal distance of the first receiver of the refracted regime (m)."""

    def __post_init__(self) -> None:
        if not (np.isfinite(self.v1) and np.isfinite(self.v2) and 0 < self.v1 < self.v2):
            raise ValueError(
                f"v1 = {self.v1} m/s and v2 = {self.v2} m/s: the models need 0 < v1 < v2."
            )

    @property
    def pz_refracted(self) -> float:
        """p_z,r = sqrt(1/v1² - 1/v2²) (s/m)."""
        return pz_refracted(self.v1, self.v2)


def pz_refracted(v1: float, v2: float) -> float:
    """Vertical slowness of the head wave at a receiver, p_z,r = cos θc / v1 = sqrt(1/v1² - 1/v2²)
    (s/m), for velocities in m/s (kinematics.md §2)."""
    return float(np.sqrt(1.0 / v1**2 - 1.0 / v2**2))


def estimate_v1(px: ArrayLike) -> float:
    """v1 = 1 / max p_x (m/s) over the finite apparent slownesses p_x (s/m) of a branch, since
    p_x <= 1/v1 in the top layer, with equality for a horizontal ray (kinematics.md §5.2)."""
    px_arr = np.asarray(px, dtype=np.float64)
    finite = px_arr[np.isfinite(px_arr)]
    if finite.size == 0 or finite.max() <= 0:
        raise ValueError("v1 needs at least one finite, positive p_x on the branch.")
    return 1.0 / float(finite.max())


def direct_ray_pz(u: ArrayLike, z: ArrayLike, source_z: float, v1: float) -> NDArray[np.float64]:
    """p_z = (z - z_s) / (v1 D) (s/m) of the straight direct ray at each receiver, with
    D = sqrt(u² + (z - z_s)²) (kinematics.md §2). u > 0 (m), z and source_z elevations (m)."""
    u_arr = np.asarray(u, dtype=np.float64)
    z_arr = np.asarray(z, dtype=np.float64)
    if np.any(u_arr <= 0):
        raise ValueError("C2b needs u > 0: a receiver at the shot has no direct-ray direction.")
    dz = z_arr - source_z
    return dz / (v1 * np.hypot(u_arr, dz))


def _last_run_start(below: NDArray[np.bool_]) -> int | None:
    """Index where the last run of True values starts; None if the last value is False."""
    if below.size == 0 or not below[-1]:
        return None
    false = np.flatnonzero(~below)
    return int(false[-1]) + 1 if false.size else 0


def estimate_parameters(u: ArrayLike, px: ArrayLike) -> SlownessParameters:
    """v1, v2 and u_c from the apparent slownesses p_x (s/m) of one branch, ordered outward by
    the horizontal distance u (m). Receivers with a NaN p_x are ignored (kinematics.md §5.2):

    - v1 = 1 / max p_x, since p_x <= 1/v1 in the top layer (equality for a horizontal ray);
    - u_c = u at the start of the last run of receivers with p_x below (1/v1 + 1/v2) / 2;
    - v2 = 1 / median of p_x from u_c outward.

    u_c and v2 depend on each other: v2 starts from the farthest receiver's p_x, and the two are
    updated in turn until u_c no longer changes. Raises ValueError when the farthest receivers
    show no refracted regime (their p_x is not below the midpoint)."""
    u_arr = np.asarray(u, dtype=np.float64)
    px_arr = np.asarray(px, dtype=np.float64)
    if u_arr.shape != px_arr.shape or u_arr.ndim != 1:
        raise ValueError(f"u {u_arr.shape} and px {px_arr.shape} must be 1D, of equal length.")
    finite = np.isfinite(px_arr)
    u_f, px_f = u_arr[finite], px_arr[finite]
    if u_f.size < 2:
        raise ValueError("At least two receivers with a finite p_x are needed to estimate v1, v2.")

    slowness_1 = float(px_f.max())  # 1 / estimate_v1, without the round trip
    slowness_2 = float(px_f[-1])
    start: int | None = None
    for _ in range(MAX_ITERATIONS):
        midpoint = 0.5 * (slowness_1 + slowness_2)
        new_start = _last_run_start(px_f < midpoint)
        if new_start is None:
            raise ValueError(
                "The branch shows no refracted regime: its farthest p_x "
                f"({px_f[-1]:.4g} s/m) is not below the midpoint between 1/v1 and 1/v2 "
                f"({midpoint:.4g} s/m). Use a longer branch, or one that reaches the head wave."
            )
        slowness_2 = float(np.median(px_f[new_start:]))
        if new_start == start:
            break
        start = new_start
    return SlownessParameters(
        v1=1.0 / slowness_1, v2=1.0 / slowness_2, u_crossover=float(u_f[start])
    )


def vertical_slowness(
    model: str,
    u: ArrayLike,
    z: ArrayLike,
    source_z: float,
    parameters: SlownessParameters,
) -> NDArray[np.float64]:
    """p̂_z (s/m) at each receiver of a branch, for a model of RECEIVER_MODELS (module
    docstring). u: horizontal distances from the shot (m, > 0); z: receiver elevations (m);
    source_z: source elevation (m)."""
    u_arr = np.asarray(u, dtype=np.float64)
    z_arr = np.asarray(z, dtype=np.float64)
    if u_arr.shape != z_arr.shape:
        raise ValueError(f"u {u_arr.shape} and z {z_arr.shape} must have the same shape.")
    pz_r = parameters.pz_refracted
    refracted = u_arr >= parameters.u_crossover
    if model == "C1":
        return np.full(u_arr.shape, pz_r)
    if model == "C2a":
        return np.where(refracted, pz_r, 0.0)
    if model == "C2b":
        direct = direct_ray_pz(u_arr, z_arr, source_z, parameters.v1)
        return np.where(refracted, pz_r, direct)
    raise ValueError(
        f"Unknown receiver model {model!r}; expected one of {RECEIVER_MODELS}. "
        "Pair values of every model, C3b included, come from pair_vertical_slowness."
    )


def pair_vertical_slowness(
    model: str,
    u: ArrayLike,
    z: ArrayLike,
    source_z: float,
    parameters: SlownessParameters,
) -> NDArray[np.float64]:
    """p̂_z,j (s/m) for each pair of adjacent receivers j-1, j of a branch (length n - 1), for a
    model of MODELS: p̂_z(u_j) for C1, C2a and C2b; the mean of the C2b values at j-1 and j for
    C3b. Arguments as for ``vertical_slowness``."""
    if model == "C3b":
        return adjacent_mean(vertical_slowness("C2b", u, z, source_z, parameters))
    if model in RECEIVER_MODELS:
        return vertical_slowness(model, u, z, source_z, parameters)[1:]
    raise ValueError(f"Unknown vertical-slowness model {model!r}; expected one of {MODELS}.")


def pair_vertical_slowness_direct(
    model: str, u: ArrayLike, z: ArrayLike, source_z: float, v1: float
) -> NDArray[np.float64]:
    """p̂_z,j (s/m) for each pair of a branch with no refracted regime (length n - 1), for a model
    of DIRECT_MODELS: 0 for C2a; the straight direct ray's p_z at receiver j for C2b, and its mean
    over the pair for C3b. Arguments as for ``vertical_slowness``, with v1 in m/s."""
    if model not in DIRECT_MODELS:
        raise ValueError(
            f"Model {model!r} is not defined without a refracted regime; expected one of "
            f"{DIRECT_MODELS}. C1 needs v2 for p_z,r."
        )
    direct = direct_ray_pz(u, z, source_z, v1)
    if model == "C2a":
        return np.zeros(direct.size - 1)
    if model == "C2b":
        return direct[1:]
    return adjacent_mean(direct)
