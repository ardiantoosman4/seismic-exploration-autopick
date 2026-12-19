"""FilterPicker (Lomax, Satriano and Vassallo 2012) as a single-trace comparison picker (R-010).

This module wraps ``FilterPicker`` from the PyPI package ``filterpicker`` (S-006), Matteo
Bagagli's NumPy implementation of the algorithm. In outline:

- a bank of recursive filters splits the trace into bands. Band n (n = 1 ... B-1) has its corner
  at period 2^n dt, where 2^B dt is ``filter_window_s`` rounded up to a power of two;
- in each band, the characteristic function is the envelope's excess over its running mean, in
  units of its running standard deviation. Both run with the time constant
  ``longterm_window_s``, and the function is capped at 5 S1;
- a trigger is a sample where the largest characteristic function over the bands exceeds S1
  (``threshold_1``) and its mean over ``t_up_s`` exceeds S2 (``threshold_2``);
- the pick moves back from the trigger to where the triggering band's characteristic function
  last fell below its own slow running average.

Triggers within ``longterm_window_s`` of the record start are discarded. FilterPicker also returns
an uncertainty for each pick; it is discarded here, since arrival-time uncertainty is out of the
project's scope (R-001).

The pick of a trace is its first FilterPicker pick. A trace with no pick, an all-zero trace, or a
trace with a non-finite sample has none. Times are in seconds; the result is a sample index.
"""

from __future__ import annotations

import numpy as np
from filterpicker.filterpicker import FilterPicker
from numpy.typing import NDArray


def first_picks(
    data: NDArray[np.floating],
    dt_s: float,
    filter_window_s: float,
    longterm_window_s: float,
    t_up_s: float,
    threshold_1: float,
    threshold_2: float,
) -> NDArray[np.int64]:
    """Sample index of each trace's first FilterPicker pick; -1 where the trace has none.

    ``data`` has shape (n_samples,) or (n_traces, n_samples). Indices count from the first sample.
    """
    for name, value in (
        ("dt_s", dt_s),
        ("filter_window_s", filter_window_s),
        ("longterm_window_s", longterm_window_s),
        ("t_up_s", t_up_s),
        ("threshold_1", threshold_1),
        ("threshold_2", threshold_2),
    ):
        if not value > 0:
            raise ValueError(f"{name} is {value}; it must be positive.")
    traces = np.atleast_2d(np.asarray(data, dtype=np.float64))
    duration_s = traces.shape[1] * dt_s
    if longterm_window_s >= duration_s:
        raise ValueError(
            f"longterm_window_s is {longterm_window_s} s but the record lasts {duration_s} s; "
            "FilterPicker discards every trigger within it. Use a shorter window."
        )
    index = np.full(traces.shape[0], -1, dtype=np.int64)
    for j, trace in enumerate(traces):
        if not np.all(np.isfinite(trace)) or not np.any(trace):
            continue
        picker = FilterPicker(
            dt_s,
            trace,
            filter_window=filter_window_s,
            longterm_window=longterm_window_s,
            t_up=t_up_s,
            threshold_1=threshold_1,
            threshold_2=threshold_2,
        )
        times_s, _uncertainty, _band = picker.run()  # uncertainty discarded (R-001)
        if np.size(times_s):
            index[j] = int(np.rint(np.min(times_s) / dt_s))
    return index
