"""Trace QC (M5 criterion 2), on SEG-Y files written to tmp_path."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
from segy_factory import write_gather

from sepick.io.segy_reader import read_shot_gather
from sepick.preprocessing.trace_qc import trace_qc


def test_each_rule_flags_its_trace(tmp_path: Path) -> None:
    rng = np.random.default_rng(1)
    samples = rng.normal(0, 1, (6, 40))
    samples[1] = 0.0  # all zeros
    samples[2] = 3.0  # flat: a constant offset
    samples[3, 7] = np.nan  # a non-finite sample
    path = tmp_path / "qc.sgy"
    write_gather(
        path, receiver_x=[0.0, 10, 20, 30, 40, 50], dead=[4], n_samples=40, samples=samples
    )
    gather = read_shot_gather(path)

    qc = trace_qc(gather.data, gather.valid, flat_relative_std=1e-6)

    np.testing.assert_array_equal(qc.valid, [True, False, False, False, False, True])
    assert [qc.reasons(i) for i in range(6)] == [
        (),
        ("all_zero",),
        ("flat",),
        ("non_finite",),
        ("marked_dead",),
        (),
    ]


def test_a_weak_trace_is_not_flat() -> None:
    data = np.vstack([np.sin(np.arange(50.0)), 1e-4 * np.sin(np.arange(50.0))])
    assert trace_qc(data, np.ones(2, dtype=bool), 1e-6).valid.all()


def test_a_gather_of_dead_traces() -> None:
    qc = trace_qc(np.zeros((2, 10)), np.array([False, True]), 1e-6)
    assert not qc.valid.any() and not qc.flat.any()


def test_shapes_are_checked() -> None:
    with pytest.raises(ValueError, match="one per trace"):
        trace_qc(np.zeros((2, 10)), np.ones(3, dtype=bool), 1e-6)
