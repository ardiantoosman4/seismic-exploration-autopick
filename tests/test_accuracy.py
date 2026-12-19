"""Accuracy, coverage and QC agreement (V5 §14.1, §14.2) on hand-computed cases."""

from __future__ import annotations

import numpy as np
import pytest

from sepick.evaluation.accuracy import accuracy, hit_share
from sepick.evaluation.coverage import coverage, qc_agreement

DT = 1e-3


def test_accuracy_by_hand() -> None:
    pick = np.array([0.100, 0.2015, 0.298, np.nan, 0.410, 0.500])
    reference = np.array([0.100, 0.200, 0.300, 0.400, 0.400, np.nan])
    result = accuracy(pick, reference, DT, tolerance_s=0.005)
    errors = np.array([0.0, 0.0015, -0.002, 0.010])

    assert result.n == 4
    assert result.mae_s == pytest.approx(np.mean(np.abs(errors)))
    assert result.rmse_s == pytest.approx(np.sqrt(np.mean(errors**2)))
    assert result.median_abs_s == pytest.approx(0.00175)
    assert result.mean_signed_s == pytest.approx(errors.mean())
    assert result.median_signed_s == pytest.approx(0.00075)
    assert result.within_1_sample == pytest.approx(0.25)
    assert result.within_2_samples == pytest.approx(0.75)
    assert result.within_tolerance == pytest.approx(0.75)
    assert result.as_ms()["mae_ms"] == pytest.approx(result.mae_s * 1e3)


def test_errors_of_exactly_one_sample_count_as_within() -> None:
    result = accuracy(np.array([0.101, 0.098]), np.array([0.100, 0.100]), DT, 0.005)
    assert result.within_1_sample == 0.5 and result.within_2_samples == 1.0


def test_nothing_to_score() -> None:
    result = accuracy(np.array([np.nan]), np.array([0.1]), DT, 0.005)
    assert result.n == 0 and np.isnan(result.mae_s)


def test_coverage_and_qc_agreement() -> None:
    assert coverage(np.array([True, False, True, True])) == 0.75
    agreement = qc_agreement(np.array([True, False, True, False]), np.array([1, 2, 3, 4]), {1, 2})
    assert agreement.flagged_and_known == (1,) and agreement.missed == (2,)
    assert agreement.extra == (3,) and not agreement.exact
    assert qc_agreement(np.zeros(2, dtype=bool), np.array([1, 2]), set()).exact
    with pytest.raises(ValueError, match="not in the gather"):
        qc_agreement(np.zeros(1, dtype=bool), np.array([1]), {9})


def test_hit_share_counts_unpicked_traces_as_misses() -> None:
    pick = np.array([0.100, 0.2049, np.nan, 0.300, 0.5])
    reference = np.array([0.100, 0.200, 0.300, 0.320, np.nan])
    assert hit_share(pick, reference, DT, tolerance_s=0.005) == pytest.approx(0.5)
    assert np.isnan(hit_share(pick, np.full(5, np.nan), DT, 0.005))
