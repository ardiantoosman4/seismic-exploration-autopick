"""Orchestration: config validation, run folders that never overwrite, manifests, metrics."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import numpy as np
import pytest
import yaml
from pydantic import ValidationError

from sepick import experiment
from sepick.experiment import (
    ConfigError,
    CrossoverConfig,
    FilterPickerGridConfig,
    FilterPickerTuningConfig,
    GeometryValidationConfig,
    PickerConfig,
    SingleTraceOnsetConfig,
    StrictModel,
    git_state,
    load_config,
    repository_path,
    start_run,
    to_plain,
)

EXPERIMENTS = Path(__file__).resolve().parents[1] / "experiments"


class Small(StrictModel):
    label: str
    value: float


def test_config_is_validated_and_typos_are_errors(tmp_path: Path) -> None:
    good, typo = tmp_path / "good.yaml", tmp_path / "typo.yaml"
    good.write_text("label: a\nvalue: 1.5\n", encoding="utf-8")
    typo.write_text("label: a\nvalue: 1.5\nvalu: 2\n", encoding="utf-8")

    assert load_config(good, Small).value == 1.5
    with pytest.raises(ConfigError, match="valu"):
        load_config(typo, Small)
    with pytest.raises(ConfigError, match="not found"):
        load_config(tmp_path / "absent.yaml", Small)


def test_repository_paths_are_relative_with_slashes(tmp_path: Path) -> None:
    assert (
        repository_path(tmp_path, "data/synthetic/a.sgy")
        == tmp_path / "data" / "synthetic" / "a.sgy"
    )
    for bad in ("data\\a.sgy", "/data/a.sgy"):
        with pytest.raises(ConfigError, match="relative"):
            repository_path(tmp_path, bad)


def test_plain_values_for_json() -> None:
    plain = to_plain({"a": np.float64("nan"), "b": [np.int64(3), np.inf], "c": np.bool_(True)})
    assert plain == {"a": None, "b": [3, None], "c": True}


def test_outside_a_repository_the_state_is_unknown_and_dirty(tmp_path: Path) -> None:
    assert git_state(tmp_path) == {"commit": "unknown", "dirty": True}


def test_run_folder_contents_and_no_overwrite(tmp_path: Path, monkeypatch) -> None:  # noqa: ANN001
    fixed = datetime(2026, 12, 19, 10, 0, 0).astimezone()

    class FrozenDatetime(datetime):
        @classmethod
        def now(cls, tz=None):  # noqa: ANN001, ANN206
            return fixed

    monkeypatch.setattr(experiment, "datetime", FrozenDatetime)
    source = tmp_path / "input.txt"
    source.write_text("abc", encoding="utf-8")
    config = Small(label="demo", value=2.0)

    run = start_run(tmp_path, "demo_experiment", config, "demo", inputs=[source], seeds={"s": 1})
    run.finish({"answer": np.float64(0.5), "missing": float("nan")})

    assert run.folder == tmp_path / "results" / "demo_experiment" / "20261219-100000-demo"
    assert (run.folder / "figures").is_dir() and (run.folder / "logs" / "run.log").is_file()
    assert yaml.safe_load((run.folder / "config.yaml").read_text()) == {
        "label": "demo",
        "value": 2.0,
    }
    manifest = yaml.safe_load((run.folder / "manifest.yaml").read_text())
    assert manifest["inputs"] == [
        {
            "path": "input.txt",
            "sha256": "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
        }
    ]
    assert manifest["seeds"] == {"s": 1} and manifest["finished"]
    assert {"sepick", "python", "numpy", "obspy"} <= set(manifest["versions"])
    assert json.loads((run.folder / "metrics.json").read_text()) == {"answer": 0.5, "missing": None}

    with pytest.raises(FileExistsError, match="never overwrite"):
        start_run(tmp_path, "demo_experiment", config, "demo")


def test_crossover_repeats_the_geometry_validation_scenarios() -> None:
    m1 = load_config(EXPERIMENTS / "geometry_validation" / "config.yaml", GeometryValidationConfig)
    m3 = load_config(EXPERIMENTS / "crossover" / "config.yaml", CrossoverConfig)
    for name in ("model", "receivers", "source", "surfaces", "variations"):
        assert getattr(m3, name) == getattr(m1, name), name
    assert m3.adequacy_p95_ms == m1.adequacy_p95_ms
    assert m3.provided_gathers[0].segy == m1.provided_gather.segy  # the flat gather stays (R-005)
    assert m3.robustness_regimes == ["direct"]  # amendment 1 (R-004)


def test_crossover_robustness_defaults_to_the_approved_design() -> None:
    raw = yaml.safe_load((EXPERIMENTS / "crossover" / "config.yaml").read_text(encoding="utf-8"))
    del raw["robustness_regimes"]
    assert CrossoverConfig.model_validate(raw).robustness_regimes == ["direct", "refracted"]


def test_single_trace_onset_and_picker_configs_validate() -> None:
    root = EXPERIMENTS.parent
    config = load_config(EXPERIMENTS / "single_trace_onset" / "config.yaml", SingleTraceOnsetConfig)
    picker = load_config(repository_path(root, config.picker), PickerConfig)
    assert picker.preprocessing.bandpass is None  # design choice 2: no filter in the baseline
    assert config.bandpass_variant.low_hz < config.bandpass_variant.high_hz
    # Amendment 1 (R-010): FilterPicker must be able to pick before the earliest arrivals, which
    # come 80 to 100 ms after the record start.
    assert config.filter_picker is not None and config.filter_picker.longterm_window_s < 0.08
    dead = {g.id: g.known_dead_receivers for g in config.gathers if g.known_dead_receivers}
    assert all(name.endswith("_dead") for name in dead)


def test_filter_picker_tuning_grid() -> None:
    config = load_config(
        EXPERIMENTS / "filter_picker_tuning" / "config.yaml", FilterPickerTuningConfig
    )
    settings = config.grid.settings()
    assert len(settings) == 320
    assert all(s.threshold_2 <= s.threshold_1 for s in settings)
    assert max(s.longterm_window_s for s in settings) < 0.08  # picks possible before the arrivals
    with pytest.raises(ValidationError, match="positive"):
        FilterPickerGridConfig(
            filter_window_s=[0.256],
            longterm_window_s=[0.05, 0.05],
            t_up_s=[0.02],
            threshold_1=[10.0],
            threshold_2=[10.0],
        )
