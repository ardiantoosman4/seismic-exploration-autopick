"""FilterPicker wrapper (R-010): first pick per trace, no pick, and input checks."""

from __future__ import annotations

import numpy as np
import pytest

from sepick.benchmarks.filter_picker import first_picks

DT = 1e-3
SETTINGS = {
    "filter_window_s": 0.256,
    "longterm_window_s": 0.05,
    "t_up_s": 0.02,
    "threshold_1": 10.0,
    "threshold_2": 10.0,
}


def onset_trace(onset: int, n: int = 1000, seed: int = 0) -> np.ndarray:
    """White noise whose standard deviation rises a hundredfold at sample ``onset``."""
    rng = np.random.default_rng(seed)
    trace = rng.normal(0.0, 0.01, n)
    trace[onset:] = rng.normal(0.0, 1.0, n - onset)
    return trace


def test_the_pick_is_near_a_strong_onset() -> None:
    pick = first_picks(onset_trace(400), DT, **SETTINGS)
    assert pick.shape == (1,) and 395 <= pick[0] <= 410


def test_each_trace_of_a_gather_is_picked_on_its_own() -> None:
    gather = np.vstack([onset_trace(300, seed=1), onset_trace(600, seed=2)])
    picks = first_picks(gather, DT, **SETTINGS)
    np.testing.assert_array_equal(picks, [first_picks(row, DT, **SETTINGS)[0] for row in gather])
    assert picks[0] < picks[1]


def test_noise_alone_zeros_and_non_finite_traces_have_no_pick() -> None:
    noise = np.random.default_rng(3).normal(0.0, 1.0, 1000)
    bad = onset_trace(400)
    bad[10] = np.nan
    picks = first_picks(np.vstack([noise, np.zeros(1000), bad]), DT, **SETTINGS)
    np.testing.assert_array_equal(picks, [-1, -1, -1])


@pytest.mark.parametrize(
    ("name", "value"), [("threshold_1", 0.0), ("t_up_s", -1.0), ("longterm_window_s", 2.0)]
)
def test_bad_settings_are_refused(name: str, value: float) -> None:
    with pytest.raises(ValueError, match=name):
        first_picks(np.zeros(1000), DT, **{**SETTINGS, name: value})
