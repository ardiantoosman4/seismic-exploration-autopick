"""Acquisition geometry of one shot gather: profile coordinate, branches, signed displacements.

V5 §3 and §9.1; the conventions are in docs/research/notation.md.

- **Profile coordinate** c (m): receiver (X, Y) positions are projected onto the straight line
  that fits them best in the least-squares sense (their first principal axis). c increases in the
  direction of increasing receiver ID and is 0 at the receiver with the lowest ID. The source is
  projected onto the same line. Crossline distances are returned for reporting only: the method is
  2D (V5 §3).
- **Branches**: receivers with c < c_s form the left branch, those with c > c_s the right branch.
  Each is ordered outward from the shot, with u_j = |c_j - c_s| the horizontal distance from the
  shot, Δu_j = u_j - u_(j-1) > 0 and Δz_j = z_j - z_(j-1) (positive when receiver j is higher).
- **Receivers at the shot** (|c_j - c_s| <= ZERO_OFFSET_TOLERANCE_M) belong to neither branch;
  which branch they start is open question Q-006 in STATUS.md.
- **Dead receivers** stay in their branch with ``valid`` False; geometry never depends on trace
  quality (V5 §9.1).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import numpy as np
from numpy.typing import NDArray

from sepick.io.segy_reader import ShotGather

ZERO_OFFSET_TOLERANCE_M = 1e-6
"""Receivers closer than this to the shot, along the profile, are at the shot (m)."""


class GeometryError(ValueError):
    """The receiver positions do not define a usable 2D profile."""


@dataclass(frozen=True)
class Branch:
    """Receivers on one side of the shot, in outward order (V5 §3)."""

    side: Literal["left", "right"]
    """'left': smaller profile coordinate than the source; 'right': larger."""
    index: NDArray[np.int64]
    """Trace indices into the gather."""
    u: NDArray[np.float64]
    """Horizontal distance from the shot along the profile (m), increasing."""
    z: NDArray[np.float64]
    """Receiver elevation (m, positive up)."""
    valid: NDArray[np.bool_]
    """QC mask q_j: False for dead receivers, which keep their place (V5 §9.1)."""

    def __len__(self) -> int:
        return int(self.index.size)

    @property
    def du(self) -> NDArray[np.float64]:
        """Δu_j = u_j - u_(j-1) between adjacent receivers (m); length n - 1, all > 0."""
        return np.diff(self.u)

    @property
    def dz(self) -> NDArray[np.float64]:
        """Δz_j = z_j - z_(j-1) between adjacent receivers (m); length n - 1."""
        return np.diff(self.z)


@dataclass(frozen=True)
class SpreadGeometry:
    """Profile coordinates and branches of one shot gather. Per-trace arrays are in file order."""

    origin_xy: tuple[float, float]
    """Field (X, Y) of profile coordinate 0: the receiver with the lowest ID (m)."""
    direction_xy: tuple[float, float]
    """Unit vector, in field (X, Y), of increasing profile coordinate."""
    position: NDArray[np.float64]
    """Receiver profile coordinate c_j (m)."""
    crossline: NDArray[np.float64]
    """Receiver distance from the profile line (m), positive to the left of ``direction_xy``."""
    source_position: float
    """Source profile coordinate c_s (m)."""
    source_crossline: float
    """Source distance from the profile line (m), same sign rule."""
    source_z: float
    """Source elevation (m, positive up)."""
    left: Branch
    right: Branch
    at_source: NDArray[np.int64]
    """Trace indices of receivers at zero horizontal offset, in neither branch (Q-006)."""

    @property
    def signed_offset(self) -> NDArray[np.float64]:
        """c_j - c_s (m): negative on the left branch, positive on the right."""
        return self.position - self.source_position


def profile_line(
    x: NDArray[np.float64], y: NDArray[np.float64], receiver_id: NDArray[np.int64]
) -> tuple[tuple[float, float], tuple[float, float]]:
    """Origin and unit direction of the profile line through receiver positions (X, Y) in m."""
    xy = np.column_stack([x, y]).astype(np.float64)
    centred = xy - xy.mean(axis=0)
    if xy.shape[0] < 2 or not np.any(np.hypot(centred[:, 0], centred[:, 1]) > 0):
        raise GeometryError(
            "A profile needs at least two receivers at different (X, Y) positions; check the "
            "receiver group coordinates (trace header bytes 81-88) and their scalar."
        )
    direction = np.linalg.svd(centred, full_matrices=False)[2][0]
    along = centred @ direction
    ids = receiver_id.astype(np.float64)
    if np.dot(along - along.mean(), ids - ids.mean()) < 0:
        direction = -direction
    origin = xy[np.argmin(receiver_id)]
    return (float(origin[0]), float(origin[1])), (float(direction[0]), float(direction[1]))


def project(
    x: NDArray[np.float64],
    y: NDArray[np.float64],
    origin_xy: tuple[float, float],
    direction_xy: tuple[float, float],
) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
    """Profile coordinate and crossline distance (m) of points (X, Y) on a line."""
    dx = np.asarray(x, dtype=np.float64) - origin_xy[0]
    dy = np.asarray(y, dtype=np.float64) - origin_xy[1]
    ex, ey = direction_xy
    return dx * ex + dy * ey, dy * ex - dx * ey


def split_branches(
    position: NDArray[np.float64],
    z: NDArray[np.float64],
    valid: NDArray[np.bool_],
    source_position: float,
    receiver_id: NDArray[np.int64] | None = None,
) -> tuple[Branch, Branch, NDArray[np.int64]]:
    """Left branch, right branch and receivers at the shot, from profile coordinates (m)."""
    offset = np.asarray(position, dtype=np.float64) - source_position
    ids = np.arange(offset.size) if receiver_id is None else receiver_id
    at_source = np.flatnonzero(np.abs(offset) <= ZERO_OFFSET_TOLERANCE_M)

    def branch(side: Literal["left", "right"], members: NDArray[np.int64]) -> Branch:
        index = members[np.argsort(np.abs(offset[members]), kind="stable")]
        u = np.abs(offset[index])
        same = np.flatnonzero(np.diff(u) <= ZERO_OFFSET_TOLERANCE_M)
        if same.size:
            a, b = index[same[0]], index[same[0] + 1]
            raise GeometryError(
                f"Receivers {ids[a]} and {ids[b]} share the profile position {position[a]:.3f} m. "
                "The moveout needs distinct positions along the profile (Δu > 0); check their "
                "coordinates in the trace headers."
            )
        return Branch(side=side, index=index, u=u, z=z[index], valid=valid[index])

    left = branch("left", np.flatnonzero(offset < -ZERO_OFFSET_TOLERANCE_M))
    right = branch("right", np.flatnonzero(offset > ZERO_OFFSET_TOLERANCE_M))
    return left, right, at_source


def spread_geometry(gather: ShotGather) -> SpreadGeometry:
    """Profile coordinates and branches of a shot gather (V5 §3)."""
    origin, direction = profile_line(gather.receiver_x, gather.receiver_y, gather.receiver_id)
    position, crossline = project(gather.receiver_x, gather.receiver_y, origin, direction)
    source_position, source_crossline = project(
        np.array([gather.source_x]), np.array([gather.source_y]), origin, direction
    )
    left, right, at_source = split_branches(
        position, gather.receiver_z, gather.valid, float(source_position[0]), gather.receiver_id
    )
    return SpreadGeometry(
        origin_xy=origin,
        direction_xy=direction,
        position=position,
        crossline=crossline,
        source_position=float(source_position[0]),
        source_crossline=float(source_crossline[0]),
        source_z=gather.source_z,
        left=left,
        right=right,
        at_source=at_source,
    )
