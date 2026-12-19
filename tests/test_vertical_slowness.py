"""Vertical-slowness models and their parameter estimates (kinematics.md §5)."""

from __future__ import annotations

import numpy as np
import pytest

from sepick.kinematics.analytic import TwoLayerModel, first_arrivals
from sepick.kinematics.vertical_slowness import (
    DIRECT_MODELS,
    MODELS,
    SlownessParameters,
    estimate_parameters,
    estimate_v1,
    pair_vertical_slowness,
    pair_vertical_slowness_direct,
    pz_refracted,
    vertical_slowness,
)

MODEL = TwoLayerModel(v1=1500.0, v2=2500.0, refractor_z=-300.0)


def flat_branch(spacing: float = 10.0) -> tuple[np.ndarray, np.ndarray, float]:
    u = np.arange(spacing, 2000.0 + spacing / 2, spacing)
    return u, np.zeros_like(u), -10.0


def test_pz_refracted_is_the_head_wave_value() -> None:
    assert pz_refracted(1500.0, 2500.0) == pytest.approx(np.cos(MODEL.critical_angle) / 1500.0)
    assert SlownessParameters(1500.0, 2500.0, 100.0).pz_refracted == pytest.approx(0.8 / 1500.0)


@pytest.mark.parametrize("v1, v2", [(2500.0, 2500.0), (3000.0, 2500.0), (0.0, 2500.0)])
def test_parameters_need_v1_below_v2(v1: float, v2: float) -> None:
    with pytest.raises(ValueError, match="0 < v1 < v2"):
        SlownessParameters(v1, v2, 100.0)


def test_estimates_on_a_flat_branch() -> None:
    u, z, source_z = flat_branch()
    arrivals = first_arrivals(u, z, source_z, MODEL)
    estimate = estimate_parameters(u, arrivals.px)
    assert estimate.v1 == pytest.approx(MODEL.v1, rel=1e-4)
    assert estimate.v2 == pytest.approx(MODEL.v2, rel=1e-12)
    assert estimate.u_crossover == u[np.flatnonzero(arrivals.refracted)[0]]


def test_estimate_takes_the_last_run_below_the_midpoint() -> None:
    # Small p_x near the shot (steep rays) form an earlier run below the midpoint.
    u = np.arange(1.0, 9.0) * 10.0
    px = np.array([0.2, 0.5, 0.66, 0.6666, 0.4, 0.4, 0.4, 0.4]) * 1e-3
    estimate = estimate_parameters(u, px)
    assert estimate.u_crossover == 50.0
    assert estimate.v2 == pytest.approx(2500.0)
    assert estimate.v1 == pytest.approx(1500.0, rel=1e-3)


def test_estimate_ignores_receivers_without_px() -> None:
    u = np.arange(1.0, 9.0) * 10.0
    px = np.array([0.2, np.nan, 0.66, 0.6666, np.nan, 0.4, 0.4, 0.4]) * 1e-3
    assert estimate_parameters(u, px).u_crossover == 60.0


def test_estimate_refuses_a_branch_without_refraction() -> None:
    u = np.arange(1.0, 6.0) * 10.0
    with pytest.raises(ValueError, match="no refracted regime"):
        estimate_parameters(u, np.array([0.2, 0.5, 0.6, 0.65, 0.66]) * 1e-3)


def test_models_on_a_flat_branch() -> None:
    u = np.array([100.0, 200.0, 300.0])
    z = np.zeros(3)
    parameters = SlownessParameters(1500.0, 2500.0, u_crossover=250.0)
    pz_r = parameters.pz_refracted
    np.testing.assert_allclose(vertical_slowness("C1", u, z, -10.0, parameters), pz_r)
    np.testing.assert_allclose(vertical_slowness("C2a", u, z, -10.0, parameters), [0, 0, pz_r])
    expected_direct = 10.0 / (1500.0 * np.hypot(u[:2], 10.0))
    np.testing.assert_allclose(
        vertical_slowness("C2b", u, z, -10.0, parameters), [*expected_direct, pz_r]
    )


def test_c2b_with_exact_parameters_is_the_exact_pz() -> None:
    # Ridge and valley: p_z changes sign and size along the direct part of the branch.
    c = np.arange(0.0, 2000.0, 10.0)
    z = 40.0 * np.exp(-0.5 * ((c - 500.0) / 60.0) ** 2) - 40.0 * np.exp(
        -0.5 * ((c - 900.0) / 60.0) ** 2
    )
    u, source_z = c[1:], z[0] - 10.0
    arrivals = first_arrivals(u, z[1:], source_z, MODEL)
    first_refracted = np.flatnonzero(arrivals.refracted)[0]
    parameters = SlownessParameters(MODEL.v1, MODEL.v2, u_crossover=u[first_refracted])
    pz = vertical_slowness("C2b", u, z[1:], source_z, parameters)
    np.testing.assert_allclose(pz, arrivals.pz, rtol=0, atol=1e-15)
    assert np.any(arrivals.pz[:first_refracted] < 0) and np.any(arrivals.pz[:first_refracted] > 0)


def test_models_refuse_bad_input() -> None:
    parameters = SlownessParameters(1500.0, 2500.0, 100.0)
    with pytest.raises(ValueError, match="Unknown receiver model"):
        vertical_slowness("C3b", np.array([1.0]), np.zeros(1), 0.0, parameters)
    with pytest.raises(ValueError, match="Unknown vertical-slowness model"):
        pair_vertical_slowness("C3", np.array([1.0, 2.0]), np.zeros(2), 0.0, parameters)
    with pytest.raises(ValueError, match="u > 0"):
        vertical_slowness("C2b", np.array([0.0, 1.0]), np.zeros(2), 0.0, parameters)
    assert MODELS == ("C1", "C2a", "C2b", "C3b")


def test_pair_values() -> None:
    # C1, C2a and C2b take the value at receiver j (V5 §4.4, C2); C3b the mean of the C2b values
    # at j-1 and j (V5 §4.4, C3; R-004).
    u = np.array([100.0, 200.0, 300.0])
    z = np.array([0.0, 5.0, -5.0])
    parameters = SlownessParameters(1500.0, 2500.0, u_crossover=250.0)
    for model in ("C1", "C2a", "C2b"):
        np.testing.assert_array_equal(
            pair_vertical_slowness(model, u, z, -10.0, parameters),
            vertical_slowness(model, u, z, -10.0, parameters)[1:],
        )
    c2b = vertical_slowness("C2b", u, z, -10.0, parameters)
    np.testing.assert_allclose(
        pair_vertical_slowness("C3b", u, z, -10.0, parameters),
        [(c2b[0] + c2b[1]) / 2, (c2b[1] + parameters.pz_refracted) / 2],
    )


def test_estimate_v1() -> None:
    assert estimate_v1(np.array([4e-4, np.nan, 6.25e-4, 5e-4])) == pytest.approx(1600.0)
    with pytest.raises(ValueError, match="positive p_x"):
        estimate_v1(np.array([np.nan, -1e-4]))


def test_direct_only_pair_values_match_the_models_before_the_crossover() -> None:
    # Without a refracted regime every receiver lies before u_c: C2a, C2b and C3b take their
    # direct-wave values, which need only v1 (crossover amendment 2, deviation 1).
    u = np.arange(10.0, 400.0, 10.0)
    z = 5.0 * np.sin(u / 60.0)
    beyond = SlownessParameters(1500.0, 2500.0, u_crossover=1e9)
    for model in DIRECT_MODELS:
        np.testing.assert_array_equal(
            pair_vertical_slowness_direct(model, u, z, -10.0, 1500.0),
            pair_vertical_slowness(model, u, z, -10.0, beyond),
        )
    with pytest.raises(ValueError, match="C1 needs v2"):
        pair_vertical_slowness_direct("C1", u, z, -10.0, 1500.0)
    assert set(MODELS) - set(DIRECT_MODELS) == {"C1"}
