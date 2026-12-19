"""Closed-form first arrivals of kinematics.md §2: times, gradients, crossover, ray validity."""

from __future__ import annotations

import csv
from pathlib import Path

import numpy as np
import pytest

from sepick.io.geometry import spread_geometry
from sepick.io.segy_reader import read_shot_gather
from sepick.kinematics.analytic import (
    TwoLayerModel,
    direct_wave,
    first_arrivals,
    head_wave,
)

MODEL = TwoLayerModel(v1=1500.0, v2=2500.0, refractor_z=-300.0)
DATA = Path(__file__).resolve().parents[1] / "data"


def test_flat_surface_matches_textbook_intercept_and_crossover() -> None:
    """Source and receivers on a flat surface, refractor h below: T_h = x / v2 + 2 h cos θc / v1,
    crossover at x_c = 2 h sqrt((v2 + v1) / (v2 - v1))."""
    h = 300.0
    u = np.linspace(5.0, 2000.0, 400)
    arrivals = first_arrivals(u, np.zeros_like(u), 0.0, MODEL)
    v1, v2 = MODEL.v1, MODEL.v2
    cos_c = np.sqrt(1 - (v1 / v2) ** 2)
    x_c = 2 * h * np.sqrt((v2 + v1) / (v2 - v1))

    head = arrivals.head.travel_time
    exists = np.isfinite(head)
    np.testing.assert_allclose(head[exists], u[exists] / v2 + 2 * h * cos_c / v1, rtol=1e-12)
    np.testing.assert_allclose(arrivals.direct.travel_time, u / v1, rtol=1e-12)
    np.testing.assert_array_equal(arrivals.refracted, u > x_c)
    assert arrivals.exact.all()


def test_head_wave_equals_its_snell_ray_path() -> None:
    """Two critical-angle legs in v1 and a segment along the refractor in v2."""
    u = np.array([900.0, 1300.0, 2000.0])
    z = np.array([12.0, -4.0, 30.0])
    source_z = 5.0
    theta = MODEL.critical_angle
    h_s, h_r = source_z - MODEL.refractor_z, z - MODEL.refractor_z
    legs = (h_s + h_r) / np.cos(theta)
    along = u - (h_s + h_r) * np.tan(theta)
    expected = legs / MODEL.v1 + along / MODEL.v2

    np.testing.assert_allclose(head_wave(u, z, source_z, MODEL).travel_time, expected, rtol=1e-12)


def test_head_wave_starts_at_the_critical_distance() -> None:
    h = 300.0
    critical = 2 * h * np.tan(MODEL.critical_angle)
    u = np.array([critical - 1.0, critical + 1.0])
    head = head_wave(u, np.zeros(2), 0.0, MODEL)

    assert np.isnan(head.travel_time[0]) and np.isnan(head.px[0]) and not head.ray_valid[0]
    assert np.isfinite(head.travel_time[1]) and head.ray_valid[1]


@pytest.mark.parametrize("wave", [direct_wave, head_wave])
def test_gradients_match_finite_differences(wave) -> None:  # noqa: ANN001
    u = np.array([600.0, 1100.0, 1700.0])
    z = np.array([40.0, -15.0, 25.0])
    source_z, step = 10.0, 1e-3
    arrival = wave(u, z, source_z, MODEL)

    def time_at(du: float, dz: float) -> np.ndarray:
        return np.array(
            [
                wave(u[i : i + 1] + du, z[i : i + 1] + dz, source_z, MODEL).travel_time[0]
                for i in range(u.size)
            ]
        )

    px = (time_at(step, 0) - time_at(-step, 0)) / (2 * step)
    pz = (time_at(0, step) - time_at(0, -step)) / (2 * step)
    np.testing.assert_allclose(arrival.px, px, rtol=1e-6)
    np.testing.assert_allclose(arrival.pz, pz, rtol=1e-6)


def test_signs_of_the_vertical_slowness() -> None:
    """p_z > 0 when travel time grows with receiver elevation (notation.md)."""
    above = direct_wave(np.array([100.0]), np.array([20.0]), 0.0, MODEL)
    below = direct_wave(np.array([100.0]), np.array([-20.0]), 0.0, MODEL)
    assert above.pz[0] > 0 > below.pz[0]
    head = head_wave(np.array([1500.0]), np.array([0.0]), 0.0, MODEL)
    assert head.pz[0] == pytest.approx(np.sqrt(1 / MODEL.v1**2 - 1 / MODEL.v2**2))


def test_valley_invalidates_the_direct_ray_beyond_it() -> None:
    """A 20 m deep valley at 50 m: the straight ray to every receiver beyond it runs through air.
    A 20 m spike at 50 m does not affect the receivers beyond it, whose rays pass under it; only
    the receiver on the spike is reached through the air above the flat ground before it."""
    u = 10.0 * np.arange(1, 11)
    valley = np.where(u == 50.0, -20.0, 0.0)
    spike = np.where(u == 50.0, 20.0, 0.0)

    np.testing.assert_array_equal(direct_wave(u, valley, 0.0, MODEL).ray_valid, u <= 50.0)
    np.testing.assert_array_equal(direct_wave(u, spike, 0.0, MODEL).ray_valid, u != 50.0)
    np.testing.assert_array_equal(first_arrivals(u, valley, 0.0, MODEL).exact, u <= 50.0)


def test_valley_invalidates_the_head_wave_receiver_leg() -> None:
    """A narrow 100 m deep valley just before a far receiver cuts its upgoing critical-angle leg."""
    u = np.array([1000.0, 1490.0, 1500.0])
    z = np.array([0.0, -100.0, 0.0])
    head = head_wave(u, z, 0.0, MODEL)

    assert head.ray_valid[0] and head.ray_valid[1] and not head.ray_valid[2]


def test_invalid_models_and_inputs_are_refused() -> None:
    with pytest.raises(ValueError, match="0 < v1 < v2"):
        TwoLayerModel(v1=2000.0, v2=1500.0, refractor_z=-100.0)
    with pytest.raises(ValueError, match="above the refractor"):
        direct_wave(np.array([10.0]), np.array([-400.0]), 0.0, MODEL)
    with pytest.raises(ValueError, match="increasing"):
        direct_wave(np.array([20.0, 10.0]), np.zeros(2), 0.0, MODEL)


FM_DIR = DATA / "synthetic" / "flat_two_layer_minimum_phase"
FM_GATHER = FM_DIR / "flat_two_layer_minimum_phase.sgy"
FM_REFERENCE = FM_DIR / "flat_two_layer_minimum_phase.firstbreaks.csv"


@pytest.mark.data
@pytest.mark.skipif(
    not (FM_GATHER.is_file() and FM_REFERENCE.is_file()), reason=f"provided files absent: {FM_DIR}"
)
def test_provided_reference_times_match_the_closed_form() -> None:
    """The forward-modelling reference file (its PLAN §8.3) holds closed-form times of the same
    model (v1 1500 m/s, v2 2500 m/s, refractor 300 m below the surface), written to 0.001 ms. This
    checks the reader, the geometry and the time origin end to end against an independent code."""
    gather = read_shot_gather(FM_GATHER)
    geometry = spread_geometry(gather)
    with FM_REFERENCE.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(line for line in f if not line.startswith("#")))
    reference = {int(r["receiver_id"]): float(r["first_break_ms"]) / 1e3 for r in rows}

    for branch in (geometry.left, geometry.right):
        arrivals = first_arrivals(branch.u, branch.z, geometry.source_z, MODEL)
        expected = np.array([reference[int(i)] for i in gather.receiver_id[branch.index]])
        np.testing.assert_allclose(arrivals.travel_time, expected, atol=0.5e-6 + 1e-12)
        assert arrivals.exact.all()
