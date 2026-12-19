"""The M3 crossover comparison (crossover design): cases, checks, decision rule, provided gather."""

from __future__ import annotations

import numpy as np
import pytest

from sepick.evaluation.moveout_comparison import GaussianFeature, Surface
from sepick.evaluation.vertical_slowness_comparison import (
    CASES,
    SlownessRequiredError,
    branch_px,
    c2b_exact_deviation,
    c3b_exact_deviation,
    central_difference_px,
    compare_models,
    decide,
    gradient_regularity,
    model_spread,
    model_statistics,
    path_kind,
    path_pair_regimes,
    perturbed_parameters,
    reference_branch_statistics,
    summarise_model_fits,
)
from sepick.io.geometry import Branch, split_branches
from sepick.kinematics.analytic import TwoLayerModel, first_arrivals
from sepick.kinematics.vertical_slowness import MODELS, SlownessParameters

MODEL = TwoLayerModel(v1=1500.0, v2=2500.0, refractor_z=-300.0)


def right_branch(surface: Surface, spacing: float = 10.0):  # noqa: ANN201
    c = np.arange(0.0, 4000.0 + spacing / 2, spacing)
    z = surface.elevation(c)
    _, right, _ = split_branches(c, z, np.ones(c.size, bool), 2000.0)
    return right, float(surface.elevation(2000.0)) - 10.0


def test_perturbations_change_one_parameter_each() -> None:
    estimate = SlownessParameters(1500.0, 2500.0, 1200.0)
    p = perturbed_parameters(estimate, 0.05, 20.0)
    assert (p["v1_low"].v1, p["v1_high"].v1) == pytest.approx((1425.0, 1575.0))
    assert (p["v2_low"].v2, p["v2_high"].v2) == pytest.approx((2375.0, 2625.0))
    assert (p["uc_nearer"].u_crossover, p["uc_farther"].u_crossover) == (1180.0, 1220.0)
    assert p["v1_low"].v2 == 2500.0 and p["uc_nearer"].v1 == 1500.0


def test_flat_surface_models_agree_and_estimates_hold() -> None:
    branch, source_z = right_branch(Surface())
    comparison = compare_models(branch, source_z, MODEL, 0.05, 2)
    assert set(comparison.predicted) == set(CASES)
    assert model_spread(comparison) == 0.0
    assert c2b_exact_deviation(comparison) <= 1e-15
    stats = model_statistics(comparison, 0.25)
    errors = stats["estimate_errors"]
    assert abs(errors["v1_relative"]) < 1e-4 and abs(errors["v2_relative"]) < 1e-12
    assert errors["u_crossover_m"] == 0.0
    assert stats["gradient_regularity"]["direct"]["sign_changes"] == 0
    assert stats["gradient_regularity"]["refracted"]["range_s_per_m"] == 0.0


def test_c2b_exact_on_a_ridge_and_valley() -> None:
    surface = Surface(
        features=(
            GaussianFeature(centre_m=2400.0, height_m=40.0, sigma_m=60.0),
            GaussianFeature(centre_m=2700.0, height_m=-40.0, sigma_m=60.0),
        )
    )
    branch, source_z = right_branch(surface)
    comparison = compare_models(branch, source_z, MODEL, 0.05, 2)
    assert c2b_exact_deviation(comparison) <= 1e-15
    # Positive near the shot and on the ridge, negative in the valley; receivers beyond the valley
    # have no exact arrival (the straight ray runs through the air), so one sign change is left.
    assert gradient_regularity(comparison)["direct"]["sign_changes"] == 1
    refracted = comparison.usable & (comparison.regime == "refracted")
    for m in MODELS:  # every model uses p_z,r beyond u_c, which is exact for the head wave
        residual = comparison.residual("exact")[m][refracted]
        assert np.max(np.abs(residual)) < 1e-12
    assert model_spread(comparison) > 0


def test_compare_models_needs_a_refracted_arrival() -> None:
    branch, source_z = right_branch(Surface())
    short = type(branch)(
        side=branch.side,
        index=branch.index[:20],
        u=branch.u[:20],
        z=branch.z[:20],
        valid=branch.valid[:20],
    )
    with pytest.raises(ValueError, match="no refracted first arrival"):
        compare_models(short, source_z, MODEL, 0.05, 2)


def _stats(fits: dict[str, dict[str, dict[str, bool]]]) -> dict:
    """Branch statistics in which model m fits regime r in case c when fits[c][r][m]."""
    entry = {"n_pairs": 3, "max_abs_ms": 0.0, "p95_abs_ms": 0.0, "rms_ms": 0.0}
    return {
        "cases": {
            c: {
                r: {m: {**entry, "fits": fits[c][r][m]} for m in MODELS}
                for r in ("direct", "refracted", "crossover")
            }
            for c in CASES
        }
    }


def test_decision_takes_the_first_model_that_passes_and_is_robust() -> None:
    def branch(c1: bool, c2a: bool, c2a_perturbed: bool, c2b: bool) -> dict:
        fits = {}
        for c in CASES:
            c2a_fit = c2a if c in ("exact", "estimated") else c2a_perturbed
            row = {"C1": c1, "C2a": c2a_fit, "C2b": c2b, "C3b": c2b}
            fits[c] = {r: row for r in ("direct", "refracted", "crossover")}
        return _stats(fits)

    # C1 fails, C2a passes but fails under perturbation in 2 of 10 branches, C2b fits throughout.
    stats = [branch(False, True, True, True)] * 8 + [branch(False, True, False, True)] * 2
    decision = decide(summarise_model_fits(stats), 0.95, 0.90)
    assert not decision["models"]["C1"]["passes"]
    assert decision["models"]["C2a"]["passes"] and not decision["models"]["C2a"]["robust"]
    assert decision["models"]["C2a"]["worst_perturbation"]["direct"]["fraction"] == 0.8
    assert decision["selected"] == "C2b"

    none = decide(summarise_model_fits([branch(False, False, False, False)]), 0.95, 0.90)
    assert none["selected"] is None


def test_central_difference_px() -> None:
    u = np.array([0.0, 10.0, 20.0, 30.0])
    t = 1e-6 * u**2 + 4e-4 * u
    np.testing.assert_allclose(
        central_difference_px(u, t), [4.1e-4, 4.2e-4, 4.4e-4, 4.5e-4], rtol=1e-12
    )
    with pytest.raises(ValueError, match="at least 2 receivers"):
        central_difference_px(u[:1], t[:1])


def test_reference_branch_on_closed_form_times() -> None:
    branch, source_z = right_branch(Surface())
    times = first_arrivals(branch.u, branch.z, source_z, MODEL).travel_time.copy()
    times[5] = np.nan
    result = reference_branch_statistics(branch, source_z, times, 0.25)
    assert result["n_receivers_without_reference"] == 1
    assert result["model_spread_ms"] == 0.0
    assert result["parameters"]["v2_m_per_s"] == pytest.approx(2500.0)
    # The central difference at the first refracted receiver straddles the kink of the travel
    # time, so that one pair is off by about half the slowness jump times Δu / 2; the rest are
    # exact.
    refracted = result["regimes"]["refracted"]["C1"]
    assert refracted["p95_abs_ms"] < 1e-9 < refracted["max_abs_ms"]
    assert result["all_pairs"]["C2b"]["n_pairs"] == len(branch) - 2


UNDULATING = Surface(amplitude_m=5.0, wavelength_m=2000.0)


def both_branches(surface: Surface, spacing: float = 10.0):  # noqa: ANN201
    c = np.arange(0.0, 4000.0 + spacing / 2, spacing)
    left, right, _ = split_branches(c, surface.elevation(c), np.ones(c.size, bool), 2000.0)
    return left, right, float(surface.elevation(2000.0)) - 10.0


def closed_form_reference(branch, source_z: float):  # noqa: ANN001, ANN201
    """Times, ∂T/∂x, ∂T/∂z and path labels as a reference file would give them: ∂T/∂x is the
    opposite of p_x on the left of the shot, and branch_px turns it back."""
    arrivals = first_arrivals(branch.u, branch.z, source_z, MODEL)
    paths = ["refracted through layer 'r'" if r else "direct" for r in arrivals.refracted]
    return arrivals, branch_px(branch.side, arrivals.px), arrivals.pz, paths


def test_branch_px_follows_the_side() -> None:
    dtdx = np.array([-4e-4, 5e-4])
    np.testing.assert_array_equal(branch_px("right", dtdx), dtdx)
    np.testing.assert_array_equal(branch_px("left", dtdx), -dtdx)
    with pytest.raises(ValueError, match="left' or 'right"):
        branch_px("centre", dtdx)


def test_path_kinds_and_pair_regimes() -> None:
    labels = [
        "direct",
        "direct along the surface",
        "refracted through layer 'b'",
        "transmitted through layer 'a'",
        " ",
    ]
    assert [path_kind(label) for label in labels] == [
        "straight",
        "along_surface",
        "refracted",
        "other",
        "other",
    ]
    kinds = ["straight", "straight", "along_surface", "refracted", "refracted", "other", "straight"]
    masks = path_pair_regimes(kinds)
    assert masks["direct"].tolist() == [True, True, False, False, False, False]
    assert masks["direct_straight"].tolist() == [True, False, False, False, False, False]
    assert masks["direct_along_surface"].tolist() == [False, True, False, False, False, False]
    assert masks["crossover"].tolist() == [False, False, True, False, False, False]
    assert masks["refracted"].tolist() == [False, False, False, True, False, False]


@pytest.mark.parametrize("side", ["left", "right"])
def test_reference_branch_with_reference_slowness(side: str) -> None:
    left, right, source_z = both_branches(UNDULATING)
    branch = left if side == "left" else right
    arrivals, dtdx, pz, paths = closed_form_reference(branch, source_z)
    times = arrivals.travel_time.copy()
    dtdx[3] = np.nan  # a receiver without a slowness is left out, like one without a time

    result = reference_branch_statistics(branch, source_z, times, 0.25, dtdx, pz, paths)

    assert result["px_source"] == "reference slowness"
    assert result["regime_source"] == "reference paths"
    assert result["n_receivers_without_reference"] == 1
    assert result["first_refracted_u_m"] == pytest.approx(branch.u[arrivals.refracted].min())
    assert result["n_receivers_by_path"]["refracted"] == int(arrivals.refracted.sum())
    for regime in ("direct", "refracted"):
        assert result["reference_slowness"][regime]["fits"]
        assert result["regimes"][regime]["C3b"]["fits"]
    assert result["regimes"]["direct_along_surface"]["C3b"]["n_pairs"] == 0
    assert result["pz_deviation_s_per_m"]["refracted"]["C2b"]["max_abs"] < 1e-5

    # With the other sign every p_x is negative, and the estimate refuses the branch.
    with pytest.raises(ValueError, match="no refracted regime"):
        reference_branch_statistics(branch, source_z, times, 0.25, -dtdx, pz, paths)


def test_branch_without_refraction_is_scored_with_v1_only() -> None:
    # Amendment 2, deviation 1: a branch whose reference paths are all direct is scored with
    # v1 alone; C1 needs v2 and is not applicable. Without paths it is refused, as before.
    left, right, source_z = both_branches(UNDULATING)
    near = Branch(
        side="right",
        index=right.index[:40],
        u=right.u[:40],
        z=right.z[:40],
        valid=right.valid[:40],
    )
    arrivals, dtdx, pz, paths = closed_form_reference(near, source_z)
    assert not arrivals.refracted.any()

    result = reference_branch_statistics(
        near, source_z, arrivals.travel_time, 0.25, dtdx, pz, paths
    )

    assert result["parameters"]["v2_m_per_s"] is None
    assert result["parameters"]["v1_m_per_s"] == pytest.approx(1500.0, rel=0.01)
    assert set(result["models_not_applicable"]) == {"C1"}
    assert set(result["regimes"]["direct"]) == {"C2a", "C2b", "C3b"}
    assert result["regimes"]["direct"]["C3b"]["fits"]
    assert result["regimes"]["refracted"]["C3b"]["n_pairs"] == 0
    assert result["first_refracted_u_m"] is None
    with pytest.raises(ValueError, match="no refracted regime"):
        reference_branch_statistics(near, source_z, arrivals.travel_time, 0.25, dtdx, pz)


def test_non_flat_branch_needs_the_reference_slowness() -> None:
    _, right, source_z = both_branches(UNDULATING)
    times = first_arrivals(right.u, right.z, source_z, MODEL).travel_time
    with pytest.raises(SlownessRequiredError, match="not flat"):
        reference_branch_statistics(right, source_z, times, 0.25)


def test_robustness_on_direct_pairs_only() -> None:
    # Amendment 1 (R-004): C3b passes; under perturbation it fails refracted pairs in 2 of 10
    # branches but no direct pair. Robust only when robustness is judged on direct pairs.
    def branch(refracted_perturbed: bool) -> dict:
        fits = {}
        for c in CASES:
            fits[c] = {
                "direct": {"C1": False, "C2a": False, "C2b": False, "C3b": True},
                "refracted": {
                    m: c in ("exact", "estimated") or refracted_perturbed for m in MODELS
                },
                "crossover": dict.fromkeys(MODELS, False),
            }
        return _stats(fits)

    summary = summarise_model_fits([branch(True)] * 8 + [branch(False)] * 2)
    both = decide(summary, 0.95, 0.90)
    assert both["models"]["C3b"]["passes"] and not both["models"]["C3b"]["robust"]
    assert both["selected"] is None
    direct = decide(summary, 0.95, 0.90, ("direct",))
    assert direct["robustness_regimes"] == ["direct"]
    assert direct["models"]["C3b"]["worst_perturbation"]["refracted"]["fraction"] == 0.8
    assert direct["selected"] == "C3b"


def test_c3b_exact_is_the_pair_mean_of_the_exact_pz() -> None:
    surface = Surface(amplitude_m=10.0, wavelength_m=400.0)
    branch, source_z = right_branch(surface)
    comparison = compare_models(branch, source_z, MODEL, 0.05, 2)
    assert c3b_exact_deviation(comparison) <= 1e-15
    assert c2b_exact_deviation(comparison) <= 1e-15
    direct = comparison.usable & (comparison.regime == "direct")
    c2b, c3b = comparison.residual("exact")["C2b"], comparison.residual("exact")["C3b"]
    # Averaging over the pair is closer to the exact increment on this undulating surface.
    assert np.percentile(np.abs(c3b[direct]), 95) < np.percentile(np.abs(c2b[direct]), 95)
