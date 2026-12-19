"""Closed-form first-arrival times, for validation only (docs/research/kinematics.md §2).

The model is a homogeneous top layer of velocity v1 above a horizontal refractor at elevation z_R
with velocity v2 > v1, under any surface shape. The source (elevation z_s) and the receivers (u,
z_r) lie in the top layer, where u is the horizontal distance from the shot along the profile.
With D = sqrt(u² + (z_r - z_s)²), sin θc = v1 / v2, h_s = z_s - z_R and h_r = z_r - z_R:

- direct wave:  T_d = D / v1,  p_x = u / (v1 D),  p_z = (z_r - z_s) / (v1 D);
- head wave, for u >= (h_s + h_r) tan θc:
  T_h = u / v2 + (h_s + h_r) cos θc / v1,  p_x = 1 / v2,  p_z = cos θc / v1;
- first arrival:  T = min(T_d, T_h).

Times in s, slownesses in s/m: p_x = ∂T/∂u and p_z = ∂T/∂z_r at the receiver
(docs/research/notation.md). The picker core never imports this module: it holds the answers
(docs/architecture/overview.md, import rule 2).

**Ray validity** (kinematics.md §2): each formula holds only while its ray stays in the top layer.
The surface between the shot and a receiver is taken as the straight segments joining the
receivers of the branch. A direct ray that passes above a receiver nearer the shot (under a
valley), or a critical-angle leg of the head wave that does, leaves the medium; the true arrival
is then later than the formula. Where the first arrival's own ray is valid, the first-arrival time
is exact: a later formula time for the other wave can only grow.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike, NDArray

SURFACE_TOLERANCE_M = 1e-9
"""A ray may touch the surface (a source and receivers on a flat surface) within this margin (m)."""


@dataclass(frozen=True)
class TwoLayerModel:
    """Top layer of velocity v1 over a horizontal refractor of velocity v2 at elevation z_R."""

    v1: float
    """Top-layer velocity (m/s)."""
    v2: float
    """Refractor velocity (m/s), greater than v1."""
    refractor_z: float
    """Refractor elevation z_R (m, positive up)."""

    def __post_init__(self) -> None:
        if not 0 < self.v1 < self.v2:
            raise ValueError(
                f"v1 = {self.v1} m/s and v2 = {self.v2} m/s: a head wave needs 0 < v1 < v2."
            )

    @property
    def critical_angle(self) -> float:
        """θc = arcsin(v1 / v2) (rad)."""
        return float(np.arcsin(self.v1 / self.v2))


@dataclass(frozen=True)
class Arrival:
    """Travel time and its gradient at each receiver; NaN where the wave does not exist."""

    travel_time: NDArray[np.float64]
    """T (s after the source origin time)."""
    px: NDArray[np.float64]
    """∂T/∂u (s/m)."""
    pz: NDArray[np.float64]
    """∂T/∂z_r (s/m)."""
    ray_valid: NDArray[np.bool_]
    """False where the ray leaves the top layer; False where the wave does not exist."""


@dataclass(frozen=True)
class FirstArrivals:
    """The first arrival at each receiver of one branch, and the two waves it is chosen from."""

    travel_time: NDArray[np.float64]
    px: NDArray[np.float64]
    pz: NDArray[np.float64]
    refracted: NDArray[np.bool_]
    """True where the head wave arrives first."""
    exact: NDArray[np.bool_]
    """True where the first arrival's ray stays in the top layer, so T is exact."""
    direct: Arrival
    head: Arrival


def _check_inputs(
    u: ArrayLike, z: ArrayLike, source_z: float, model: TwoLayerModel
) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
    u_arr = np.asarray(u, dtype=np.float64)
    z_arr = np.asarray(z, dtype=np.float64)
    if u_arr.shape != z_arr.shape or u_arr.ndim != 1:
        raise ValueError(f"u {u_arr.shape} and z {z_arr.shape} must be 1D arrays of equal length.")
    if np.any(u_arr < 0) or np.any(np.diff(u_arr) <= 0):
        raise ValueError("u must be the horizontal distances of one branch: >= 0 and increasing.")
    if source_z <= model.refractor_z or np.any(z_arr <= model.refractor_z):
        raise ValueError(
            f"The source and every receiver must lie above the refractor at z = "
            f"{model.refractor_z} m (lowest receiver {z_arr.min()} m, source {source_z} m)."
        )
    return u_arr, z_arr


def _below_surface(
    u: NDArray[np.float64],
    z: NDArray[np.float64],
    start_u: NDArray[np.float64],
    start_z: NDArray[np.float64],
    end_u: NDArray[np.float64],
    end_z: NDArray[np.float64],
) -> NDArray[np.bool_]:
    """For each straight segment (one per row), True if it passes at or below every surface sample
    (u_k, z_k) strictly inside its horizontal extent. A segment and a piecewise-linear surface
    through those samples are both linear between samples, so checking the samples suffices."""
    k_u, k_z = u[None, :], z[None, :]
    lo, hi = start_u[:, None], end_u[:, None]
    inside = (k_u > lo) & (k_u < hi)
    with np.errstate(invalid="ignore", divide="ignore"):
        frac = (k_u - lo) / (hi - lo)
    ray_z = start_z[:, None] + frac * (end_z - start_z)[:, None]
    return ~np.any(inside & (ray_z > k_z + SURFACE_TOLERANCE_M), axis=1)


def direct_wave(u: ArrayLike, z: ArrayLike, source_z: float, model: TwoLayerModel) -> Arrival:
    """Direct wave T_d = D / v1 along the straight ray, with its gradient (s, s/m)."""
    u_arr, z_arr = _check_inputs(u, z, source_z, model)
    dz = z_arr - source_z
    distance = np.hypot(u_arr, dz)
    with np.errstate(invalid="ignore", divide="ignore"):
        px = np.where(distance > 0, u_arr / (model.v1 * distance), np.nan)
        pz = np.where(distance > 0, dz / (model.v1 * distance), np.nan)
    valid = _below_surface(
        u_arr, z_arr, np.zeros_like(u_arr), np.full_like(u_arr, source_z), u_arr, z_arr
    )
    return Arrival(travel_time=distance / model.v1, px=px, pz=pz, ray_valid=valid)


def head_wave(u: ArrayLike, z: ArrayLike, source_z: float, model: TwoLayerModel) -> Arrival:
    """Head wave along the refractor, T_h = u / v2 + (h_s + h_r) cos θc / v1, with its gradient
    (s, s/m); NaN closer to the shot than the critical distance (h_s + h_r) tan θc."""
    u_arr, z_arr = _check_inputs(u, z, source_z, model)
    cos_c, tan_c = np.cos(model.critical_angle), np.tan(model.critical_angle)
    h_s, h_r = source_z - model.refractor_z, z_arr - model.refractor_z
    exists = u_arr >= (h_s + h_r) * tan_c
    time = np.where(exists, u_arr / model.v2 + (h_s + h_r) * cos_c / model.v1, np.nan)
    px = np.where(exists, 1.0 / model.v2, np.nan)
    pz = np.where(exists, cos_c / model.v1, np.nan)

    zero, refractor = np.zeros_like(u_arr), np.full_like(u_arr, model.refractor_z)
    source_leg = _below_surface(
        u_arr, z_arr, zero, np.full_like(u_arr, source_z), zero + h_s * tan_c, refractor
    )
    receiver_leg = _below_surface(u_arr, z_arr, u_arr - h_r * tan_c, refractor, u_arr, z_arr)
    return Arrival(travel_time=time, px=px, pz=pz, ray_valid=exists & source_leg & receiver_leg)


def first_arrivals(
    u: ArrayLike, z: ArrayLike, source_z: float, model: TwoLayerModel
) -> FirstArrivals:
    """First arrival T = min(T_d, T_h) at the receivers of one branch (outward order), with the
    gradient of the wave that arrives first. A tie goes to the direct wave."""
    direct = direct_wave(u, z, source_z, model)
    head = head_wave(u, z, source_z, model)
    refracted = np.isfinite(head.travel_time) & (head.travel_time < direct.travel_time)
    return FirstArrivals(
        travel_time=np.where(refracted, head.travel_time, direct.travel_time),
        px=np.where(refracted, head.px, direct.px),
        pz=np.where(refracted, head.pz, direct.pz),
        refracted=refracted,
        exact=np.where(refracted, head.ray_valid, direct.ray_valid),
        direct=direct,
        head=head,
    )
