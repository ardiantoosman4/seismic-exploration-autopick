"""Reference first-break files (data/README.md), with the optional columns of version 2."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
from segy_factory import write_gather

from sepick.io.picks import ReferenceFileError, join_reference, read_reference_times
from sepick.io.segy_reader import read_shot_gather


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


def test_join_reports_every_kind_of_mismatch(tmp_path: Path) -> None:
    """dataset_check design, Method step 2: each mismatch is listed by IDs, none raises."""
    segy = tmp_path / "shot.sgy"
    write_gather(
        segy,
        receiver_x=[0.0, 10.0, 20.0, 30.0, 40.0],
        receiver_id=[11, 12, 13, 14, 15],
        dead=[3, 4],
    )
    gather = read_shot_gather(segy)
    reference = read_reference_times(
        write(
            tmp_path,
            "# reference first-break file, format 2 (generator)\n"
            "shot_id,receiver_id,first_break_ms\n"
            "1,11,100.0\n"  # live, with time
            "1,12,\n"  # live, empty time
            "1,14,104.0\n"  # dead, with time
            "1,15,\n"  # dead, empty time: fine
            "1,99,9.0\n"  # no such trace
            "2,11,9.0\n",  # another shot
        )
    )
    joined = join_reference(gather, reference)

    assert reference.format_version == 2
    np.testing.assert_allclose(joined.time_s[[0, 3]], [0.100, 0.104])
    assert np.isnan(joined.time_s[[1, 2, 4]]).all()
    np.testing.assert_array_equal(joined.has_row, [True, True, False, True, True])
    assert joined.rows_without_trace == ((1, 99), (2, 11))
    assert joined.traces_without_row == (13,)
    assert joined.live_traces_without_time == (12,)
    assert joined.dead_traces_with_time == (14,)
    assert not joined.follows_the_format


def test_join_of_a_complete_reference(tmp_path: Path) -> None:
    segy = tmp_path / "shot.sgy"
    write_gather(segy, receiver_x=[0.0, 10.0], receiver_id=[1, 2])
    reference = read_reference_times(
        write(tmp_path, "shot_id,receiver_id,first_break_ms\n1,2,20.0\n1,1,10.0\n")
    )
    joined = join_reference(read_shot_gather(segy), reference)

    np.testing.assert_allclose(joined.time_s, [0.010, 0.020])  # file order of the gather
    assert joined.follows_the_format and reference.format_version is None
    assert not (joined.traces_without_row or joined.live_traces_without_time)


def test_the_join_carries_onset_and_path_columns(tmp_path: Path) -> None:
    segy = tmp_path / "shot.sgy"
    write_gather(segy, receiver_x=[0.0, 10.0, 20.0], receiver_id=[1, 2, 3])
    reference = read_reference_times(
        write(
            tmp_path,
            "shot_id,receiver_id,first_break_ms,waveform_onset_ms,path\n"
            "1,3,30.0,25.0,direct\n1,1,10.0,,direct along the surface\n",
        )
    )
    joined = join_reference(read_shot_gather(segy), reference)

    np.testing.assert_allclose(reference.onset_s, [0.025, np.nan])
    assert joined.onset_s is not None and joined.onset_s[2] == pytest.approx(0.025)
    assert np.isnan(joined.onset_s[:2]).all()
    assert joined.path == ("direct along the surface", "", "direct")
