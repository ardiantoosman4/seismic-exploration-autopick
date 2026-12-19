"""Run the single-trace onset picker and score it (docs/experiments/single_trace_onset/README.md).

    uv run python experiments/single_trace_onset/run.py [--config PATH]

Writes a run folder under results/single_trace_onset/. For each gather named in the config: trace
QC, each preprocessing variant (none, and the causal band-pass), the onset log-likelihood ratio
of V5 §5 and its maximum as the pick, and, if configured, FilterPicker's first pick (amendment 1,
R-010); then accuracy and coverage against the reference file.
Exit code 0 when every validity check of the design passes, 1 otherwise. The scientific logic is
in sepick.preprocessing, sepick.likelihood.single_trace and sepick.evaluation.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray

from sepick.benchmarks.filter_picker import first_picks
from sepick.evaluation.accuracy import accuracy
from sepick.evaluation.coverage import coverage, qc_agreement
from sepick.evaluation.vertical_slowness_comparison import path_kind
from sepick.experiment import (
    BandpassConfig,
    Catalog,
    CatalogGather,
    FilterPickerConfig,
    OnsetGatherConfig,
    PickerConfig,
    SingleTraceOnsetConfig,
    file_hash_check,
    load_config,
    repository_path,
    start_run,
)
from sepick.io.picks import join_reference, read_reference_times
from sepick.io.segy_reader import ShotGather, read_shot_gather
from sepick.likelihood.single_trace import best_onset, onset_llr
from sepick.plotting import onset_picks_figure
from sepick.preprocessing.filtering import bandpass_causal, group_delay_s
from sepick.preprocessing.trace_qc import trace_qc

ROOT = Path(__file__).resolve().parents[2]
EXPERIMENT = "single_trace_onset"
DEFAULT_CONFIG = Path(__file__).resolve().parent / "config.yaml"


def ms(values: NDArray[np.floating]) -> list[float | None]:
    """Times in ms, rounded to the microsecond, with None for NaN."""
    return [None if not np.isfinite(v) else round(float(v) * 1e3, 3) for v in values]


def pick_times(
    gather: ShotGather,
    data: NDArray[np.floating],
    valid: NDArray[np.bool_],
    picker: PickerConfig,
) -> NDArray[np.float64]:
    """Single-trace picks (s after the shot); NaN on unusable traces and where none is defined."""
    min_segment = max(1, round(picker.likelihood.min_segment_ms * 1e-3 / gather.dt_s))
    index = best_onset(onset_llr(data, min_segment, picker.likelihood.variance_floor_relative))
    picks = gather.t_first_s + index * gather.dt_s
    return np.where(valid & (index >= 0), picks, np.nan)


def filter_picker_times(
    gather: ShotGather,
    data: NDArray[np.floating],
    valid: NDArray[np.bool_],
    settings: FilterPickerConfig,
) -> NDArray[np.float64]:
    """FilterPicker's first pick per trace (s after the shot, R-010); NaN where there is none."""
    index = first_picks(
        data,
        gather.dt_s,
        settings.filter_window_s,
        settings.longterm_window_s,
        settings.t_up_s,
        settings.threshold_1,
        settings.threshold_2,
    )
    picks = gather.t_first_s + index * gather.dt_s
    return np.where(valid & (index >= 0), picks, np.nan)


def preprocess(gather: ShotGather, bandpass: BandpassConfig | None) -> NDArray[np.float64]:
    if bandpass is None:
        return gather.data
    return bandpass_causal(
        gather.data, gather.dt_s, bandpass.low_hz, bandpass.high_hz, bandpass.order
    )


def scores(
    picks: NDArray[np.float64],
    references: dict[str, NDArray[np.float64]],
    groups: dict[str, NDArray[np.str_]],
    accepted: NDArray[np.bool_],
    dt_s: float,
    tolerance_s: float,
) -> dict[str, Any]:
    """Coverage, accuracy per reference column, and accuracy per group (path kind, offset band)."""
    out: dict[str, Any] = {"coverage": coverage(accepted), "accuracy": {}, "by": {}}
    for column, reference in references.items():
        out["accuracy"][column] = accuracy(picks, reference, dt_s, tolerance_s).as_ms()
        for grouping, labels in groups.items():
            out["by"].setdefault(grouping, {})[column] = {
                str(label): accuracy(
                    np.where(labels == label, picks, np.nan), reference, dt_s, tolerance_s
                ).as_ms()
                for label in sorted(set(labels.tolist()))
            }
    return out


def run_gather(
    entry: CatalogGather,
    item: OnsetGatherConfig,
    config: SingleTraceOnsetConfig,
    picker: PickerConfig,
    figures: Path,
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "labels": {
            "model": entry.model,
            "split": entry.split,
            "scenario": entry.scenario,
            "degradations": entry.degradations,
            "snr_db": entry.snr_db,
            "wavelet": entry.wavelet,
            "primary_reference_column": entry.primary_reference_column,
        },
        "segy": file_hash_check(ROOT, entry.segy, entry.segy_sha256),
        "reference": None,
    }
    if entry.reference is None or entry.reference_sha256 is None:
        raise ValueError(f"{entry.id} has no reference file; the design scores every gather.")
    result["reference"] = file_hash_check(ROOT, entry.reference, entry.reference_sha256)

    gather = read_shot_gather(repository_path(ROOT, entry.segy))
    joined = join_reference(gather, read_reference_times(repository_path(ROOT, entry.reference)))
    qc = trace_qc(gather.data, gather.valid, picker.trace_qc.flat_relative_std)
    agreement = qc_agreement(~qc.valid, gather.receiver_id, set(item.known_dead_receivers))

    references = {"first_break_ms": joined.time_s}
    if entry.primary_reference_column is None and joined.onset_s is not None:
        references["waveform_onset_ms"] = joined.onset_s
    offset = gather.receiver_x - gather.source_x
    distance = np.hypot(offset, gather.receiver_y - gather.source_y)
    band = np.floor(distance / config.offset_band_m).astype(int)
    groups = {
        "offset_band_m": np.array(
            [f"{b * config.offset_band_m:g}-{(b + 1) * config.offset_band_m:g}" for b in band]
        )
    }
    if joined.path is not None:
        groups["path_kind"] = np.array([path_kind(label) for label in joined.path])

    variants = {"none": picker.preprocessing.bandpass, "bandpass": config.bandpass_variant}
    inputs = {name: preprocess(gather, bandpass) for name, bandpass in variants.items()}
    picks: dict[str, dict[str, NDArray[np.float64]]] = {
        "onset_llr": {name: pick_times(gather, x, qc.valid, picker) for name, x in inputs.items()}
    }
    if config.filter_picker is not None:
        picks["filter_picker"] = {
            name: filter_picker_times(gather, x, qc.valid, config.filter_picker)
            for name, x in inputs.items()
        }
    tolerance_s = config.tolerance_ms * 1e-3
    result.update(
        {
            "n_traces": gather.n_traces,
            "dt_ms": gather.dt_s * 1e3,
            "qc": {
                "n_flagged": int((~qc.valid).sum()),
                "agreement": {
                    "exact": agreement.exact,
                    "flagged_and_known": list(agreement.flagged_and_known),
                    "missed": list(agreement.missed),
                    "extra": list(agreement.extra),
                },
            },
            "join": {
                "rows_without_trace": [list(r) for r in joined.rows_without_trace],
                "traces_without_row": list(joined.traces_without_row),
                "dead_traces_with_time": list(joined.dead_traces_with_time),
            },
            "pickers": {
                method: {
                    name: scores(
                        values,
                        references,
                        groups,
                        np.isfinite(values),
                        gather.dt_s,
                        tolerance_s,
                    )
                    for name, values in by_variant.items()
                }
                for method, by_variant in picks.items()
            },
            "traces": {
                "receiver_id": gather.receiver_id.tolist(),
                "offset_m": np.round(offset, 3).tolist(),
                "qc_reasons": [list(qc.reasons(i)) for i in range(gather.n_traces)],
                "path": list(joined.path) if joined.path is not None else None,
                **{column: ms(values) for column, values in references.items()},
                "pick_ms": {
                    method: {name: ms(values) for name, values in by_variant.items()}
                    for method, by_variant in picks.items()
                },
            },
        }
    )
    onset_picks_figure(
        figures / f"{entry.id}.png",
        offset,
        gather.times(),
        np.where(qc.valid[:, None], gather.data, 0.0),
        picks,
        references,
        f"{entry.id}: single-trace picks",
    )
    return result


def summary_rows(gathers: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    rows = []
    for name, result in gathers.items():
        labels = result["labels"]
        for picker, by_variant in result["pickers"].items():
            for variant, scored in by_variant.items():
                for column, values in scored["accuracy"].items():
                    rows.append(
                        {
                            "gather": name,
                            "scenario": labels["scenario"],
                            "wavelet": labels["wavelet"],
                            "snr_db": labels["snr_db"],
                            "degradations": labels["degradations"],
                            "picker": picker,
                            "variant": variant,
                            "reference_column": column,
                            "primary": column == labels["primary_reference_column"],
                            "coverage": scored["coverage"],
                            **values,
                        }
                    )
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    args = parser.parse_args(argv)
    config = load_config(args.config, SingleTraceOnsetConfig)
    picker_path = repository_path(ROOT, config.picker)
    picker = load_config(picker_path, PickerConfig)
    catalog_path = repository_path(ROOT, config.catalog)
    catalog = {g.id: g for g in load_config(catalog_path, Catalog).gathers}
    missing = [item.id for item in config.gathers if item.id not in catalog]
    if missing:
        raise SystemExit(f"Gather(s) {missing} are not in {config.catalog}. Catalogue them first.")
    entries = [catalog[item.id] for item in config.gathers]
    if any(entry.split == "test" for entry in entries):
        raise SystemExit("A test gather is named; test gathers are not used before M9 (R-008).")

    inputs = [picker_path, catalog_path]
    for entry in entries:
        for relative in (entry.segy, entry.reference):
            if relative is not None and repository_path(ROOT, relative).is_file():
                inputs.append(repository_path(ROOT, relative))
    run = start_run(ROOT, EXPERIMENT, config, config.label, inputs=inputs)
    log = run.logger

    gathers = {}
    for item, entry in zip(config.gathers, entries, strict=True):
        gathers[entry.id] = run_gather(entry, item, config, picker, run.figures)
        log.info("gather %s: picked and scored", entry.id)

    def every(test: Any) -> dict[str, Any]:
        failing = [name for name, result in gathers.items() if not test(result)]
        return {"passed": not failing, "failing": failing}

    checks = {
        "hashes_match": every(
            lambda r: r["segy"]["sha256_matches"] and r["reference"]["sha256_matches"]
        ),
        "qc_matches_known_dead": every(lambda r: r["qc"]["agreement"]["exact"]),
    }
    passed = all(check["passed"] for check in checks.values())
    for name, check in checks.items():
        log.info("check %s: %s", name, "passed" if check["passed"] else f"FAILED {check}")

    band = config.bandpass_variant
    delay = group_delay_s(
        1e-3, band.low_hz, band.high_hz, band.order, config.group_delay_frequency_hz
    )
    run.finish(
        {
            "experiment": EXPERIMENT,
            "picker": picker.model_dump(mode="json"),
            "bandpass_variant": {
                **band.model_dump(mode="json"),
                "group_delay_ms": delay * 1e3,
                "group_delay_at_hz": config.group_delay_frequency_hz,
                "group_delay_sample_interval_ms": 1.0,
            },
            "all_checks_passed": passed,
            "checks": checks,
            "summary": summary_rows(gathers),
            "gathers": gathers,
        }
    )
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
