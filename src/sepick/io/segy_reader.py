"""Read a 2D SEG-Y shot gather with its acquisition geometry (V5 §3).

The trace-header fields read are listed in data/README.md, *Seismic input*. Units and signs follow
docs/research/notation.md:

- coordinates and elevations in metres, elevation positive up, after the SEG-Y scalars
  (bytes 69-70 and 71-72: a positive scalar multiplies, a negative one divides, 0 means 1);
- source elevation = surface elevation at the source (bytes 45-48) - source depth (bytes 49-52);
- time of the first sample t_first = delay recording time (bytes 109-110), converted to seconds
  after the source origin time; it is negative when recording starts before the shot.

One file holds one shot (Q-003). Dead traces (trace identification code 2) stay in the gather with
``valid`` False: trace quality never changes the geometry (V5 §9.1).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import obspy
from numpy.typing import NDArray

DEAD_TRACE_CODE = 2
LENGTH_UNIT_CODES = frozenset({0, 1})  # 1 = length (metres); 0 = not set, read as metres


class SegyGeometryError(ValueError):
    """The SEG-Y file cannot be read as one 2D shot gather with usable geometry."""


@dataclass(frozen=True)
class ShotGather:
    """One shot gather. Every per-trace array is in file order."""

    data: NDArray[np.float64]
    """Samples, shape (n_traces, n_samples), in the file's amplitude units."""
    dt_s: float
    """Sample interval (s)."""
    t_first_s: float
    """Time of the first sample after the source origin time (s); may be negative."""
    shot_id: int
    """Field record number (bytes 9-12)."""
    receiver_id: NDArray[np.int64]
    """Trace number within the field record (bytes 13-16)."""
    source_x: float
    source_y: float
    source_z: float
    """Source elevation (m, positive up)."""
    receiver_x: NDArray[np.float64]
    receiver_y: NDArray[np.float64]
    receiver_z: NDArray[np.float64]
    """Receiver elevations (m, positive up)."""
    valid: NDArray[np.bool_]
    """False for traces marked dead (trace identification code 2)."""

    def __post_init__(self) -> None:
        if self.data.ndim != 2:
            raise ValueError(f"data has shape {self.data.shape}; expected (n_traces, n_samples).")
        n = self.data.shape[0]
        for name in ("receiver_id", "receiver_x", "receiver_y", "receiver_z", "valid"):
            shape = getattr(self, name).shape
            if shape != (n,):
                raise ValueError(f"{name} has shape {shape}; expected ({n},), one value per trace.")
        if not self.dt_s > 0:
            raise ValueError(f"Sample interval {self.dt_s} s is not positive.")

    @property
    def n_traces(self) -> int:
        return int(self.data.shape[0])

    @property
    def n_samples(self) -> int:
        return int(self.data.shape[1])

    def times(self) -> NDArray[np.float64]:
        """Sample times t_k = t_first + k dt (s after the source origin time)."""
        return self.t_first_s + self.dt_s * np.arange(self.n_samples)


def apply_scalar(values: NDArray[np.integer], scalar: NDArray[np.integer]) -> NDArray[np.float64]:
    """Apply SEG-Y coordinate or elevation scalars: positive multiplies, negative divides."""
    s = np.asarray(scalar, dtype=np.float64)
    factor = np.where(s > 0, s, 1.0)
    factor = np.where(s < 0, 1.0 / np.where(s < 0, -s, 1.0), factor)
    return np.asarray(values, dtype=np.float64) * factor


def _single(values: NDArray, what: str, path: Path, hint: str) -> float:
    """The one value shared by every trace; an error naming the field if traces differ."""
    unique = np.unique(values)
    if unique.size != 1:
        shown = ", ".join(str(v) for v in unique[:5].tolist())
        raise SegyGeometryError(f"{path}: {what} differs between traces ({shown}, ...). {hint}")
    return float(unique[0])


def read_shot_gather(path: Path) -> ShotGather:
    """Read one shot gather from a SEG-Y file (rev. 0 or 1, IEEE or IBM floats) with ObsPy."""
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(
            f"SEG-Y file not found: {path}. Inputs go where data/README.md says."
        )
    try:
        stream = obspy.read(str(path), format="SEGY", unpack_trace_headers=True)
    except Exception as exc:  # ObsPy raises several exception types for unreadable files
        raise SegyGeometryError(f"ObsPy cannot read {path} as SEG-Y rev. 0 or 1: {exc}") from exc
    if len(stream) == 0:
        raise SegyGeometryError(f"{path} contains no traces.")

    headers = [tr.stats.segy.trace_header for tr in stream]

    def field(name: str) -> NDArray[np.int64]:
        return np.array([getattr(h, name) for h in headers], dtype=np.int64)

    sample_counts = sorted({tr.stats.npts for tr in stream})
    if len(sample_counts) != 1:
        raise SegyGeometryError(
            f"{path}: traces have different sample counts {sample_counts}; a shot gather needs "
            "one common time axis."
        )
    trace_us = field("sample_interval_in_ms_for_this_trace")  # this field holds microseconds
    binary_us = int(stream.stats.binary_file_header.sample_interval_in_microseconds)
    interval_us = np.where(trace_us > 0, trace_us, binary_us)
    if np.any(interval_us <= 0):
        raise SegyGeometryError(
            f"{path}: no sample interval in the trace headers (bytes 117-118) or in the binary "
            "header (bytes 3217-3218)."
        )
    same_axis = "All traces of a shot gather must share one time axis."
    dt_us = _single(interval_us, "the sample interval", path, same_axis)
    delay_ms = _single(field("delay_recording_time"), "the delay recording time", path, same_axis)

    shot_id = _single(
        field("original_field_record_number"),
        "the field record number (bytes 9-12)",
        path,
        "Files holding several shots are not supported yet (Q-003 in STATUS.md); write one "
        "file per shot.",
    )
    receiver_id = field("trace_number_within_the_original_field_record")
    if np.unique(receiver_id).size != receiver_id.size:
        raise SegyGeometryError(
            f"{path}: trace numbers within the field record (bytes 13-16) repeat. Each receiver "
            "needs its own number, which keys it to the reference and pick files."
        )

    units = sorted(set(field("coordinate_units").tolist()))
    if not set(units) <= LENGTH_UNIT_CODES:
        raise SegyGeometryError(
            f"{path}: coordinate units (bytes 89-90) are {units}; only 1 (length, metres) is "
            "supported. Convert the coordinates to projected metres."
        )

    coord_scalar = field("scalar_to_be_applied_to_all_coordinates")
    elev_scalar = field("scalar_to_be_applied_to_all_elevations_and_depths")
    source_x = apply_scalar(field("source_coordinate_x"), coord_scalar)
    source_y = apply_scalar(field("source_coordinate_y"), coord_scalar)
    source_z = apply_scalar(field("surface_elevation_at_source"), elev_scalar) - apply_scalar(
        field("source_depth_below_surface"), elev_scalar
    )
    one_source = "A file holds one shot, so every trace must give the same source position."

    return ShotGather(
        data=np.vstack([tr.data for tr in stream]).astype(np.float64),
        dt_s=dt_us / 1e6,
        t_first_s=delay_ms / 1e3,
        shot_id=int(shot_id),
        receiver_id=receiver_id,
        source_x=_single(source_x, "the source X coordinate", path, one_source),
        source_y=_single(source_y, "the source Y coordinate", path, one_source),
        source_z=_single(source_z, "the source elevation", path, one_source),
        receiver_x=apply_scalar(field("group_coordinate_x"), coord_scalar),
        receiver_y=apply_scalar(field("group_coordinate_y"), coord_scalar),
        receiver_z=apply_scalar(field("receiver_group_elevation"), elev_scalar),
        valid=field("trace_identification_code") != DEAD_TRACE_CODE,
    )
