"""Experiment orchestration: YAML configs, run folders, manifests and metrics.

docs/architecture/conventions.md, *Configuration* and *Run folders*. Each run writes a new folder
``results/<experiment>/<YYYYmmdd-HHMMSS>-<label>/`` holding ``config.yaml`` (the resolved
config), ``manifest.yaml`` (code version, environment, input hashes, times), ``metrics.json``,
``figures/`` and ``logs/``. An existing folder is never overwritten.

This module holds no scientific logic. Scientific functions never receive config objects.
"""

from __future__ import annotations

import hashlib
import json
import logging
import math
import platform
import subprocess
import sys
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime
from importlib import metadata
from pathlib import Path
from typing import Any, Literal, TypeVar

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

import sepick

PACKAGES = ("numpy", "scipy", "obspy", "matplotlib", "pydantic", "pyyaml")
LOGGER_NAME = "sepick.run"

ConfigT = TypeVar("ConfigT", bound=BaseModel)


class ConfigError(ValueError):
    """A config file is missing or does not match its schema."""


class StrictModel(BaseModel):
    """Base for config models: unknown keys are errors, so a typo never passes silently."""

    model_config = ConfigDict(extra="forbid", frozen=True)


# --- analytic scenarios, shared by geometry_validation and crossover ------------------------------


class VelocityModelConfig(StrictModel):
    v1: float = Field(gt=0, description="Top-layer velocity (m/s)")
    v2: float = Field(gt=0, description="Refractor velocity (m/s)")
    refractor_z: float = Field(description="Refractor elevation (m, positive up)")


class ReceiverLineConfig(StrictModel):
    first: float = Field(description="Profile coordinate of the first receiver (m)")
    last: float = Field(description="Profile coordinate of the last receiver (m)")
    spacing: float = Field(gt=0, description="Receiver interval (m)")


class SourceConfig(StrictModel):
    positions: list[float] = Field(min_length=1, description="Profile coordinates (m)")
    depth: float = Field(ge=0, description="Depth below the surface (m)")


class GaussianFeatureConfig(StrictModel):
    centre: float = Field(description="Profile coordinate (m)")
    height: float = Field(description="Height (m); negative for a valley")
    sigma: float = Field(gt=0, description="Standard deviation (m)")


class SurfaceConfig(StrictModel):
    slope: float = 0.0
    slope_origin: float = 0.0
    amplitude: float = 0.0
    wavelength: float | None = Field(default=None, gt=0)
    features: list[GaussianFeatureConfig] = Field(default_factory=list)


class VariationConfig(StrictModel):
    spacing: float | None = Field(default=None, gt=0)
    v2: float | None = Field(default=None, gt=0)
    refractor_z: float | None = None


class AnalyticScenariosConfig(StrictModel):
    """The closed-form scenarios: surfaces × (baseline + variations) × source positions."""

    label: str = Field(pattern=r"^[A-Za-z0-9_-]+$")
    model: VelocityModelConfig
    receivers: ReceiverLineConfig
    source: SourceConfig
    surfaces: dict[str, SurfaceConfig] = Field(min_length=1)
    variations: dict[str, VariationConfig] = Field(default_factory=dict)


# --- geometry_validation (docs/experiments/geometry_validation/README.md) -----------------------


class ProvidedGatherConfig(StrictModel):
    segy: str = Field(description="Path relative to the repository root, with '/'")
    reference: str = Field(description="Reference first-break file, same rule")
    model: VelocityModelConfig
    receivers: int = Field(gt=1)
    first_x: float
    spacing: float = Field(gt=0)
    receiver_z: float
    source_x: float
    source_z: float


class GeometryValidationConfig(AnalyticScenariosConfig):
    adequacy_p95_ms: float = Field(gt=0)
    flat_surface: str = Field(description="Surface whose formulations must agree exactly")
    provided_gather: ProvidedGatherConfig


# --- crossover (docs/experiments/crossover/README.md) -------------------------------------------


class ReferenceGatherConfig(StrictModel):
    segy: str = Field(description="Path relative to the repository root, with '/'")
    reference: str = Field(description="Reference first-break file, same rule")


class CrossoverConfig(AnalyticScenariosConfig):
    adequacy_p95_ms: float = Field(gt=0, description="A model fits when p95 |r| <= this (ms)")
    flat_surface: str = Field(description="Surface on which the models must agree exactly")
    pass_fraction: float = Field(gt=0, le=1, description="Share of branches to pass")
    robust_fraction: float = Field(gt=0, le=1, description="Share under each perturbation")
    velocity_perturbation: float = Field(gt=0, lt=1, description="v1, v2 times (1 ∓ this)")
    crossover_shift_receivers: int = Field(ge=1, description="u_c moved by this many intervals")
    robustness_regimes: list[Literal["direct", "refracted"]] = Field(
        default_factory=lambda: ["direct", "refracted"],
        min_length=1,
        description="Regimes judged for robustness; [direct] from amendment 1 (R-004)",
    )
    provided_gathers: list[ReferenceGatherConfig] = Field(
        min_length=1, description="Provided gathers; a list from amendment 2 (R-005)"
    )


# --- dataset catalogue (M4; docs/experiments/dataset_check/README.md) ---------------------------

SHA256_PATTERN = r"^[0-9a-f]{64}$"
NAME_PATTERN = r"^[A-Za-z0-9_-]+$"
Split = Literal["development", "validation", "test"]


class CatalogGather(StrictModel):
    """One SEG-Y file of ``data/catalog.yaml``, with its reference file and labels."""

    id: str = Field(pattern=NAME_PATTERN, description="The SEG-Y file's stem; unique")
    model: str = Field(pattern=NAME_PATTERN, description="Gathers of one model share a split")
    origin: Literal["synthetic", "real"]
    segy: str = Field(description="Path relative to the repository root, with '/'")
    segy_sha256: str = Field(pattern=SHA256_PATTERN)
    reference: str | None = Field(default=None, description="Reference file, same rule; or null")
    reference_sha256: str | None = Field(default=None, pattern=SHA256_PATTERN)
    split: Split = Field(description="V5 §11.4; R-008")
    scenario: Literal["flat", "slope", "undulating", "ridge_valley"] = Field(
        description="V5 §13.2 surface scenario"
    )
    degradations: list[Literal["noise", "dead_receivers", "muted_traces"]] = Field(
        default_factory=list
    )
    wavelet: Literal["minimum_phase", "zero_phase", "unknown"] = Field(
        description="Source wavelet; it decides the primary reference column (R-007)"
    )
    snr_db: float | None = Field(
        default=None, description="Nominal SNR of added noise (dB); only with 'noise' (M5)"
    )
    provenance: str = Field(min_length=1)

    @model_validator(mode="after")
    def _consistent(self) -> CatalogGather:
        stem = self.segy.rsplit("/", 1)[-1].rsplit(".", 1)[0]
        if self.id != stem:
            raise ValueError(f"id {self.id!r} must be the SEG-Y file's stem, {stem!r}.")
        if (self.reference is None) != (self.reference_sha256 is None):
            raise ValueError(
                f"{self.id}: give reference and reference_sha256 together, or neither."
            )
        if len(set(self.degradations)) != len(self.degradations):
            raise ValueError(f"{self.id}: a degradation is listed twice.")
        if ("noise" in self.degradations) != (self.snr_db is not None):
            raise ValueError(
                f"{self.id}: give snr_db exactly when degradations lists noise "
                "(single_trace_onset design, choice 5)."
            )
        return self

    @property
    def primary_reference_column(self) -> str | None:
        """``first_break_ms`` on minimum-phase gathers; None (both columns, neither primary)
        otherwise (R-007)."""
        return "first_break_ms" if self.wavelet == "minimum_phase" else None


class Catalog(StrictModel):
    """``data/catalog.yaml``: every provided gather (STATUS.md, M4)."""

    version: Literal[1]
    gathers: list[CatalogGather] = Field(min_length=1)

    @model_validator(mode="after")
    def _consistent(self) -> Catalog:
        ids = [g.id for g in self.gathers]
        repeated = sorted({i for i in ids if ids.count(i) > 1})
        if repeated:
            raise ValueError(f"Gather id(s) {repeated} appear more than once.")
        splits: dict[str, set[str]] = {}
        for g in self.gathers:
            splits.setdefault(g.model, set()).add(g.split)
        mixed = {m: sorted(s) for m, s in splits.items() if len(s) > 1}
        if mixed:
            raise ValueError(
                f"The gathers of one model must share a split (R-008); these do not: {mixed}."
            )
        return self


class DatasetCheckConfig(StrictModel):
    label: str = Field(pattern=NAME_PATTERN)
    catalog: str = Field(description="Catalogue file, relative to the repository root")


# --- picker parameters, configs/baseline.yaml (conventions.md, Configuration) -------------------


class TraceQCConfig(StrictModel):
    flat_relative_std: float = Field(ge=0, description="Flat: std <= this x the gather's median")


class BandpassConfig(StrictModel):
    low_hz: float = Field(gt=0)
    high_hz: float = Field(gt=0)
    order: int = Field(ge=1, description="SciPy butter order N; the band-pass has 2N poles")


class PreprocessingConfig(StrictModel):
    bandpass: BandpassConfig | None = Field(default=None, description="Causal; null = no filter")


class LikelihoodConfig(StrictModel):
    min_segment_ms: float = Field(gt=0, description="Shortest noise or signal segment (ms)")
    variance_floor_relative: float = Field(gt=0, description="Floor, as a share of sigma0^2")


class PickerConfig(StrictModel):
    """The picker's parameters (M5 onwards); frozen at M9."""

    trace_qc: TraceQCConfig
    preprocessing: PreprocessingConfig
    likelihood: LikelihoodConfig


# --- single_trace_onset (docs/experiments/single_trace_onset/README.md) -------------------------


class FilterPickerConfig(StrictModel):
    """FilterPicker's parameters (Lomax et al. 2012), the comparison picker of R-010."""

    filter_window_s: float = Field(gt=0, description="Longest filter period, rounded up (s)")
    longterm_window_s: float = Field(
        gt=0, description="Running mean and deviation; no pick in it (s)"
    )
    t_up_s: float = Field(gt=0, description="Window of the mean tested against threshold_2 (s)")
    threshold_1: float = Field(gt=0, description="S1, on the characteristic function")
    threshold_2: float = Field(gt=0, description="S2, on its mean over t_up_s")


class OnsetGatherConfig(StrictModel):
    id: str = Field(pattern=NAME_PATTERN, description="Catalogue ID")
    known_dead_receivers: list[int] = Field(
        default_factory=list,
        description="Receiver IDs known to be dead; QC must flag exactly these",
    )


class SingleTraceOnsetConfig(StrictModel):
    label: str = Field(pattern=NAME_PATTERN)
    catalog: str = Field(description="Catalogue file, relative to the repository root")
    picker: str = Field(description="Picker config, relative to the repository root")
    tolerance_ms: float = Field(gt=0, description="V5 §14.1 'predefined time tolerance' (ms)")
    offset_band_m: float = Field(gt=0, description="Width of the offset bands (m)")
    bandpass_variant: BandpassConfig = Field(description="The variant computed beside the picker")
    group_delay_frequency_hz: float = Field(gt=0, description="Where the delay is reported (Hz)")
    filter_picker: FilterPickerConfig | None = Field(
        default=None, description="Amendment 1 (R-010): FilterPicker, scored beside Lambda"
    )
    gathers: list[OnsetGatherConfig] = Field(min_length=1)

    @model_validator(mode="after")
    def _unique(self) -> SingleTraceOnsetConfig:
        ids = [g.id for g in self.gathers]
        if len(set(ids)) != len(ids):
            raise ValueError("A gather is listed twice.")
        return self


# --- filter_picker_tuning (docs/experiments/filter_picker_tuning/README.md) ---------------------


class FilterPickerGridConfig(StrictModel):
    """The values tried for each FilterPicker setting; S2 > S1 is skipped."""

    filter_window_s: list[float] = Field(min_length=1)
    longterm_window_s: list[float] = Field(min_length=1)
    t_up_s: list[float] = Field(min_length=1)
    threshold_1: list[float] = Field(min_length=1)
    threshold_2: list[float] = Field(min_length=1)

    @model_validator(mode="after")
    def _positive_and_unique(self) -> FilterPickerGridConfig:
        for name in type(self).model_fields:
            values = getattr(self, name)
            if any(not v > 0 for v in values) or len(set(values)) != len(values):
                raise ValueError(f"{name}: every value must be positive and listed once.")
        return self

    def settings(self) -> list[FilterPickerConfig]:
        """Every combination with threshold_2 <= threshold_1, in a fixed order."""
        return [
            FilterPickerConfig(
                filter_window_s=fw,
                longterm_window_s=lt,
                t_up_s=tu,
                threshold_1=s1,
                threshold_2=s2,
            )
            for fw in self.filter_window_s
            for lt in self.longterm_window_s
            for tu in self.t_up_s
            for s1 in self.threshold_1
            for s2 in self.threshold_2
            if s2 <= s1
        ]


class FilterPickerTuningConfig(StrictModel):
    label: str = Field(pattern=NAME_PATTERN)
    catalog: str = Field(description="Catalogue file, relative to the repository root")
    picker: str = Field(description="Picker config whose trace QC defines the usable traces")
    tolerance_ms: float = Field(gt=0, description="A pick within this of first_break_ms is a hit")
    grid: FilterPickerGridConfig
    gathers: list[str] = Field(min_length=1, description="Catalogue IDs of the tuning gathers")

    @model_validator(mode="after")
    def _unique(self) -> FilterPickerTuningConfig:
        if len(set(self.gathers)) != len(self.gathers):
            raise ValueError("A gather is listed twice.")
        return self


# --- config files -------------------------------------------------------------------------------


def load_config(path: Path, model: type[ConfigT]) -> ConfigT:
    """Read a YAML config and validate it against ``model``."""
    path = Path(path)
    if not path.is_file():
        raise ConfigError(f"Config file not found: {path}.")
    with path.open(encoding="utf-8") as f:
        raw = yaml.safe_load(f)
    try:
        return model.model_validate(raw)
    except ValidationError as exc:
        raise ConfigError(f"{path} does not match {model.__name__}:\n{exc}") from exc


def repository_path(root: Path, relative: str) -> Path:
    """A config path: relative to the repository root, written with '/' on every platform."""
    if "\\" in relative or Path(relative).is_absolute():
        raise ConfigError(
            f"Config path {relative!r} must be relative to the repository root and use '/'."
        )
    return root.joinpath(*relative.split("/"))


# --- run folders --------------------------------------------------------------------------------


@dataclass
class Run:
    """An open run folder. ``finish`` writes the metrics and completes the manifest."""

    root: Path
    experiment: str
    folder: Path
    started: datetime
    manifest: dict[str, Any] = field(default_factory=dict)

    @property
    def figures(self) -> Path:
        return self.folder / "figures"

    @property
    def logger(self) -> logging.Logger:
        return logging.getLogger(LOGGER_NAME)

    def finish(self, metrics: dict[str, Any]) -> None:
        write_json(self.folder / "metrics.json", metrics)
        self.manifest["finished"] = datetime.now().astimezone().isoformat(timespec="seconds")
        write_yaml(self.folder / "manifest.yaml", self.manifest)
        self.logger.info("Run finished: %s", self.folder)
        for handler in list(self.logger.handlers):
            handler.close()
            self.logger.removeHandler(handler)


def start_run(
    root: Path,
    experiment: str,
    config: BaseModel,
    label: str,
    inputs: Sequence[Path] = (),
    seeds: dict[str, int] | None = None,
) -> Run:
    """Create ``results/<experiment>/<YYYYmmdd-HHMMSS>-<label>/`` and write the resolved config
    and a first manifest. Fails rather than overwrite an existing folder."""
    started = datetime.now().astimezone()
    folder = root / "results" / experiment / f"{started:%Y%m%d-%H%M%S}-{label}"
    try:
        folder.mkdir(parents=True, exist_ok=False)
    except FileExistsError as exc:
        raise FileExistsError(
            f"Run folder {folder} already exists; runs never overwrite. Start the run again."
        ) from exc
    (folder / "figures").mkdir()
    (folder / "logs").mkdir()

    logger = logging.getLogger(LOGGER_NAME)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    for handler in (
        logging.FileHandler(folder / "logs" / "run.log", encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ):
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        logger.addHandler(handler)

    write_yaml(folder / "config.yaml", config.model_dump(mode="json"))
    manifest = build_manifest(root, experiment, folder, started, inputs, seeds or {})
    write_yaml(folder / "manifest.yaml", manifest)
    logger.info(
        "Run started: %s (git %s, dirty %s)",
        folder,
        manifest["git"]["commit"],
        manifest["git"]["dirty"],
    )
    return Run(root=root, experiment=experiment, folder=folder, started=started, manifest=manifest)


def build_manifest(
    root: Path,
    experiment: str,
    folder: Path,
    started: datetime,
    inputs: Sequence[Path],
    seeds: dict[str, int],
) -> dict[str, Any]:
    """Code version, environment, input hashes and times of a run (conventions.md)."""
    versions = {"sepick": sepick.__version__, "python": platform.python_version()}
    for name in PACKAGES:
        try:
            versions[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            versions[name] = "not installed"
    return {
        "experiment": experiment,
        "run": folder.name,
        "command": [Path(sys.argv[0]).name, *sys.argv[1:]],
        "git": git_state(root),
        "versions": versions,
        "platform": platform.platform(),
        "inputs": [{"path": _relative(path, root), "sha256": sha256(path)} for path in inputs],
        "seeds": dict(seeds),
        "started": started.isoformat(timespec="seconds"),
        "finished": None,
    }


def git_state(root: Path) -> dict[str, Any]:
    """Commit hash and dirty flag of the repository at ``root`` (untracked files count)."""

    def git(*args: str) -> str | None:
        try:
            done = subprocess.run(
                ["git", "-C", str(root), *args], capture_output=True, text=True, check=True
            )
        except (OSError, subprocess.CalledProcessError):
            return None
        return done.stdout.strip()

    commit = git("rev-parse", "HEAD")
    status = git("status", "--porcelain")
    return {
        "commit": commit or "unknown",
        "dirty": True if status is None else bool(status),
    }


def file_hash_check(root: Path, relative: str, expected: str) -> dict[str, Any]:
    """Whether the file at a config path exists and has the catalogued SHA-256 hash."""
    path = repository_path(root, relative)
    found = sha256(path) if path.is_file() else None
    return {
        "path": relative,
        "exists": found is not None,
        "sha256": found,
        "sha256_matches": found == expected,
    }


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _relative(path: Path, root: Path) -> str:
    try:
        return Path(path).resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return Path(path).as_posix()


# --- writers ------------------------------------------------------------------------------------


def to_plain(value: Any) -> Any:
    """Plain JSON values: NumPy scalars to Python numbers, NaN and infinity to None."""
    if isinstance(value, dict):
        return {str(k): to_plain(v) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [to_plain(v) for v in value]
    if hasattr(value, "item") and not isinstance(value, str | bytes):
        value = value.item()
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def write_json(path: Path, data: dict[str, Any]) -> None:
    with Path(path).open("w", encoding="utf-8", newline="\n") as f:
        json.dump(to_plain(data), f, indent=2, allow_nan=False)
        f.write("\n")


def write_yaml(path: Path, data: dict[str, Any]) -> None:
    with Path(path).open("w", encoding="utf-8", newline="\n") as f:
        yaml.safe_dump(to_plain(data), f, sort_keys=False, allow_unicode=True)
