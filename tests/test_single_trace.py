"""Single-trace onset log-likelihood ratio (V5 §5, R-009; M5 criterion 1)."""

from __future__ import annotations

import numpy as np
import pytest

from sepick.likelihood.single_trace import best_onset, onset_llr


def test_peaks_at_a_known_variance_change() -> None:
    rng = np.random.default_rng(3)
    change = 300
    trace = np.concatenate([rng.normal(0, 1, change), rng.normal(0, 5, 300)])
    llr = onset_llr(trace, min_segment=20, variance_floor_relative=1e-12)
    assert abs(int(best_onset(llr)[0]) - change) <= 3


def test_matches_the_formula_and_is_scale_free() -> None:
    trace = np.array([0.1, -0.2, 0.1, 2.0, -3.0, 2.5, -1.0, 0.5])
    n, k = trace.size, 3
    var0, var1, var2 = np.mean(trace**2), np.mean(trace[:k] ** 2), np.mean(trace[k:] ** 2)
    expected = 0.5 * (n * np.log(var0) - k * np.log(var1) - (n - k) * np.log(var2))
    llr = onset_llr(trace, min_segment=2, variance_floor_relative=1e-12)
    assert llr[k] == pytest.approx(expected)
    np.testing.assert_allclose(onset_llr(1e-4 * trace, 2, 1e-12), llr)


def test_segments_shorter_than_the_minimum_are_undefined() -> None:
    llr = onset_llr(np.arange(1.0, 101.0), min_segment=10, variance_floor_relative=1e-12)
    assert np.isnan(llr[:10]).all() and np.isnan(llr[91:]).all()
    assert np.isfinite(llr[10:91]).all()


def test_a_silent_start_uses_the_floor_and_a_zero_trace_has_no_onset() -> None:
    trace = np.concatenate([np.zeros(50), np.ones(50)])
    llr = onset_llr(trace, min_segment=5, variance_floor_relative=1e-12)
    assert np.isfinite(llr[5:96]).all() and best_onset(llr)[0] == 50
    assert best_onset(onset_llr(np.zeros(40), 5, 1e-12))[0] == -1


def test_a_gather_is_each_of_its_traces() -> None:
    rng = np.random.default_rng(7)
    gather = rng.normal(0, 1, (3, 120)) * np.where(np.arange(120) < 60, 1.0, 4.0)
    whole = onset_llr(gather, 10, 1e-12)
    for i in range(3):
        np.testing.assert_allclose(whole[i], onset_llr(gather[i], 10, 1e-12))


@pytest.mark.parametrize(("min_segment", "floor"), [(0, 1e-12), (5, 0.0)])
def test_bad_parameters_are_refused(min_segment: int, floor: float) -> None:
    with pytest.raises(ValueError):
        onset_llr(np.ones(20), min_segment, floor)


def test_a_fall_in_variance_scores_zero() -> None:
    """R-009: H_1 allows only a rise in variance."""
    trace = np.array([2.0, -3.0, 2.5, -2.0, 0.1, -0.2, 0.1, 0.05])
    llr = onset_llr(trace, min_segment=2, variance_floor_relative=1e-12)
    assert llr[4] == 0.0 and np.nanmin(llr) >= 0.0


def test_strong_early_energy_and_a_quiet_tail_pick_the_onset() -> None:
    """The near-shot failure of run 20261219-135024-baseline, on a synthetic trace."""
    rng = np.random.default_rng(5)
    quiet, burst, tail = 100, 150, 1000
    trace = np.concatenate(
        [rng.normal(0, 1e-3, quiet), rng.normal(0, 1.0, burst), rng.normal(0, 1e-2, tail)]
    )
    llr = onset_llr(trace, min_segment=20, variance_floor_relative=1e-12)
    assert abs(int(best_onset(llr)[0]) - quiet) <= 3


def test_a_trace_that_only_gets_quieter_has_no_onset() -> None:
    trace = np.concatenate([np.full(50, 5.0), np.full(50, 1.0)]) * np.tile([1.0, -1.0], 50)
    llr = onset_llr(trace, min_segment=5, variance_floor_relative=1e-12)
    assert np.nanmax(llr) == 0.0 and best_onset(llr)[0] == -1
