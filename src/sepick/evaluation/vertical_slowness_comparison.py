"""Vertical-slowness models against exact closed-form increments: the M3 crossover comparison.

Carried out as approved in docs/experiments/crossover/README.md (kinematic part). For each pair of
adjacent receivers j-1, j of a branch (times in s, slownesses in s/m, lengths in m):

- exact increment ΔT_j = T_j - T_(j-1), from ``kinematics.analytic.first_arrivals``;
- p̄_x = mean of the exact p_x at the two receivers;
- predicted ΔT_j = p̄_x Δu_j + p̂_z,j Δz_j, with the pair value p̂_z,j from
  ``kinematics.vertical_slowness`` (C1, C2a, C2b, and C3b from amendment 1, R-004), for each
  parameter case: exact, estimated and perturbed;
- residual r_j = predicted - exact.

Usable pairs and regimes are those of the M1 comparison (``moveout_comparison``). The estimates
use only receivers whose first arrival is exact: elsewhere the closed-form p_x is not the
arrival's.

Design step 6, the check on a provided gather, is at the end of the module.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
from numpy.typing import ArrayLike, NDArray

from sepick.evaluation.moveout_comparison import REGIMES, pair_regime, residual_statistics
from sepick.io.geometry import Branch
from sepick.kinematics.analytic import FirstArrivals, TwoLayerModel, first_arrivals
from sepick.kinematics.signed_moveout import adjacent_mean, signed_increment
from sepick.kinematics.vertical_slowness import (
    DIRECT_MODELS,
    MODELS,
    SlownessParameters,
    estimate_parameters,
    estimate_v1,
    pair_vertical_slowness,
    pair_vertical_slowness_direct,
)

PERTURBATIONS = ("v1_low", "v1_high", "v2_low", "v2_high", "uc_nearer", "uc_farther")
CASES = ("exact", "estimated", *PERTURBATIONS)
COUNTED_REGIMES = ("direct", "refracted")
"""Regimes that decide whether a model passes; crossover pairs are reported only."""


def perturbed_parameters(
    estimated: SlownessParameters, velocity_fraction: float, crossover_shift_m: float
) -> dict[str, SlownessParameters]:
    """One change at a time from the estimate: v1 and v2 times (1 ∓ fraction), u_c moved
    ``crossover_shift_m`` nearer the shot and farther from it."""
    low, high = 1.0 - velocity_fraction, 1.0 + velocity_fraction
    return {
        "v1_low": replace(estimated, v1=estimated.v1 * low),
        "v1_high": replace(estimated, v1=estimated.v1 * high),
        "v2_low": replace(estimated, v2=estimated.v2 * low),
        "v2_high": replace(estimated, v2=estimated.v2 * high),
        "uc_nearer": replace(estimated, u_crossover=estimated.u_crossover - crossover_shift_m),
        "uc_farther": replace(estimated, u_crossover=estimated.u_crossover + crossover_shift_m),
    }


@dataclass(frozen=True)
class ModelComparison:
    """The comparison for one branch. Per-pair arrays have length n - 1 (pair j-1, j)."""

    branch: Branch
    source_z: float
    arrivals: FirstArrivals
    exact_increment: NDArray[np.float64]
    regime: NDArray[np.str_]
    usable: NDArray[np.bool_]
    parameters: dict[str, SlownessParameters]
    """Parameters per case."""
    pz_model: dict[str, dict[str, NDArray[np.float64]]]
    """p̂_z,j for each pair (s/m), per case and model."""
    predicted: dict[str, dict[str, NDArray[np.float64]]]
    """Predicted increment per pair (s), per case and model."""

    def residual(self, case: str) -> dict[str, NDArray[np.float64]]:
        """r_j = predicted - exact increment (s), per model, for one parameter case."""
        return {m: p - self.exact_increment for m, p in self.predicted[case].items()}

    def first_refracted_u(self) -> float:
        """Horizontal distance of the first receiver with a refracted first arrival (m); NaN if
        none."""
        hits = np.flatnonzero(self.arrivals.refracted)
        return float(self.branch.u[hits[0]]) if hits.size else float("nan")


def compare_models(
    branch: Branch,
    source_z: float,
    model: TwoLayerModel,
    velocity_fraction: float,
    crossover_shift_receivers: int,
) -> ModelComparison:
    """Predicted against exact increments for one branch, for every model and case (module
    docstring). The u_c shift is ``crossover_shift_receivers`` times the median receiver interval
    of the branch."""
    arrivals = first_arrivals(branch.u, branch.z, source_z, model)
    if not np.any(arrivals.refracted):
        raise ValueError(f"The {branch.side} branch has no refracted first arrival to compare.")
    exact = np.diff(arrivals.travel_time)
    px_mean = adjacent_mean(arrivals.px)
    estimated = estimate_parameters(branch.u, np.where(arrivals.exact, arrivals.px, np.nan))
    spacing = float(np.median(branch.du))
    exact_crossover = float(branch.u[np.flatnonzero(arrivals.refracted)[0]])
    parameters = {
        "exact": SlownessParameters(model.v1, model.v2, u_crossover=exact_crossover),
        "estimated": estimated,
        **perturbed_parameters(estimated, velocity_fraction, crossover_shift_receivers * spacing),
    }
    pz_model: dict[str, dict[str, NDArray[np.float64]]] = {}
    predicted: dict[str, dict[str, NDArray[np.float64]]] = {}
    for case, p in parameters.items():
        pz_model[case] = {
            m: pair_vertical_slowness(m, branch.u, branch.z, source_z, p) for m in MODELS
        }
        predicted[case] = {
            m: signed_increment(px_mean, branch.du, branch.dz, pz)
            for m, pz in pz_model[case].items()
        }
    return ModelComparison(
        branch=branch,
        source_z=source_z,
        arrivals=arrivals,
        exact_increment=exact,
        regime=pair_regime(arrivals.refracted),
        usable=arrivals.exact[:-1] & arrivals.exact[1:],
        parameters=parameters,
        pz_model=pz_model,
        predicted=predicted,
    )


def parameter_record(parameters: SlownessParameters) -> dict[str, float]:
    return {
        "v1_m_per_s": parameters.v1,
        "v2_m_per_s": parameters.v2,
        "u_crossover_m": parameters.u_crossover,
        "pz_refracted_s_per_m": parameters.pz_refracted,
    }


def estimate_errors(comparison: ModelComparison) -> dict[str, float]:
    """Relative errors of the estimated v1 and v2, and the u_c error (m), against the exact case."""
    exact, estimated = comparison.parameters["exact"], comparison.parameters["estimated"]
    return {
        "v1_relative": estimated.v1 / exact.v1 - 1.0,
        "v2_relative": estimated.v2 / exact.v2 - 1.0,
        "u_crossover_m": estimated.u_crossover - exact.u_crossover,
    }


def gradient_regularity(comparison: ModelComparison) -> dict[str, dict[str, float]]:
    """For direct and refracted receivers with an exact first arrival: the range and standard
    deviation of the exact p_z (s/m), and the number of sign changes along the branch (V5 §4.4,
    "highly irregular gradient")."""
    arrivals = comparison.arrivals
    result = {}
    for regime, selected in (("direct", ~arrivals.refracted), ("refracted", arrivals.refracted)):
        pz = arrivals.pz[selected & arrivals.exact]
        signs = np.sign(pz[pz != 0])
        result[regime] = {
            "n_receivers": int(pz.size),
            "range_s_per_m": float(np.ptp(pz)) if pz.size else float("nan"),
            "std_s_per_m": float(np.std(pz)) if pz.size else float("nan"),
            "sign_changes": int(np.count_nonzero(np.diff(signs))),
        }
    return result


def model_statistics(comparison: ModelComparison, threshold_ms: float) -> dict:
    """Statistics per case, regime and model over usable pairs, with the parameters, the errors of
    the estimate, the gradient regularity and the crossover."""
    cases = {}
    for case in CASES:
        residual = comparison.residual(case)
        cases[case] = {
            regime: {
                m: residual_statistics(
                    r[comparison.usable & (comparison.regime == regime)], threshold_ms
                )
                for m, r in residual.items()
            }
            for regime in REGIMES
        }
    return {
        "n_receivers": len(comparison.branch),
        "n_pairs": int(comparison.usable.size),
        "n_pairs_excluded": int(np.count_nonzero(~comparison.usable)),
        "first_refracted_u_m": comparison.first_refracted_u(),
        "parameters": {case: parameter_record(p) for case, p in comparison.parameters.items()},
        "estimate_errors": estimate_errors(comparison),
        "gradient_regularity": gradient_regularity(comparison),
        "cases": cases,
    }


def c2b_exact_deviation(comparison: ModelComparison) -> float:
    """Largest |p̂_z - p_z| (s/m) of C2b with exact parameters at receiver j of the usable direct
    and refracted pairs, where p_z is the exact value at j (direct) or p_z,r (refracted). The
    formulas are those of kinematics.md §2, so this must be 0 up to rounding."""
    return _exact_deviation(comparison, "C2b", comparison.arrivals.pz[1:])


def c3b_exact_deviation(comparison: ModelComparison) -> float:
    """Largest |p̄_z,j - (p_z,j-1 + p_z,j) / 2| (s/m) of C3b with exact parameters over the usable
    direct and refracted pairs, with p_z the exact values (amendment 1): 0 up to rounding."""
    return _exact_deviation(comparison, "C3b", adjacent_mean(comparison.arrivals.pz))


def _exact_deviation(comparison: ModelComparison, model: str, expected: NDArray) -> float:
    selected = comparison.usable & np.isin(comparison.regime, COUNTED_REGIMES)
    deviation = np.abs(comparison.pz_model["exact"][model] - expected)[selected]
    return float(deviation.max()) if deviation.size else 0.0


def model_spread(comparison: ModelComparison) -> float:
    """Largest difference between the models' predictions for any pair and case (s): 0 on a flat
    surface, where Δz = 0."""
    spread = 0.0
    for predicted in comparison.predicted.values():
        stacked = np.vstack(list(predicted.values()))
        if stacked.shape[1]:
            spread = max(spread, float(np.max(stacked.max(axis=0) - stacked.min(axis=0))))
    return spread


def summarise_model_fits(branch_stats: list[dict]) -> dict[str, dict[str, dict[str, dict]]]:
    """For each case, regime and model, over branches that have usable pairs of that regime: how
    many there are and in how many the model fits (95th percentile within the threshold)."""
    summary: dict[str, dict[str, dict[str, dict]]] = {}
    for case in CASES:
        summary[case] = {}
        for regime in REGIMES:
            summary[case][regime] = {}
            for m in MODELS:
                entries = [s["cases"][case][regime][m] for s in branch_stats]
                with_pairs = [e for e in entries if e["n_pairs"] > 0]
                summary[case][regime][m] = {
                    "branches": len(with_pairs),
                    "fits": sum(1 for e in with_pairs if e["fits"]),
                }
    return summary


def _fraction(entry: dict[str, int]) -> float:
    return entry["fits"] / entry["branches"] if entry["branches"] else float("nan")


def decide(
    summary: dict,
    pass_fraction: float,
    robust_fraction: float,
    robustness_regimes: tuple[str, ...] = COUNTED_REGIMES,
) -> dict:
    """The design's decision rule. A model passes when, with estimated parameters, it fits at
    least ``pass_fraction`` of the branches in each counted regime; it is robust when it fits at
    least ``robust_fraction`` of them under every perturbation, in each of
    ``robustness_regimes`` (both counted regimes in the approved design; direct only from
    amendment 1, R-004). The worst perturbation is reported for both counted regimes. The
    selected model is the first, in the order of MODELS, that passes and is robust; None if no
    model does."""
    models = {}
    for m in MODELS:
        estimated = {r: _fraction(summary["estimated"][r][m]) for r in COUNTED_REGIMES}
        worst = {}
        for r in COUNTED_REGIMES:
            fractions = {case: _fraction(summary[case][r][m]) for case in PERTURBATIONS}
            case = min(fractions, key=lambda c: fractions[c])
            worst[r] = {"case": case, "fraction": fractions[case]}
        models[m] = {
            "estimated_fraction": estimated,
            "worst_perturbation": worst,
            "passes": all(f >= pass_fraction for f in estimated.values()),
            "robust": all(worst[r]["fraction"] >= robust_fraction for r in robustness_regimes),
        }
    selected = next((m for m in MODELS if models[m]["passes"] and models[m]["robust"]), None)
    return {
        "pass_fraction": pass_fraction,
        "robust_fraction": robust_fraction,
        "robustness_regimes": list(robustness_regimes),
        "models": models,
        "selected": selected,
    }


# --- check on a provided gather (design step 6; amendment 2, R-005) -----------------------------

DIRECT_PATH = "direct"
ALONG_SURFACE_PATH = "direct along the surface"
REFRACTED_PREFIX = "refracted"
PROVIDED_REGIMES = (*REGIMES, "direct_straight", "direct_along_surface")
"""Regimes of a provided branch with reference paths: direct pairs are also split into straight
and along the surface (either receiver's path runs along the surface)."""


class SlownessRequiredError(ValueError):
    """A provided branch that is not flat has no reference slowness: p_x cannot be obtained."""


def path_kind(label: str) -> str:
    """'straight', 'along_surface', 'refracted' or 'other' for a reference path label
    (data/README.md, *Optional slowness and path columns*). 'other' covers a transmitted path
    (one that enters only layers above the source's) and an empty label."""
    text = label.strip()
    if text == DIRECT_PATH:
        return "straight"
    if text == ALONG_SURFACE_PATH:
        return "along_surface"
    if text.startswith(REFRACTED_PREFIX):
        return "refracted"
    return "other"


def path_pair_regimes(kinds: list[str]) -> dict[str, NDArray[np.bool_]]:
    """Masks over the pairs of adjacent receivers, by the kinds of :func:`path_kind`: 'direct'
    (both direct), 'refracted' (both refracted), 'crossover' (one direct, one refracted), and
    the direct pairs split into 'direct_straight' and 'direct_along_surface'. A pair with an
    'other' receiver is in none of them."""
    kind = np.asarray(kinds)
    direct = np.isin(kind, ("straight", "along_surface"))
    refracted = kind == "refracted"
    along = kind == "along_surface"
    both_direct = direct[:-1] & direct[1:]
    return {
        "direct": both_direct,
        "refracted": refracted[:-1] & refracted[1:],
        "crossover": (direct[:-1] & refracted[1:]) | (refracted[:-1] & direct[1:]),
        "direct_straight": both_direct & ~(along[:-1] | along[1:]),
        "direct_along_surface": both_direct & (along[:-1] | along[1:]),
    }


def branch_px(side: str, dtdx_s_per_m: ArrayLike) -> NDArray[np.float64]:
    """p_x = ∂T/∂u (s/m) on a branch from ∂T/∂x along the profile: u grows with x on the right
    of the shot and against it on the left (notation.md)."""
    dtdx = np.asarray(dtdx_s_per_m, dtype=np.float64)
    if side == "right":
        return dtdx
    if side == "left":
        return -dtdx
    raise ValueError(f"Unknown branch side {side!r}: expected 'left' or 'right'.")


def central_difference_px(u: ArrayLike, t: ArrayLike) -> NDArray[np.float64]:
    """p_x at each receiver (s/m) from times t (s) at horizontal distances u (m):
    (t_(j+1) - t_(j-1)) / (u_(j+1) - u_(j-1)) inside the branch, one-sided at its two ends.
    This is p_x = ∂T/∂u only when the receivers share one elevation (R-005)."""
    u_arr = np.asarray(u, dtype=np.float64)
    t_arr = np.asarray(t, dtype=np.float64)
    if u_arr.shape != t_arr.shape or u_arr.size < 2:
        raise ValueError("u and t must be 1D arrays of equal length, with at least 2 receivers.")
    px = np.empty_like(t_arr)
    px[0] = (t_arr[1] - t_arr[0]) / (u_arr[1] - u_arr[0])
    px[-1] = (t_arr[-1] - t_arr[-2]) / (u_arr[-1] - u_arr[-2])
    px[1:-1] = (t_arr[2:] - t_arr[:-2]) / (u_arr[2:] - u_arr[:-2])
    return px


def _abs_statistics(values: NDArray[np.float64]) -> dict[str, float | int]:
    """Pair count, 95th percentile and maximum of |values| (NaN for no pairs)."""
    a = np.abs(values)
    if a.size == 0:
        return {"n_pairs": 0, "p95_abs": float("nan"), "max_abs": float("nan")}
    p95, largest = float(np.percentile(a, 95)), float(a.max())
    return {"n_pairs": int(a.size), "p95_abs": p95, "max_abs": largest}


def reference_branch_statistics(
    branch: Branch,
    source_z: float,
    times_s: ArrayLike,
    threshold_ms: float,
    dtdx_s_per_m: ArrayLike | None = None,
    dtdz_s_per_m: ArrayLike | None = None,
    paths: list[str] | tuple[str, ...] | None = None,
) -> dict:
    """Predicted against reference increments for one branch of a provided gather, per model,
    with the parameters estimated from p_x (kinematics.md §5.2).

    ``times_s`` holds the reference time of each receiver of the branch (s; NaN where there is
    none). ``dtdx_s_per_m`` and ``dtdz_s_per_m`` are the reference travel-time gradient ∂T/∂x and
    ∂T/∂z (z the elevation), and ``paths`` the reference path labels, per receiver. Receivers
    without a time, or without a slowness when slownesses are given, are left out.

    - p_x: from ∂T/∂x (:func:`branch_px`); without it, the central difference of the times, which
      is p_x only on a flat branch. A branch that is not flat raises SlownessRequiredError.
    - Regimes: from the paths (:func:`path_pair_regimes`); without them, from the estimated u_c.
    - When the paths show no refracted arrival, only v1 is estimated and every receiver lies
      before u_c: C2a, C2b and C3b are scored, and C1, which needs v2, is not applicable
      (amendment 2, deviation 1). Without paths, such a branch makes ``estimate_parameters``
      raise ValueError, as before.
    - With the reference slowness, also the signed formulation with the reference p̄_x and
      p̄_z,j (the validity check of amendment 2) and each model's |p̂_z,j - p̄_z,j| (s/m)."""
    times = np.asarray(times_s, dtype=np.float64)
    has_slowness = dtdx_s_per_m is not None and dtdz_s_per_m is not None
    keep = np.isfinite(times)
    if has_slowness:
        dtdx = np.asarray(dtdx_s_per_m, dtype=np.float64)
        dtdz = np.asarray(dtdz_s_per_m, dtype=np.float64)
        keep &= np.isfinite(dtdx) & np.isfinite(dtdz)
    u, z, t = branch.u[keep], branch.z[keep], times[keep]
    if has_slowness:
        px = branch_px(branch.side, dtdx[keep])
        pz_reference = dtdz[keep]
    else:
        if np.ptp(z) > 0.0:
            raise SlownessRequiredError(
                f"The {branch.side} branch is not flat (elevations span {np.ptp(z):.3g} m), so "
                "the slope of the reference times is not p_x. Give the reference file the "
                "travel-time gradient columns (data/README.md, *Optional slowness and path "
                "columns*)."
            )
        px = central_difference_px(u, t)
        pz_reference = None
    kinds = None
    if paths is not None:
        kinds = [path_kind(label) for label, k in zip(paths, keep, strict=True) if k]
    no_refraction = kinds is not None and "refracted" not in kinds
    if no_refraction:
        v1 = estimate_v1(px)
        models = DIRECT_MODELS
        pz_model = {m: pair_vertical_slowness_direct(m, u, z, source_z, v1) for m in models}
        record: dict = {
            "v1_m_per_s": v1,
            "v2_m_per_s": None,
            "u_crossover_m": None,
            "pz_refracted_s_per_m": None,
        }
    else:
        parameters = estimate_parameters(u, px)
        models = MODELS
        pz_model = {m: pair_vertical_slowness(m, u, z, source_z, parameters) for m in models}
        record = parameter_record(parameters)
    if kinds is None:
        masks = {name: pair_regime(u >= parameters.u_crossover) == name for name in REGIMES}
    else:
        masks = path_pair_regimes(kinds)
    reference_increment = np.diff(t)
    px_mean, du, dz = adjacent_mean(px), np.diff(u), np.diff(z)
    residual = {
        m: signed_increment(px_mean, du, dz, pz_model[m]) - reference_increment for m in models
    }
    stacked = np.vstack([residual[m] for m in models])
    result: dict = {
        "n_receivers": int(keep.sum()),
        "n_receivers_without_reference": int(np.count_nonzero(~keep)),
        "parameters": record,
        "model_spread_ms": float(np.max(np.ptp(stacked, axis=0))) * 1e3,
        "all_pairs": {m: residual_statistics(r, threshold_ms) for m, r in residual.items()},
        "regimes": {
            name: {m: residual_statistics(r[mask], threshold_ms) for m, r in residual.items()}
            for name, mask in masks.items()
        },
        "px_source": "reference slowness" if has_slowness else "central difference",
        "regime_source": "estimated u_crossover" if paths is None else "reference paths",
    }
    if no_refraction:
        result["refracted_regime"] = "none in the reference paths: v1 only (deviation 1)"
        result["models_not_applicable"] = {
            m: "needs v2 (p_z,r), and the branch has no refracted arrival"
            for m in MODELS
            if m not in models
        }
    if kinds is not None:
        refracted_u = u[np.asarray(kinds) == "refracted"]
        result["first_refracted_u_m"] = float(refracted_u.min()) if refracted_u.size else None
        result["n_receivers_by_path"] = {
            kind: kinds.count(kind) for kind in ("straight", "along_surface", "refracted", "other")
        }
        result["n_pairs_unclassified"] = int(
            np.count_nonzero(~(masks["direct"] | masks["refracted"] | masks["crossover"]))
        )
    if pz_reference is not None:
        pz_pair_reference = adjacent_mean(pz_reference)
        reference_residual = signed_increment(px_mean, du, dz, pz_pair_reference) - (
            reference_increment
        )
        result["reference_slowness"] = {
            name: residual_statistics(reference_residual[mask], threshold_ms)
            for name, mask in masks.items()
        }
        result["pz_deviation_s_per_m"] = {
            name: {m: _abs_statistics(pz_model[m][mask] - pz_pair_reference[mask]) for m in models}
            for name, mask in masks.items()
        }
    return result
