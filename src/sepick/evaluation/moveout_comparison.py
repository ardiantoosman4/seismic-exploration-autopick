"""Moveout increments against exact closed-form increments: the M1 comparison.

kinematics.md §3, carried out as approved in docs/experiments/geometry_validation/README.md. For
each pair of adjacent receivers j-1, j of a branch (times in s, slownesses in s/m, lengths in m):

- exact increment ΔT_j = T_j - T_(j-1), from ``kinematics.analytic.first_arrivals``;
- p̄_x = mean of the exact p_x at the two receivers, for every formulation;
- predictions: horizontal p̄_x Δu_j; arc length p̄_x sqrt(Δu_j² + Δz_j²); signed p̄_x Δu_j + p̂_z Δz_j
  with three p̂_z: the mean of the exact p_z (``signed_exact_pz``), the C2 regime value of
  receiver j, 0 if direct and sqrt(1/v1² - 1/v2²) if refracted (``signed_c2``), and the
  least-squares constant of the branch (``signed_c1``);
- residual r_j = predicted - exact.

A pair is usable when the first arrival is exact at both receivers (its ray stays in the top
layer). Its regime is 'direct' or 'refracted' when both receivers share it, else 'crossover'.

Design step 7, the check on a provided gather, is at the end of the module.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from numpy.typing import ArrayLike, NDArray

from sepick.io.geometry import Branch, SpreadGeometry
from sepick.io.picks import ReferenceTimes
from sepick.io.segy_reader import ShotGather
from sepick.kinematics.analytic import FirstArrivals, TwoLayerModel, first_arrivals
from sepick.kinematics.arc_length_moveout import arc_length_increment
from sepick.kinematics.horizontal_moveout import horizontal_increment
from sepick.kinematics.signed_moveout import adjacent_mean, signed_increment

FORMULATIONS = ("horizontal", "arc_length", "signed_exact_pz", "signed_c2", "signed_c1")
SIGNED = ("signed_exact_pz", "signed_c2", "signed_c1")
REGIMES = ("direct", "refracted", "crossover")


@dataclass(frozen=True)
class GaussianFeature:
    """A Gaussian ridge (height > 0) or valley (height < 0) of the surface."""

    centre_m: float
    height_m: float
    sigma_m: float


@dataclass(frozen=True)
class Surface:
    """Surface elevation along the profile coordinate c (m):
    z(c) = slope (c - slope_origin) + A sin(2π c / λ) + Σ h exp(-(c - c0)² / (2σ²))."""

    slope: float = 0.0
    slope_origin_m: float = 0.0
    amplitude_m: float = 0.0
    wavelength_m: float | None = None
    features: tuple[GaussianFeature, ...] = field(default_factory=tuple)

    def elevation(self, c: ArrayLike) -> NDArray[np.float64]:
        c = np.asarray(c, dtype=np.float64)
        z = self.slope * (c - self.slope_origin_m)
        if self.amplitude_m and self.wavelength_m:
            z = z + self.amplitude_m * np.sin(2 * np.pi * c / self.wavelength_m)
        for f in self.features:
            z = z + f.height_m * np.exp(-0.5 * ((c - f.centre_m) / f.sigma_m) ** 2)
        return z


@dataclass(frozen=True)
class BranchComparison:
    """The comparison for one branch. Per-pair arrays have length n - 1 (pair j-1, j)."""

    branch: Branch
    arrivals: FirstArrivals
    exact_increment: NDArray[np.float64]
    predicted: dict[str, NDArray[np.float64]]
    pz_model: dict[str, NDArray[np.float64]]
    """p̂_z used per pair by each signed formulation (s/m)."""
    regime: NDArray[np.str_]
    usable: NDArray[np.bool_]
    pz_c1: float
    """The least-squares constant p̂_z of the branch (s/m)."""

    @property
    def residual(self) -> dict[str, NDArray[np.float64]]:
        """r_j = predicted - exact increment (s), per formulation."""
        return {name: p - self.exact_increment for name, p in self.predicted.items()}

    def first_refracted_u(self) -> float:
        """Horizontal distance of the first receiver with a refracted first arrival (m); NaN if
        none."""
        hits = np.flatnonzero(self.arrivals.refracted)
        return float(self.branch.u[hits[0]]) if hits.size else float("nan")


def pair_regime(refracted: NDArray[np.bool_]) -> NDArray[np.str_]:
    """'direct', 'refracted' or 'crossover' for each pair of adjacent receivers."""
    before, after = refracted[:-1], refracted[1:]
    return np.where(before & after, "refracted", np.where(~before & ~after, "direct", "crossover"))


def best_constant_pz(
    px_mean: NDArray[np.float64],
    du: NDArray[np.float64],
    dz: NDArray[np.float64],
    exact_increment: NDArray[np.float64],
    usable: NDArray[np.bool_],
) -> float:
    """The constant p̂_z minimising Σ (p̄_x Δu + p̂_z Δz - ΔT)² over usable pairs:
    p̂_z = Σ Δz (ΔT - p̄_x Δu) / Σ Δz². 0 when no usable pair changes elevation."""
    dz_u = dz[usable]
    denominator = float(np.sum(dz_u**2))
    if denominator == 0.0:
        return 0.0
    return float(
        np.sum(dz_u * (exact_increment[usable] - px_mean[usable] * du[usable])) / denominator
    )


def compare_branch(branch: Branch, source_z: float, model: TwoLayerModel) -> BranchComparison:
    """Predicted against exact increments for one branch (module docstring)."""
    arrivals = first_arrivals(branch.u, branch.z, source_z, model)
    exact = np.diff(arrivals.travel_time)
    du, dz = branch.du, branch.dz
    px_mean = adjacent_mean(arrivals.px)
    usable = arrivals.exact[:-1] & arrivals.exact[1:]

    pz_refracted = float(np.sqrt(1.0 / model.v1**2 - 1.0 / model.v2**2))
    pz_c1 = best_constant_pz(px_mean, du, dz, exact, usable)
    pz_model = {
        "signed_exact_pz": adjacent_mean(arrivals.pz),
        "signed_c2": np.where(arrivals.refracted[1:], pz_refracted, 0.0),
        "signed_c1": np.full(du.shape, pz_c1),
    }
    predicted = {
        "horizontal": horizontal_increment(px_mean, du),
        "arc_length": arc_length_increment(px_mean, du, dz),
        **{name: signed_increment(px_mean, du, dz, pz_model[name]) for name in SIGNED},
    }
    return BranchComparison(
        branch=branch,
        arrivals=arrivals,
        exact_increment=exact,
        predicted=predicted,
        pz_model=pz_model,
        regime=pair_regime(arrivals.refracted),
        usable=usable,
        pz_c1=pz_c1,
    )


def residual_statistics(residual_s: NDArray[np.float64], threshold_ms: float) -> dict[str, float]:
    """Maximum, 95th percentile and RMS of |r| in ms, the pair count, and whether the 95th
    percentile is within ``threshold_ms``. NaN statistics (and fits None) for no pairs."""
    r_ms = np.abs(np.asarray(residual_s, dtype=np.float64)) * 1e3
    if r_ms.size == 0:
        nan = float("nan")
        return {"n_pairs": 0, "max_abs_ms": nan, "p95_abs_ms": nan, "rms_ms": nan, "fits": None}
    p95 = float(np.percentile(r_ms, 95))
    return {
        "n_pairs": int(r_ms.size),
        "max_abs_ms": float(r_ms.max()),
        "p95_abs_ms": p95,
        "rms_ms": float(np.sqrt(np.mean(r_ms**2))),
        "fits": bool(p95 <= threshold_ms),
    }


def branch_statistics(comparison: BranchComparison, threshold_ms: float) -> dict:
    """Statistics per regime and formulation over usable pairs, with counts and the crossover."""
    regimes = {}
    for regime in REGIMES:
        selected = comparison.usable & (comparison.regime == regime)
        regimes[regime] = {
            name: residual_statistics(r[selected], threshold_ms)
            for name, r in comparison.residual.items()
        }
    return {
        "n_receivers": len(comparison.branch),
        "n_pairs": int(comparison.usable.size),
        "n_pairs_excluded": int(np.count_nonzero(~comparison.usable)),
        "first_refracted_u_m": comparison.first_refracted_u(),
        "pz_c1_s_per_m": comparison.pz_c1,
        "regimes": regimes,
    }


def formulation_spread(comparison: BranchComparison) -> float:
    """Largest difference between the formulations' predictions for any pair (s): 0 when they
    all agree, as they must on a flat surface."""
    stacked = np.vstack(list(comparison.predicted.values()))
    if stacked.shape[1] == 0:
        return 0.0
    return float(np.max(stacked.max(axis=0) - stacked.min(axis=0)))


def exact_pz_head_residual(comparison: BranchComparison) -> float:
    """Largest |r| of the signed formulation with exact p_z over usable refracted pairs (s); 0
    when there are none. The head-wave time is linear in u and z_r, so this must be 0."""
    selected = comparison.usable & (comparison.regime == "refracted")
    r = comparison.residual["signed_exact_pz"][selected]
    return float(np.max(np.abs(r))) if r.size else 0.0


# --- check on a provided gather (design step 7) -------------------------------------------------


def acquisition_deviation(
    gather: ShotGather,
    first_x: float,
    spacing: float,
    receiver_z: float,
    source_x: float,
    source_z: float,
) -> dict[str, float]:
    """Largest differences (m) between the geometry read from a gather and a known regular line
    along X: receiver i at first_x + i * spacing, y = 0, elevation receiver_z."""
    expected_x = first_x + spacing * np.arange(gather.n_traces)
    return {
        "n_receivers": gather.n_traces,
        "max_receiver_x_error_m": float(np.max(np.abs(gather.receiver_x - expected_x))),
        "max_receiver_y_m": float(np.max(np.abs(gather.receiver_y))),
        "max_receiver_z_error_m": float(np.max(np.abs(gather.receiver_z - receiver_z))),
        "source_x_error_m": abs(gather.source_x - source_x),
        "source_y_m": abs(gather.source_y),
        "source_z_error_m": abs(gather.source_z - source_z),
    }


def reference_agreement(
    gather: ShotGather,
    geometry: SpreadGeometry,
    reference: ReferenceTimes,
    model: TwoLayerModel,
) -> dict[str, float]:
    """Largest |reference - closed-form first arrival| (ms) over every receiver of the gather,
    including receivers at the shot, and the number of receivers without a reference time."""
    closed_form = np.full(gather.n_traces, np.nan)
    for branch in (geometry.left, geometry.right):
        if len(branch):
            closed_form[branch.index] = first_arrivals(
                branch.u, branch.z, geometry.source_z, model
            ).travel_time
    for i in geometry.at_source:
        u = np.array([abs(geometry.signed_offset[i])])
        z = gather.receiver_z[i : i + 1]
        closed_form[i] = first_arrivals(u, z, geometry.source_z, model).travel_time[0]
    times = reference.lookup(gather.shot_id, gather.receiver_id)
    has = np.isfinite(times)
    difference_ms = np.abs(times[has] - closed_form[has]) * 1e3
    return {
        "n_with_reference": int(np.count_nonzero(has)),
        "n_without_reference": int(np.count_nonzero(~has)),
        "max_abs_difference_ms": float(difference_ms.max()) if difference_ms.size else float("nan"),
    }


def summarise_fits(branch_stats: list[dict]) -> dict[str, dict[str, dict[str, int]]]:
    """For each regime and formulation, over branches that have pairs of that regime: how many
    there are and in how many the formulation fits (95th percentile within the threshold)."""
    summary: dict[str, dict[str, dict[str, int]]] = {}
    for regime in REGIMES:
        summary[regime] = {}
        for name in FORMULATIONS:
            entries = [s["regimes"][regime][name] for s in branch_stats]
            with_pairs = [e for e in entries if e["n_pairs"] > 0]
            summary[regime][name] = {
                "branches": len(with_pairs),
                "fits": sum(1 for e in with_pairs if e["fits"]),
            }
    return summary
