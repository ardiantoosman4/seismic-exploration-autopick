"""Run the dataset check of M4 (docs/experiments/dataset_check/README.md).

    uv run python experiments/dataset_check/run.py [--config PATH]

Writes a run folder under results/dataset_check/. For every gather of the catalogue it compares
the files' hashes with the catalogue, reads the gather, and joins its reference file to the
traces. Exit code 0 when every check passes, 1 otherwise.
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np

from sepick.experiment import (
    Catalog,
    CatalogGather,
    DatasetCheckConfig,
    load_config,
    repository_path,
    sha256,
    start_run,
)
from sepick.io.picks import join_reference, read_reference_times
from sepick.io.segy_reader import read_shot_gather

ROOT = Path(__file__).resolve().parents[2]
EXPERIMENT = "dataset_check"
DEFAULT_CONFIG = Path(__file__).resolve().parent / "config.yaml"


def file_check(relative: str, expected: str) -> dict[str, Any]:
    path = repository_path(ROOT, relative)
    found = sha256(path) if path.is_file() else None
    return {
        "path": relative,
        "exists": found is not None,
        "sha256": found,
        "sha256_matches": found == expected,
    }


def check_gather(entry: CatalogGather) -> dict[str, Any]:
    """Hashes, reading and the reference join of one catalogued gather."""
    result: dict[str, Any] = {
        "labels": {
            "model": entry.model,
            "origin": entry.origin,
            "split": entry.split,
            "scenario": entry.scenario,
            "degradations": entry.degradations,
            "wavelet": entry.wavelet,
            "primary_reference_column": entry.primary_reference_column,
            "provenance": entry.provenance,
        },
        "segy": file_check(entry.segy, entry.segy_sha256),
        "reference": None,
        "gather": None,
        "reference_file": None,
        "join": None,
        "errors": [],
    }
    if entry.reference is not None and entry.reference_sha256 is not None:
        result["reference"] = file_check(entry.reference, entry.reference_sha256)
    if not result["segy"]["exists"]:
        result["errors"].append("SEG-Y file not found")
        return result

    try:
        gather = read_shot_gather(repository_path(ROOT, entry.segy))
    except (OSError, ValueError) as exc:
        result["errors"].append(f"SEG-Y file unreadable: {exc}")
        return result
    result["gather"] = {
        "shot_id": gather.shot_id,
        "n_traces": gather.n_traces,
        "n_live_traces": int(gather.valid.sum()),
        "n_samples": gather.n_samples,
        "dt_ms": gather.dt_s * 1e3,
        "t_first_ms": gather.t_first_s * 1e3,
    }

    if result["reference"] is None:
        return result
    if not result["reference"]["exists"]:
        result["errors"].append("reference file not found")
        return result
    try:
        reference = read_reference_times(repository_path(ROOT, entry.reference or ""))
    except (OSError, ValueError) as exc:
        result["errors"].append(f"reference file unreadable: {exc}")
        return result
    result["reference_file"] = {
        "format_version": reference.format_version,
        "n_rows": int(reference.shot_id.size),
        "has_slowness": reference.has_slowness,
        "has_path": reference.path is not None,
        "comments": list(reference.comments),
    }
    joined = join_reference(gather, reference)
    result["join"] = {
        "follows_the_format": joined.follows_the_format,
        "n_traces_with_time": int(np.isfinite(joined.time_s).sum()),
        "rows_without_trace": [list(row) for row in joined.rows_without_trace],
        "traces_without_row": list(joined.traces_without_row),
        "live_traces_without_time": list(joined.live_traces_without_time),
        "dead_traces_with_time": list(joined.dead_traces_with_time),
    }
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    args = parser.parse_args(argv)
    config = load_config(args.config, DatasetCheckConfig)
    catalog_path = repository_path(ROOT, config.catalog)
    catalog = load_config(catalog_path, Catalog)

    inputs = [catalog_path]
    for entry in catalog.gathers:
        for relative in (entry.segy, entry.reference):
            if relative is not None and repository_path(ROOT, relative).is_file():
                inputs.append(repository_path(ROOT, relative))
    run = start_run(ROOT, EXPERIMENT, config, config.label, inputs=inputs)
    log = run.logger

    gathers = {entry.id: check_gather(entry) for entry in catalog.gathers}
    for name, result in gathers.items():
        log.info("gather %s: %s", name, "; ".join(result["errors"]) or "read and joined")

    def every(test: Callable[[dict[str, Any]], bool]) -> dict[str, Any]:
        failing = [name for name, result in gathers.items() if not test(result)]
        return {"passed": not failing, "failing": failing}

    checks = {
        "hashes_match": every(
            lambda r: (
                r["segy"]["sha256_matches"]
                and (r["reference"] is None or r["reference"]["sha256_matches"])
            )
        ),
        "gathers_read": every(lambda r: r["gather"] is not None),
        "references_follow_the_format": every(
            lambda r: (
                r["reference"] is None
                or (r["join"] is not None and r["join"]["follows_the_format"])
            )
        ),
    }
    passed = all(check["passed"] for check in checks.values())
    for name, check in checks.items():
        log.info("check %s: %s", name, "passed" if check["passed"] else f"FAILED {check}")

    def counts(key: str) -> dict[str, int]:
        return dict(Counter(str(r["labels"][key]) for r in gathers.values()))

    run.finish(
        {
            "experiment": EXPERIMENT,
            "catalog": config.catalog,
            "n_gathers": len(gathers),
            "by_split": counts("split"),
            "by_scenario": counts("scenario"),
            "by_wavelet": counts("wavelet"),
            "all_checks_passed": passed,
            "checks": checks,
            "gathers": gathers,
        }
    )
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
