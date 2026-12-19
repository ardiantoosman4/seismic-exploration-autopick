"""SEG-Y reader: samples, time axis, IDs, geometry with scalars, dead traces (STATUS.md M1)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
from segy_factory import write_gather

from sepick.io.segy_reader import SegyGeometryError, apply_scalar, read_shot_gather

DATA = Path(__file__).resolve().parents[1] / "data"


def test_samples_time_axis_ids_and_dead_mask(tmp_path: Path) -> None:
    path = tmp_path / "shot.sgy"
    data = write_gather(
        path,
        receiver_x=[0.0, 10.0, 20.0, 30.0],
        shot_id=7,
        receiver_id=[11, 12, 13, 14],
        dead=[2],
        delay_ms=-80,
        dt_us=2000,
        n_samples=40,
    )
    gather = read_shot_gather(path)

    np.testing.assert_array_equal(gather.data, data)
    assert gather.data.dtype == np.float64
    assert gather.dt_s == 0.002
    assert gather.t_first_s == -0.08  # recording starts 80 ms before the shot
    assert gather.times()[0] == -0.08
    assert gather.times()[40 - 1] == pytest.approx(-0.08 + 39 * 0.002)
    assert gather.shot_id == 7
    np.testing.assert_array_equal(gather.receiver_id, [11, 12, 13, 14])
    np.testing.assert_array_equal(gather.valid, [True, True, False, True])


@pytest.mark.parametrize(
    ("coord_scalar", "elev_scalar"), [(-100, -100), (-1000, -10), (10, 100), (0, 1), (1, 0)]
)
def test_positions_after_scalars(tmp_path: Path, coord_scalar: int, elev_scalar: int) -> None:
    path = tmp_path / "shot.sgy"
    x, y, z = [1000.0, 1100.0, 1200.0], [500.0, 600.0, 700.0], [1200.0, 1300.0, 1100.0]
    write_gather(
        path,
        receiver_x=x,
        receiver_y=y,
        receiver_z=z,
        source_x=900.0,
        source_y=400.0,
        source_surface_z=1500.0,
        source_depth=100.0,
        coord_scalar=coord_scalar,
        elev_scalar=elev_scalar,
    )
    gather = read_shot_gather(path)

    np.testing.assert_allclose(gather.receiver_x, x)
    np.testing.assert_allclose(gather.receiver_y, y)
    np.testing.assert_allclose(gather.receiver_z, z)
    assert gather.source_x == pytest.approx(900.0)
    assert gather.source_y == pytest.approx(400.0)
    assert gather.source_z == pytest.approx(1400.0)  # surface elevation minus source depth


def test_apply_scalar_rule() -> None:
    values = np.array([1234, 1234, 1234, 1234])
    np.testing.assert_allclose(
        apply_scalar(values, np.array([-100, 100, 0, 1])), [12.34, 123400, 1234, 1234]
    )


def test_ibm_float_samples(tmp_path: Path) -> None:
    path = tmp_path / "ibm.sgy"
    data = write_gather(path, receiver_x=[0.0, 10.0], data_encoding=1)
    np.testing.assert_allclose(read_shot_gather(path).data, data, rtol=1e-6)


def test_sample_interval_from_binary_header(tmp_path: Path) -> None:
    path = tmp_path / "shot.sgy"
    write_gather(path, receiver_x=[0.0, 10.0], dt_us=500, zero_trace_interval=True)
    assert read_shot_gather(path).dt_s == 0.0005


def test_several_shots_are_refused(tmp_path: Path) -> None:
    path = tmp_path / "two_shots.sgy"
    write_gather(path, receiver_x=[0.0, 10.0], shot_id=[1, 2])
    with pytest.raises(SegyGeometryError, match="Q-003"):
        read_shot_gather(path)


def test_repeated_receiver_ids_are_refused(tmp_path: Path) -> None:
    path = tmp_path / "shot.sgy"
    write_gather(path, receiver_x=[0.0, 10.0], receiver_id=[3, 3])
    with pytest.raises(SegyGeometryError, match="repeat"):
        read_shot_gather(path)


def test_non_metre_coordinates_are_refused(tmp_path: Path) -> None:
    path = tmp_path / "degrees.sgy"
    write_gather(path, receiver_x=[0.0, 10.0], coordinate_units=3)
    with pytest.raises(SegyGeometryError, match="metres"):
        read_shot_gather(path)


def test_missing_file(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="data/README.md"):
        read_shot_gather(tmp_path / "absent.sgy")


FM_GATHER = DATA / "synthetic" / "flat_two_layer_minimum_phase" / "flat_two_layer_minimum_phase.sgy"


@pytest.mark.data
@pytest.mark.skipif(not FM_GATHER.is_file(), reason=f"provided gather absent: {FM_GATHER}")
def test_provided_gather_geometry() -> None:
    """Known acquisition of forward-modelling-seismic examples/flat_two_layer_minimum_phase.yaml:
    201 receivers on a flat surface from x = 0 m every 10 m, the source at x = 200 m and 10 m deep,
    1 ms sampling, recording from 80 ms before the shot for 1.5 s after it."""
    gather = read_shot_gather(FM_GATHER)

    assert gather.n_traces == 201
    assert gather.shot_id == 1
    np.testing.assert_array_equal(gather.receiver_id, np.arange(1, 202))
    np.testing.assert_allclose(gather.receiver_x, 10.0 * np.arange(201))
    np.testing.assert_array_equal(gather.receiver_y, 0.0)
    np.testing.assert_array_equal(gather.receiver_z, 0.0)
    assert (gather.source_x, gather.source_y, gather.source_z) == (200.0, 0.0, -10.0)
    assert gather.dt_s == 0.001
    assert gather.t_first_s == -0.08
    assert gather.times()[-1] == pytest.approx(1.5)
    assert gather.valid.all()
