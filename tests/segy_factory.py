"""Write small SEG-Y shot gathers for tests, into ``tmp_path`` only (binary fixtures are never
committed). Positions are given in metres and stored with the SEG-Y scalars, as a field file would.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import numpy as np
import obspy
from numpy.typing import NDArray
from obspy.core import AttribDict
from obspy.io.segy.segy import SEGYBinaryFileHeader, SEGYTraceHeader

FILE_HEADER_BYTES = 3600  # textual (3200) + binary (400); no extended textual headers
TRACE_HEADER_BYTES = 240
TRACE_INTERVAL_OFFSET = 116  # bytes 117-118 of the trace header, 0-based


def stored(value: float, scalar: int) -> int:
    """Integer header value that gives ``value`` after the SEG-Y scalar is applied."""
    if scalar < 0:
        return round(value * -scalar)
    if scalar > 0:
        return round(value / scalar)
    return round(value)


def write_gather(
    path: Path,
    receiver_x: Sequence[float],
    receiver_z: Sequence[float] | None = None,
    receiver_y: Sequence[float] | None = None,
    *,
    source_x: float = 0.0,
    source_y: float = 0.0,
    source_surface_z: float = 0.0,
    source_depth: float = 0.0,
    shot_id: int | Sequence[int] = 1,
    receiver_id: Sequence[int] | None = None,
    dead: Sequence[int] = (),
    delay_ms: int = 0,
    dt_us: int = 1000,
    n_samples: int = 50,
    coord_scalar: int = -100,
    elev_scalar: int = -100,
    coordinate_units: int = 1,
    data_encoding: int = 5,
    zero_trace_interval: bool = False,
    samples: NDArray[np.floating] | None = None,
) -> NDArray[np.float32]:
    """Write a one-shot gather and return its samples.

    ``dead`` lists 0-based trace indices marked dead (code 2). Sample k of trace i is i + k / 100.
    ``data_encoding`` is 5 (IEEE float) or 1 (IBM float). With ``zero_trace_interval`` the trace
    headers carry no sample interval, so only the binary header gives it. ``samples``, of shape
    (n_traces, n_samples), replaces the default samples.
    """
    n = len(receiver_x)
    rz = np.zeros(n) if receiver_z is None else np.asarray(receiver_z, dtype=float)
    ry = np.zeros(n) if receiver_y is None else np.asarray(receiver_y, dtype=float)
    ids = list(range(1, n + 1)) if receiver_id is None else list(receiver_id)
    shots = [shot_id] * n if isinstance(shot_id, int) else list(shot_id)

    if samples is None:
        data = np.array([i + np.arange(n_samples) / 100.0 for i in range(n)], dtype=np.float32)
    else:
        data = np.asarray(samples, dtype=np.float32)
        if data.shape != (n, n_samples):
            raise ValueError(f"samples has shape {data.shape}; expected ({n}, {n_samples}).")
    stream = obspy.Stream()
    for i in range(n):
        trace = obspy.Trace(data[i].copy())
        trace.stats.delta = dt_us / 1e6
        h = SEGYTraceHeader()
        h.original_field_record_number = shots[i]
        h.trace_number_within_the_original_field_record = ids[i]
        h.trace_identification_code = 2 if i in dead else 1
        h.scalar_to_be_applied_to_all_coordinates = coord_scalar
        h.scalar_to_be_applied_to_all_elevations_and_depths = elev_scalar
        h.source_coordinate_x = stored(source_x, coord_scalar)
        h.source_coordinate_y = stored(source_y, coord_scalar)
        h.group_coordinate_x = stored(receiver_x[i], coord_scalar)
        h.group_coordinate_y = stored(ry[i], coord_scalar)
        h.receiver_group_elevation = stored(rz[i], elev_scalar)
        h.surface_elevation_at_source = stored(source_surface_z, elev_scalar)
        h.source_depth_below_surface = stored(source_depth, elev_scalar)
        h.coordinate_units = coordinate_units
        h.delay_recording_time = delay_ms
        trace.stats.segy = AttribDict({"trace_header": h})
        stream.append(trace)
    binary = SEGYBinaryFileHeader()
    binary.sample_interval_in_microseconds = dt_us
    binary.number_of_samples_per_data_trace = n_samples
    binary.data_sample_format_code = data_encoding
    stream.stats = AttribDict({"textual_file_header": b" " * 3200, "binary_file_header": binary})
    stream.write(str(path), format="SEGY", data_encoding=data_encoding)

    if zero_trace_interval:  # ObsPy always fills the field, so clear it in the written bytes
        raw = bytearray(path.read_bytes())
        trace_bytes = TRACE_HEADER_BYTES + 4 * n_samples
        for i in range(n):
            start = FILE_HEADER_BYTES + i * trace_bytes + TRACE_INTERVAL_OFFSET
            raw[start : start + 2] = b"\x00\x00"
        path.write_bytes(bytes(raw))
    return data
