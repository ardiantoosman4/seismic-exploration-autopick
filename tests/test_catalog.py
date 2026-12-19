"""The dataset catalogue, data/catalog.yaml (M4; docs/experiments/dataset_check/README.md)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from sepick.experiment import Catalog, load_config, repository_path, sha256

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "data" / "catalog.yaml"
HASH = "0" * 64


def entry(**changes: Any) -> dict[str, Any]:
    base = {
        "id": "shot_a",
        "model": "model_a",
        "origin": "synthetic",
        "segy": "data/synthetic/a/shot_a.sgy",
        "segy_sha256": HASH,
        "reference": "data/synthetic/a/shot_a.firstbreaks.csv",
        "reference_sha256": HASH,
        "split": "development",
        "scenario": "flat",
        "degradations": [],
        "wavelet": "minimum_phase",
        "provenance": "a test",
    }
    return base | changes


def catalog(*entries: dict[str, Any]) -> Catalog:
    return Catalog.model_validate({"version": 1, "gathers": list(entries)})


def test_the_committed_catalogue_validates() -> None:
    assert load_config(CATALOG, Catalog).gathers


@pytest.mark.parametrize(
    ("changes", "match"),
    [
        ({"scenario": "hilly"}, "scenario"),
        ({"split": "training"}, "split"),
        ({"wavelet": "ricker"}, "wavelet"),
        ({"degradations": ["rain"]}, "degradations"),
        ({"degradations": ["noise", "noise"]}, "listed twice"),
        ({"segy_sha256": "ABC"}, "segy_sha256"),
        ({"id": "shot_b"}, "stem"),
        ({"reference_sha256": None}, "together"),
        ({"colour": "blue"}, "colour"),
    ],
)
def test_bad_entries_are_refused(changes: dict[str, Any], match: str) -> None:
    with pytest.raises(ValidationError, match=match):
        catalog(entry(**changes))


def test_repeated_ids_and_split_models_are_refused() -> None:
    with pytest.raises(ValidationError, match="more than once"):
        catalog(entry(), entry())
    other = entry(id="shot_b", segy="data/synthetic/a/shot_b.sgy", split="test")
    with pytest.raises(ValidationError, match="share a split"):
        catalog(entry(), other)
    catalog(entry(), other | {"model": "model_b"})  # another model may be in another split


def test_a_gather_without_reference() -> None:
    gather = catalog(entry(reference=None, reference_sha256=None)).gathers[0]
    assert gather.reference is None


def test_primary_reference_column_follows_the_wavelet() -> None:
    """R-007: the kinematic time is primary only on minimum-phase gathers."""
    for wavelet, primary in [
        ("minimum_phase", "first_break_ms"),
        ("zero_phase", None),
        ("unknown", None),
    ]:
        assert catalog(entry(wavelet=wavelet)).gathers[0].primary_reference_column == primary


def test_no_experiment_names_a_test_gather_before_m9() -> None:
    """R-008 and V5 §11.4: test gathers are evaluated once, with the frozen configuration."""
    test_gathers = [g for g in load_config(CATALOG, Catalog).gathers if g.split == "test"]
    configs = sorted((ROOT / "experiments").glob("*/config*.yaml"))
    assert configs
    for config in configs:
        text = config.read_text(encoding="utf-8")
        for gather in test_gathers:
            named = [gather.id, gather.segy, gather.reference or gather.segy]
            assert not any(name in text for name in named), f"{config} names {gather.id}"


@pytest.mark.data
def test_catalogued_files_have_their_hashes() -> None:
    present = 0
    for gather in load_config(CATALOG, Catalog).gathers:
        for relative, expected in [
            (gather.segy, gather.segy_sha256),
            (gather.reference, gather.reference_sha256),
        ]:
            if relative is None:
                continue
            path = repository_path(ROOT, relative)
            if path.is_file():
                present += 1
                assert sha256(path) == expected, f"{relative} differs from the catalogue"
    if not present:
        pytest.skip("No catalogued file is present under data/.")


def test_snr_db_comes_exactly_with_noise() -> None:
    """single_trace_onset design, choice 5."""
    assert catalog(entry(degradations=["noise"], snr_db=10.0)).gathers[0].snr_db == 10.0
    with pytest.raises(ValidationError, match="snr_db"):
        catalog(entry(degradations=["noise"]))
    with pytest.raises(ValidationError, match="snr_db"):
        catalog(entry(snr_db=10.0))
