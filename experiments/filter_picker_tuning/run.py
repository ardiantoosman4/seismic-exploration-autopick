"""Tune FilterPicker on development gathers (docs/experiments/filter_picker_tuning/README.md).

    uv run python experiments/filter_picker_tuning/run.py [--config PATH]

Writes a run folder under results/filter_picker_tuning/. Runs FilterPicker (R-010) with every
setting of the grid on every tuning gather, without a filter, and scores each setting by its
hits: the share of all traces picked within the tolerance of first_break_ms, averaged over the
gathers. The best setting has the most hits; ties go to the lower mean MAE. Gathers are processed
in parallel, one process per gather. Exit code 0 when every hash matches, 1 otherwise.
"""

from __future__ import annotations

import argparse
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np

from sepick.benchmarks.filter_picker import first_picks
from sepick.evaluation.accuracy import accuracy, hit_share
from sepick.experiment import (
    Catalog,
    FilterPickerTuningConfig,
    PickerConfig,
    file_hash_check,
    load_config,
    repository_path,
    start_run,
)
from sepick.io.picks import join_reference, read_reference_times
from sepick.io.segy_reader import read_shot_gather
from sepick.preprocessing.trace_qc import trace_qc

ROOT = Path(__file__).resolve().parents[2]
EXPERIMENT = "filter_picker_tuning"
DEFAULT_CONFIG = Path(__file__).resolve().parent / "config.yaml"


def hits(pick_s: np.ndarray, reference_s: np.ndarray, dt_s: float, tolerance_s: float) -> dict:
    """Hits (picks within the tolerance, over all traces), coverage, MAE, median signed error."""
    scored = accuracy(pick_s, reference_s, dt_s, tolerance_s)
    return {
        "hits": hit_share(pick_s, reference_s, dt_s, tolerance_s),
        "coverage": float(np.isfinite(pick_s).sum() / pick_s.size),
        "mae_ms": scored.mae_s * 1e3,
        "median_signed_ms": scored.median_signed_s * 1e3,
    }


def score_gather(
    segy: Path,
    reference: Path,
    flat_relative_std: float,
    settings: list[dict[str, float]],
    tolerance_s: float,
) -> list[dict[str, Any]]:
    """Every setting on one gather (run in a worker process)."""
    gather = read_shot_gather(segy)
    joined = join_reference(gather, read_reference_times(reference))
    valid = trace_qc(gather.data, gather.valid, flat_relative_std).valid
    out = []
    for setting in settings:
        index = first_picks(gather.data, gather.dt_s, **setting)
        pick_s = np.where(valid & (index >= 0), gather.t_first_s + index * gather.dt_s, np.nan)
        out.append(hits(pick_s, joined.time_s, gather.dt_s, tolerance_s))
    return out


def rank(per_gather: dict[str, list[dict[str, Any]]], n_settings: int) -> list[dict[str, Any]]:
    """Mean hits, coverage and MAE per setting, best first (most hits, then lowest MAE)."""
    rows = []
    for i in range(n_settings):
        scores = [results[i] for results in per_gather.values()]
        maes = [s["mae_ms"] for s in scores if np.isfinite(s["mae_ms"])]
        rows.append(
            {
                "setting": i,
                "mean_hits": float(np.mean([s["hits"] for s in scores])),
                "mean_coverage": float(np.mean([s["coverage"] for s in scores])),
                "mean_mae_ms": float(np.mean(maes)) if len(maes) == len(scores) else None,
            }
        )
    return sorted(
        rows,
        key=lambda r: (
            -r["mean_hits"],
            np.inf if r["mean_mae_ms"] is None else r["mean_mae_ms"],
            r["setting"],
        ),
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    args = parser.parse_args(argv)
    config = load_config(args.config, FilterPickerTuningConfig)
    picker_path = repository_path(ROOT, config.picker)
    picker = load_config(picker_path, PickerConfig)
    catalog_path = repository_path(ROOT, config.catalog)
    catalog = {g.id: g for g in load_config(catalog_path, Catalog).gathers}
    missing = [name for name in config.gathers if name not in catalog]
    if missing:
        raise SystemExit(f"Gather(s) {missing} are not in {config.catalog}. Catalogue them first.")
    entries = [catalog[name] for name in config.gathers]
    if any(entry.split == "test" for entry in entries):
        raise SystemExit("A test gather is named; test gathers are not used before M9 (R-008).")
    if any(entry.reference is None or entry.reference_sha256 is None for entry in entries):
        raise SystemExit("Every tuning gather needs a reference file. Catalogue it first.")

    inputs = [picker_path, catalog_path]
    for entry in entries:
        inputs += [repository_path(ROOT, entry.segy), repository_path(ROOT, entry.reference)]
    run = start_run(ROOT, EXPERIMENT, config, config.label, inputs=inputs)
    log = run.logger

    hashes = {
        entry.id: {
            "segy": file_hash_check(ROOT, entry.segy, entry.segy_sha256),
            "reference": file_hash_check(ROOT, entry.reference, entry.reference_sha256),
        }
        for entry in entries
    }
    settings = config.grid.settings()
    plain = [s.model_dump() for s in settings]
    log.info("%d settings x %d gathers", len(settings), len(entries))
    with ProcessPoolExecutor(max_workers=len(entries)) as pool:
        futures = {
            entry.id: pool.submit(
                score_gather,
                repository_path(ROOT, entry.segy),
                repository_path(ROOT, entry.reference),
                picker.trace_qc.flat_relative_std,
                plain,
                config.tolerance_ms * 1e-3,
            )
            for entry in entries
        }
        per_gather = {name: future.result() for name, future in futures.items()}
    ranked = rank(per_gather, len(settings))
    best = ranked[0]
    log.info("best setting %s: %s", best, settings[best["setting"]].model_dump())

    hashes_match = all(h["sha256_matches"] for pair in hashes.values() for h in pair.values())
    log.info("check hashes_match: %s", "passed" if hashes_match else "FAILED")
    run.finish(
        {
            "experiment": EXPERIMENT,
            "all_checks_passed": hashes_match,
            "checks": {"hashes_match": {"passed": hashes_match}},
            "hashes": hashes,
            "settings": plain,
            "best": {**best, "values": plain[best["setting"]]},
            "best_per_gather": {
                name: results[best["setting"]] for name, results in per_gather.items()
            },
            "ranking": ranked,
            "per_gather": per_gather,
        }
    )
    return 0 if hashes_match else 1


if __name__ == "__main__":
    sys.exit(main())
