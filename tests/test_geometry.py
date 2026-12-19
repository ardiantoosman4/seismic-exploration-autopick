"""Acquisition geometry: profile coordinate, ordering, branches, signed Δu and Δz (STATUS.md M1)."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import numpy as np
import pytest
from segy_factory import write_gather

from sepick.io.geometry import GeometryError, spread_geometry
from sepick.io.segy_reader import ShotGather, read_shot_gather

DATA = Path(__file__).resolve().parents[1] / "data"


def make_gather(
    x: Sequence[float],
    z: Sequence[float] | None = None,
    y: Sequence[float] | None = None,
    source: tuple[float, float, float] = (0.0, 0.0, 0.0),
    dead: Sequence[int] = (),
    receiver_id: Sequence[int] | None = None,
) -> ShotGather:
    n = len(x)
    valid = np.ones(n, dtype=bool)
    valid[list(dead)] = False
    return ShotGather(
        data=np.zeros((n, 4)),
        dt_s=0.001,
        t_first_s=0.0,
        shot_id=1,
        receiver_id=np.arange(1, n + 1) if receiver_id is None else np.asarray(receiver_id),
        source_x=source[0],
        source_y=source[1],
        source_z=source[2],
        receiver_x=np.asarray(x, dtype=float),
        receiver_y=np.zeros(n) if y is None else np.asarray(y, dtype=float),
        receiver_z=np.zeros(n) if z is None else np.asarray(z, dtype=float),
        valid=valid,
    )


def test_split_spread_orders_each_branch_outward() -> None:
    geometry = spread_geometry(make_gather(10.0 * np.arange(11), source=(45.0, 0.0, 0.0)))

    np.testing.assert_allclose(geometry.position, 10.0 * np.arange(11))
    assert geometry.source_position == pytest.approx(45.0)
    np.testing.assert_array_equal(geometry.left.index, [4, 3, 2, 1, 0])
    np.testing.assert_allclose(geometry.left.u, [5, 15, 25, 35, 45])
    np.testing.assert_array_equal(geometry.right.index, [5, 6, 7, 8, 9, 10])
    np.testing.assert_allclose(geometry.right.u, [5, 15, 25, 35, 45, 55])
    np.testing.assert_allclose(geometry.left.du, 10.0)
    np.testing.assert_allclose(geometry.right.du, 10.0)
    assert geometry.at_source.size == 0
    np.testing.assert_allclose(geometry.signed_offset, 10.0 * np.arange(11) - 45.0)


def test_receiver_at_the_shot_is_in_neither_branch() -> None:
    geometry = spread_geometry(make_gather(10.0 * np.arange(11), source=(50.0, 0.0, -5.0)))

    np.testing.assert_array_equal(geometry.at_source, [5])
    np.testing.assert_array_equal(geometry.left.index, [4, 3, 2, 1, 0])
    np.testing.assert_array_equal(geometry.right.index, [6, 7, 8, 9, 10])
    np.testing.assert_allclose(geometry.left.u, [10, 20, 30, 40, 50])
    assert geometry.source_z == -5.0


@pytest.mark.parametrize(("source_x", "side"), [(-20.0, "right"), (120.0, "left")])
def test_end_on_spread_has_one_branch(source_x: float, side: str) -> None:
    geometry = spread_geometry(make_gather(10.0 * np.arange(11), source=(source_x, 0.0, 0.0)))
    branch, empty = (
        (geometry.right, geometry.left) if side == "right" else (geometry.left, geometry.right)
    )

    assert len(empty) == 0 and empty.du.size == 0
    assert len(branch) == 11
    expected = np.arange(11) if side == "right" else np.arange(11)[::-1]
    np.testing.assert_array_equal(branch.index, expected)
    np.testing.assert_allclose(branch.u, 20.0 + 10.0 * np.arange(11))


def test_irregular_spacing() -> None:
    geometry = spread_geometry(make_gather([0.0, 7.0, 19.0, 22.0, 40.0], source=(10.0, 0, 0)))

    np.testing.assert_array_equal(geometry.left.index, [1, 0])
    np.testing.assert_allclose(geometry.left.u, [3, 10])
    np.testing.assert_allclose(geometry.left.du, [7])
    np.testing.assert_array_equal(geometry.right.index, [2, 3, 4])
    np.testing.assert_allclose(geometry.right.du, [3, 18])


def test_dead_receivers_keep_their_place() -> None:
    geometry = spread_geometry(make_gather(10.0 * np.arange(6), source=(-10.0, 0, 0), dead=[2, 3]))

    np.testing.assert_array_equal(geometry.right.index, np.arange(6))
    np.testing.assert_array_equal(geometry.right.valid, [True, True, False, False, True, True])
    np.testing.assert_allclose(geometry.right.du, 10.0)  # the gap is in the geometry


def test_sloping_surface_gives_signed_dz() -> None:
    """The surface rises 1 m per 10 m to the right: outward, the right branch climbs, the left
    branch descends."""
    x = 10.0 * np.arange(11)
    geometry = spread_geometry(make_gather(x, z=0.1 * x, source=(50.0, 0.0, 5.0)))

    np.testing.assert_allclose(geometry.right.dz, +1.0)
    np.testing.assert_allclose(geometry.left.dz, -1.0)
    np.testing.assert_allclose(geometry.right.z, [6, 7, 8, 9, 10])
    np.testing.assert_allclose(geometry.left.z, [4, 3, 2, 1, 0])
    np.testing.assert_allclose(geometry.left.du, 10.0)  # horizontal, not along the slope


def test_profile_follows_receiver_order_not_field_x() -> None:
    """Receiver IDs increase toward smaller X: the profile coordinate increases with the IDs."""
    geometry = spread_geometry(make_gather([100.0, 90.0, 80.0, 70.0], source=(75.0, 0.0, 0.0)))

    assert geometry.direction_xy == pytest.approx((-1.0, 0.0))
    assert geometry.origin_xy == (100.0, 0.0)
    np.testing.assert_allclose(geometry.position, [0, 10, 20, 30])
    np.testing.assert_array_equal(geometry.left.index, [2, 1, 0])
    np.testing.assert_array_equal(geometry.right.index, [3])


def test_oblique_line_and_crossline_source() -> None:
    """A line at 30 degrees to X; the source is 7 m off the line, at 25 m along it."""
    e = np.array([np.cos(np.pi / 6), np.sin(np.pi / 6)])
    normal = np.array([-e[1], e[0]])
    along = 10.0 * np.arange(6)
    xy = 1000.0 + along[:, None] * e
    source = 1000.0 + 25.0 * e + 7.0 * normal
    geometry = spread_geometry(
        make_gather(xy[:, 0], y=xy[:, 1], source=(source[0], source[1], 0.0))
    )

    np.testing.assert_allclose(geometry.position, along, atol=1e-9)
    np.testing.assert_allclose(geometry.crossline, 0.0, atol=1e-9)
    assert geometry.source_position == pytest.approx(25.0)
    assert geometry.source_crossline == pytest.approx(7.0)
    np.testing.assert_allclose(geometry.right.u, [5, 15, 25])


def test_shared_profile_position_is_refused() -> None:
    with pytest.raises(GeometryError, match="Receivers 2 and 3"):
        spread_geometry(make_gather([0.0, 10.0, 10.0, 20.0], source=(-5.0, 0, 0)))


def test_one_receiver_is_not_a_profile() -> None:
    with pytest.raises(GeometryError, match="at least two receivers"):
        spread_geometry(make_gather([0.0], source=(-5.0, 0, 0)))


def test_geometry_from_a_segy_file(tmp_path: Path) -> None:
    path = tmp_path / "slope.sgy"
    x = 5.0 * np.arange(9)
    write_gather(
        path,
        receiver_x=x,
        receiver_z=200.0 + 0.2 * x,
        source_x=20.0,
        source_surface_z=204.0,
        source_depth=2.0,
        dead=[7],
    )
    geometry = spread_geometry(read_shot_gather(path))

    np.testing.assert_array_equal(geometry.at_source, [4])
    np.testing.assert_allclose(geometry.right.dz, 1.0)
    np.testing.assert_allclose(geometry.left.dz, -1.0)
    assert geometry.source_z == pytest.approx(202.0)
    np.testing.assert_array_equal(geometry.right.valid, [True, True, False, True])


FM_GATHER = DATA / "synthetic" / "flat_two_layer_minimum_phase" / "flat_two_layer_minimum_phase.sgy"


@pytest.mark.data
@pytest.mark.skipif(not FM_GATHER.is_file(), reason=f"provided gather absent: {FM_GATHER}")
def test_provided_gather_branches() -> None:
    """forward-modelling-seismic flat_two_layer_minimum_phase: receivers every 10 m from x = 0,
    the shot at x = 200 m, so receiver 21 is at the shot, 20 receivers lie to its left and 180 to
    its right."""
    geometry = spread_geometry(read_shot_gather(FM_GATHER))

    np.testing.assert_array_equal(geometry.at_source, [20])
    assert len(geometry.left) == 20 and len(geometry.right) == 180
    np.testing.assert_allclose(geometry.left.u, 10.0 * np.arange(1, 21))
    np.testing.assert_allclose(geometry.right.u, 10.0 * np.arange(1, 181))
    np.testing.assert_allclose(geometry.left.dz, 0.0)
    np.testing.assert_allclose(geometry.right.dz, 0.0)
    np.testing.assert_allclose(geometry.crossline, 0.0)
