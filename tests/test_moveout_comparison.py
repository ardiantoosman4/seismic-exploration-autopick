"""The M1 comparison (geometry_validation design): regimes, C1 fit, statistics, checks."""

from __future__ import annotations

import numpy as np
import pytest

from sepick.evaluation.moveout_comparison import (
    GaussianFeature,
    Surface,
    best_constant_pz,
    branch_statistics,
    compare_branch,
    exact_pz_head_residual,
    formulation_spread,
    pair_regime,
    residual_statistics,
)
from sepick.io.geometry import split_branches
from sepick.kinematics.analytic import TwoLayerModel

MODEL = TwoLayerModel(v1=1500.0, v2=2500.0, refractor_z=-300.0)


def branches(surface: Surface, source_c: float = 2000.0, spacing: float = 10.0):  # noqa: ANN201
    c = np.arange(0.0, 4000.0 + spacing / 2, spacing)
    z = surface.elevation(c)
    left, right, _ = split_branches(c, z, np.ones(c.size, bool), source_c)
    return left, right, float(surface.elevation(source_c)) - 10.0


def test_surface_terms() -> None:
    surface = Surface(
        slope=0.1,
        slope_origin_m=100.0,
        amplitude_m=2.0,
        wavelength_m=400.0,
        features=(GaussianFeature(centre_m=300.0, height_m=-5.0, sigma_m=50.0),),
    )
    z = surface.elevation([100.0, 300.0])
    tail = -5.0 * np.exp(-0.5 * (200.0 / 50.0) ** 2)  # the valley's tail 200 m from its centre
    np.testing.assert_allclose(z, [2.0 + tail, 20.0 - 2.0 - 5.0])


def test_pair_regime() -> None:
    regime = pair_regime(np.array([False, False, True, True, False]))
    np.testing.assert_array_equal(regime, ["direct", "crossover", "refracted", "crossover"])


def test_best_constant_recovers_a_known_pz() -> None:
    du, dz = np.full(5, 10.0), np.array([1.0, -2.0, 0.5, 3.0, -1.0])
    px = np.full(5, 4e-4)
    exact = px * du + 3e-4 * dz
    usable = np.array([True, True, True, True, False])
    assert best_constant_pz(
        px, du, dz, exact + np.array([0, 0, 0, 0, 1.0]), usable
    ) == pytest.approx(3e-4)
    assert best_constant_pz(px, du, np.zeros(5), exact, usable) == 0.0


def test_flat_surface_formulations_agree_and_head_wave_is_exact() -> None:
    for branch in branches(Surface())[:2]:
        comparison = compare_branch(branch, -10.0, MODEL)
        assert formulation_spread(comparison) == 0.0
        assert exact_pz_head_residual(comparison) < 1e-12
        assert comparison.usable.all()


def test_slope_comparison_signs_and_c2_values() -> None:
    """Uphill outward on the right branch: horizontal misses the climb, arc length adds it, and
    the signed formulation with exact p_z is exact on the refracted part."""
    left, right, source_z = branches(Surface(slope=0.05, slope_origin_m=2000.0))
    comparison = compare_branch(right, source_z, MODEL)
    refracted = comparison.usable & (comparison.regime == "refracted")
    r = comparison.residual

    assert refracted.any()
    assert np.all(r["horizontal"][refracted] < 0)
    assert np.max(np.abs(r["signed_exact_pz"][refracted])) < 1e-12
    pz_r = np.sqrt(1 / MODEL.v1**2 - 1 / MODEL.v2**2)
    np.testing.assert_allclose(comparison.pz_model["signed_c2"][refracted], pz_r)
    np.testing.assert_allclose(comparison.pz_model["signed_c2"][comparison.regime == "direct"], 0.0)

    stats = branch_statistics(comparison, threshold_ms=0.25)
    assert stats["n_pairs_excluded"] == 0
    assert stats["first_refracted_u_m"] > 0
    refracted_stats = stats["regimes"]["refracted"]
    assert refracted_stats["signed_exact_pz"]["fits"] is True
    assert refracted_stats["signed_exact_pz"]["n_pairs"] == int(refracted.sum())


def test_valley_pairs_are_excluded() -> None:
    surface = Surface(features=(GaussianFeature(centre_m=2300.0, height_m=-40.0, sigma_m=20.0),))
    _, right, source_z = branches(surface)
    comparison = compare_branch(right, source_z, MODEL)
    assert 0 < np.count_nonzero(~comparison.usable) < comparison.usable.size


def test_residual_statistics() -> None:
    stats = residual_statistics(np.array([1e-4, -2e-4, 3e-4, -4e-4]), threshold_ms=0.5)
    assert stats["n_pairs"] == 4
    assert stats["max_abs_ms"] == pytest.approx(0.4)
    assert stats["rms_ms"] == pytest.approx(np.sqrt(np.mean(np.array([0.1, 0.2, 0.3, 0.4]) ** 2)))
    assert stats["fits"] is True
    empty = residual_statistics(np.array([]), threshold_ms=0.5)
    assert empty["n_pairs"] == 0 and empty["fits"] is None and np.isnan(empty["rms_ms"])
