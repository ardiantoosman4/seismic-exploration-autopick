"""Horizontal, arc-length and signed moveout (kinematics.md §1; V5 §4.1, §4.4)."""

from __future__ import annotations

import numpy as np
import pytest

from sepick.kinematics.analytic import TwoLayerModel, head_wave
from sepick.kinematics.arc_length_moveout import arc_length_increment
from sepick.kinematics.horizontal_moveout import horizontal_increment
from sepick.kinematics.signed_moveout import adjacent_mean, signed_increment


def test_adjacent_mean() -> None:
    np.testing.assert_allclose(adjacent_mean([1.0, 3.0, 7.0]), [2.0, 5.0])


def test_three_formulations_agree_on_a_flat_surface() -> None:
    px, du, dz = np.array([1 / 1500, 1 / 2500]), np.array([10.0, 7.5]), np.zeros(2)
    horizontal = horizontal_increment(px, du)

    np.testing.assert_allclose(horizontal, px * du)
    np.testing.assert_array_equal(arc_length_increment(px, du, dz), horizontal)
    np.testing.assert_array_equal(signed_increment(px, du, dz, 4e-4), horizontal)


def test_elevation_terms_and_their_signs() -> None:
    """Uphill (Δz > 0) and downhill (Δz < 0) by 4 m over 3 m horizontally, p̄_x = 0.5 s/m."""
    du, dz = np.array([3.0, 3.0]), np.array([4.0, -4.0])

    np.testing.assert_allclose(horizontal_increment(0.5, du), [1.5, 1.5])
    np.testing.assert_allclose(arc_length_increment(0.5, du, dz), [2.5, 2.5])  # adds either way
    np.testing.assert_allclose(signed_increment(0.5, du, dz, 0.1), [1.9, 1.1])  # sign kept
    np.testing.assert_allclose(signed_increment(0.5, du, dz, [0.1, 0.2]), [1.9, 0.7])  # per pair


def test_signed_moveout_is_exact_for_the_head_wave_on_any_slope() -> None:
    """T_h is linear in u and z_r (kinematics.md §2), so with its exact p_x and p_z the signed
    increment equals the exact increment; the other two formulations do not."""
    model = TwoLayerModel(v1=1500.0, v2=2500.0, refractor_z=-300.0)
    u = 1200.0 + 10.0 * np.arange(30)
    z = 0.2 * (u - 1200.0)  # an 11 degree slope, rising outward
    head = head_wave(u, z, 0.0, model)
    assert np.isfinite(head.travel_time).all()
    exact = np.diff(head.travel_time)
    px, du, dz = adjacent_mean(head.px), np.diff(u), np.diff(z)

    np.testing.assert_allclose(
        signed_increment(px, du, dz, adjacent_mean(head.pz)), exact, rtol=1e-12
    )
    assert not np.allclose(horizontal_increment(px, du), exact, rtol=1e-3)
    assert not np.allclose(arc_length_increment(px, du, dz), exact, rtol=1e-3)


@pytest.mark.parametrize("px", [0.0, 1 / 3000])
def test_zero_displacement_gives_zero_increment(px: float) -> None:
    zero = np.zeros(1)
    assert signed_increment(px, zero, zero, 1e-4)[0] == 0.0
    assert arc_length_increment(px, zero, zero)[0] == 0.0
