"""Band-pass filtering (M5; single_trace_onset design, Method, step 2).

The filter is a causal Butterworth band-pass applied forward only. A causal filter never moves
energy before the onset, unlike a zero-phase (forward-backward) one; it delays the signal
instead, by its group delay, which is reported rather than corrected.
"""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray
from scipy import signal


def _bandpass_sos(dt_s: float, low_hz: float, high_hz: float, order: int) -> NDArray[np.float64]:
    nyquist = 0.5 / dt_s
    if not 0 < low_hz < high_hz < nyquist:
        raise ValueError(
            f"Band {low_hz}-{high_hz} Hz is not inside (0, {nyquist:g}) Hz, the Nyquist range for "
            f"a {dt_s * 1e3:g} ms sample interval. Choose 0 < low < high < Nyquist."
        )
    if order < 1:
        raise ValueError(f"Filter order {order} must be at least 1.")
    return signal.butter(order, [low_hz, high_hz], btype="bandpass", fs=1.0 / dt_s, output="sos")


def bandpass_causal(
    data: NDArray[np.floating], dt_s: float, low_hz: float, high_hz: float, order: int
) -> NDArray[np.float64]:
    """Causal Butterworth band-pass along the last axis.

    ``order`` is SciPy's ``butter`` order N; the band-pass has 2N poles. ``dt_s`` in s, the band
    in Hz. The output sample k depends only on input samples 0..k.
    """
    sos = _bandpass_sos(dt_s, low_hz, high_hz, order)
    return signal.sosfilt(sos, np.asarray(data, dtype=np.float64), axis=-1)


def group_delay_s(
    dt_s: float, low_hz: float, high_hz: float, order: int, frequency_hz: float
) -> float:
    """Group delay of ``bandpass_causal`` at ``frequency_hz`` (s): how late the energy near that
    frequency arrives after filtering."""
    b, a = signal.sos2tf(_bandpass_sos(dt_s, low_hz, high_hz, order))
    _, delay_samples = signal.group_delay((b, a), w=[frequency_hz], fs=1.0 / dt_s)
    return float(delay_samples[0]) * dt_s
