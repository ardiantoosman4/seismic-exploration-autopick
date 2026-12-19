"""Causal band-pass (single_trace_onset design, Method, step 2)."""

from __future__ import annotations

import numpy as np
import pytest

from sepick.preprocessing.filtering import bandpass_causal, group_delay_s

DT = 1e-3


def test_no_energy_before_an_impulse() -> None:
    trace = np.zeros(400)
    trace[150] = 1.0
    out = bandpass_causal(trace, DT, 2.0, 40.0, 4)
    assert np.all(out[:150] == 0.0) and np.abs(out[150:]).max() > 0


def test_passband_kept_and_out_of_band_removed() -> None:
    t = np.arange(4000) * DT
    inside = bandpass_causal(np.sin(2 * np.pi * 12 * t), DT, 2.0, 40.0, 4)
    outside = bandpass_causal(np.sin(2 * np.pi * 150 * t), DT, 2.0, 40.0, 4)
    assert np.abs(inside[2000:]).max() == pytest.approx(1.0, abs=0.05)
    assert np.abs(outside[2000:]).max() < 0.01


def test_group_delay_is_positive_and_filters_each_trace() -> None:
    assert 0 < group_delay_s(DT, 2.0, 40.0, 4, 12.0) < 0.1
    gather = np.random.default_rng(2).normal(size=(3, 200))
    whole = bandpass_causal(gather, DT, 2.0, 40.0, 4)
    np.testing.assert_allclose(whole[1], bandpass_causal(gather[1], DT, 2.0, 40.0, 4))


@pytest.mark.parametrize(("low", "high"), [(0.0, 40.0), (40.0, 2.0), (2.0, 600.0)])
def test_bands_outside_the_nyquist_range_are_refused(low: float, high: float) -> None:
    with pytest.raises(ValueError, match="Nyquist"):
        bandpass_causal(np.zeros(10), DT, low, high, 4)
