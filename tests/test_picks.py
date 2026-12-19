"""Reference first-break files (data/README.md), with the optional columns of version 2."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from sepick.io.picks import ReferenceFileError, read_reference_times


def write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "shot.firstbreaks.csv"
    path.write_text(text, encoding="utf-8", newline="")
    return path


def test_format_1_with_comments_extra_columns_and_empty_cells(tmp_path: Path) -> None:
    path = write(
        tmp_path,
        "# time_definition: kinematic\n# source: closed form\n"
        "shot_id,receiver_id,first_break_ms,waveform_onset_ms\n"
        "1,1,152.413,155.0\n1,2,148.027,\n1,3,,\n",
    )
    reference = read_reference_times(path)

    assert reference.comments == ("time_definition: kinematic", "source: closed form")
    np.testing.assert_array_equal(reference.receiver_id, [1, 2, 3])
    np.testing.assert_allclose(reference.time_s[:2], [0.152413, 0.148027])
    assert np.isnan(reference.time_s[2])
    looked_up = reference.lookup(1, np.array([3, 2, 9]))
    assert np.isnan(looked_up[0]) and looked_up[1] == pytest.approx(0.148027)
    assert np.isnan(looked_up[2])  # no row
    assert np.isnan(reference.lookup(2, np.array([1]))).all()  # other shot
    assert not reference.has_slowness and reference.lookup_path(1, np.array([1])) is None
    with pytest.raises(ReferenceFileError, match="px_ms_per_m"):
        reference.lookup_slowness(1, np.array([1]))


def test_slowness_and_path_columns(tmp_path: Path) -> None:
    path = write(
        tmp_path,
        "shot_id,receiver_id,first_break_ms,px_ms_per_m,pelev_ms_per_m,path\n"
        "1,1,20.0,-0.625000,0.012500,direct\n"
        "1,2,10.0,,,\n"
        "1,3,30.0,0.400000,-0.480000,refracted through layer 'sediment'\n",
    )
    reference = read_reference_times(path)

    assert reference.has_slowness
    dtdx, dtdz = reference.lookup_slowness(1, np.array([3, 1, 2, 7]))
    np.testing.assert_allclose(dtdx[:2], [0.4e-3, -0.625e-3])  # ms/m -> s/m
    np.testing.assert_allclose(dtdz[:2], [-0.48e-3, 0.0125e-3])
    assert np.isnan(dtdx[2:]).all() and np.isnan(dtdz[2:]).all()  # empty cell; no row
    assert reference.lookup_path(1, np.array([3, 1, 2, 7])) == (
        "refracted through layer 'sediment'",
        "direct",
        "",
        "",
    )


def test_crlf_line_endings(tmp_path: Path) -> None:
    path = write(tmp_path, "shot_id,receiver_id,first_break_ms\r\n1,1,10.5\r\n")
    assert read_reference_times(path).time_s[0] == pytest.approx(0.0105)


@pytest.mark.parametrize(
    ("text", "match"),
    [
        ("shot_id;receiver_id;first_break_ms\n1;1;10,5\n", "missing column"),
        ("shot_id,receiver_id,first_break_ms\n1,1,10\n1,1,11\n", "appears twice"),
        ("shot_id,receiver_id,first_break_ms\n1,x,10\n", "line 2"),
        ("shot_id,receiver_id,first_break_ms,px_ms_per_m\n1,1,10,0.5\n", "come together"),
        ("shot_id,receiver_id,first_break_ms,px_ms_per_m,pelev_ms_per_m\n1,1,10,0,5;\n", "line 2"),
    ],
)
def test_malformed_files_are_refused(tmp_path: Path, text: str, match: str) -> None:
    with pytest.raises(ReferenceFileError, match=match):
        read_reference_times(write(tmp_path, text))


def test_missing_file(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="firstbreaks.csv"):
        read_reference_times(tmp_path / "absent.firstbreaks.csv")
