"""Run the crossover experiment, kinematic part (docs/experiments/crossover/README.md).

    uv run python experiments/crossover/run.py [--config PATH]

Writes a run folder under results/crossover/. Exit code 0 when every validity check of the design
passes, 1 otherwise. The scientific logic is in sepick.kinematics.vertical_slowness and
sepick.evaluation.vertical_slowness_comparison. The decision rule's outcome is reported in
metrics.json; the model is chosen by the owner (Q-001).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

from sepick.evaluation.moveout_comparison import GaussianFeature, Surface
from sepick.evaluation.vertical_slowness_comparison import (
    SlownessRequiredError,
    c2b_exact_deviation,
    c3b_exact_deviation,
    compare_models,
    decide,
    model_spread,
    model_statistics,
    reference_branch_statistics,
    summarise_model_fits,
)
from sepick.experiment import (
    CrossoverConfig,
    SurfaceConfig,
    load_config,
    repository_path,
    start_run,
)
from sepick.io.geometry import split_branches, spread_geometry
from sepick.io.picks import read_reference_times
from sepick.io.segy_reader import read_shot_gather
from sepick.kinematics.analytic import TwoLayerModel
from sepick.plotting import vertical_slowness_figure

ROOT = Path(__file__).resolve().parents[2]
EXPERIMENT = "crossover"
DEFAULT_CONFIG = Path(__file__).resolve().parent / "config.yaml"

# Validity limits of the design (success criteria).
EXACT_PZ_LIMIT_S_PER_M = 1e-12
FLAT_LIMIT_MS = 1e-9
ESTIMATE_LIMIT_RELATIVE = 1e-3
CROSSOVER_LIMIT_INTERVALS = 1.0


def surface_from(config: SurfaceConfig) -> Surface:
    return Surface(
        slope=config.slope,
        slope_origin_m=config.slope_origin,
        amplitude_m=config.amplitude,
        wavelength_m=config.wavelength,
        features=tuple(
            GaussianFeature(centre_m=f.centre, height_m=f.height, sigma_m=f.sigma)
            for f in config.features
        ),
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    args = parser.parse_args(argv)
    config = load_config(args.config, CrossoverConfig)
    gather_paths = [
        (repository_path(ROOT, g.segy), repository_path(ROOT, g.reference))
        for g in config.provided_gathers
    ]

    run = start_run(
        ROOT,
        EXPERIMENT,
        config,
        config.label,
        inputs=[args.config, *(path for pair in gather_paths for path in pair)],
    )
    log = run.logger

    variations = {"baseline": None, **config.variations}
    scenarios: dict[str, dict] = {}
    all_stats: list[dict] = []
    by_surface: dict[str, list[dict]] = {name: [] for name in config.surfaces}
    c2b_deviation = 0.0
    c3b_deviation = 0.0
    flat_spread_ms = 0.0
    flat_v1, flat_v2, flat_crossover = 0.0, 0.0, 0.0
    for variation_name, variation in variations.items():
        spacing = variation.spacing if variation and variation.spacing else config.receivers.spacing
        model = TwoLayerModel(
            v1=config.model.v1,
            v2=variation.v2 if variation and variation.v2 else config.model.v2,
            refractor_z=(
                variation.refractor_z
                if variation and variation.refractor_z is not None
                else config.model.refractor_z
            ),
        )
        position = np.arange(config.receivers.first, config.receivers.last + spacing / 2, spacing)
        for surface_name, surface_config in config.surfaces.items():
            surface = surface_from(surface_config)
            z = surface.elevation(position)
            for source_position in config.source.positions:
                source_z = float(surface.elevation(source_position)) - config.source.depth
                left, right, at_source = split_branches(
                    position, z, np.ones(position.size, dtype=bool), source_position
                )
                comparisons = [
                    compare_models(
                        b,
                        source_z,
                        model,
                        config.velocity_perturbation,
                        config.crossover_shift_receivers,
                    )
                    for b in (left, right)
                    if len(b) >= 2
                ]
                key = f"{surface_name}/{variation_name}/source_{source_position:g}m"
                branches = {}
                for comparison in comparisons:
                    stats = model_statistics(comparison, config.adequacy_p95_ms)
                    branches[comparison.branch.side] = stats
                    all_stats.append(stats)
                    by_surface[surface_name].append(stats)
                    c2b_deviation = max(c2b_deviation, c2b_exact_deviation(comparison))
                    c3b_deviation = max(c3b_deviation, c3b_exact_deviation(comparison))
                    if surface_name == config.flat_surface:
                        errors = stats["estimate_errors"]
                        flat_spread_ms = max(flat_spread_ms, model_spread(comparison) * 1e3)
                        flat_v1 = max(flat_v1, abs(errors["v1_relative"]))
                        flat_v2 = max(flat_v2, abs(errors["v2_relative"]))
                        flat_crossover = max(flat_crossover, abs(errors["u_crossover_m"]) / spacing)
                scenarios[key] = {
                    "surface": surface_name,
                    "variation": variation_name,
                    "source_position_m": source_position,
                    "source_z_m": source_z,
                    "model": {"v1": model.v1, "v2": model.v2, "refractor_z": model.refractor_z},
                    "receiver_spacing_m": spacing,
                    "n_receivers_at_source": int(at_source.size),
                    "branches": branches,
                }
                if variation_name == "baseline":
                    figure = run.figures / (key.replace("/", "__") + ".png")
                    vertical_slowness_figure(
                        figure, key, comparisons, threshold_ms=config.adequacy_p95_ms
                    )
                log.info("%s: %d branch(es)", key, len(comparisons))

    provided: dict[str, dict] = {}
    reference_slowness_checks: dict[str, dict] = {}
    for gather_config, (segy_path, reference_path) in zip(
        config.provided_gathers, gather_paths, strict=True
    ):
        name = segy_path.stem
        gather = read_shot_gather(segy_path)
        geometry = spread_geometry(gather)
        reference = read_reference_times(reference_path)
        times = reference.lookup(gather.shot_id, gather.receiver_id)
        dtdx = dtdz = None
        if reference.has_slowness:
            dtdx, dtdz = reference.lookup_slowness(gather.shot_id, gather.receiver_id)
        paths = reference.lookup_path(gather.shot_id, gather.receiver_id)
        branches: dict[str, dict] = {}
        for branch in (geometry.left, geometry.right):
            if len(branch) < 3:
                continue
            try:
                branches[branch.side] = reference_branch_statistics(
                    branch,
                    geometry.source_z,
                    times[branch.index],
                    config.adequacy_p95_ms,
                    None if dtdx is None else dtdx[branch.index],
                    None if dtdz is None else dtdz[branch.index],
                    None if paths is None else [paths[i] for i in branch.index],
                )
            except SlownessRequiredError:
                raise  # a non-flat branch without reference slowness cannot be scored (R-005)
            except ValueError as exc:  # e.g. a short branch that never reaches the head wave
                branches[branch.side] = {"n_receivers": len(branch), "skipped": str(exc)}
                continue
            log.info("provided gather %s, %s branch: %d receivers", name, branch.side, len(branch))
            if "reference_slowness" in branches[branch.side]:
                fits = branches[branch.side]["reference_slowness"]
                reference_slowness_checks[f"{name}/{branch.side}"] = {
                    regime: fits[regime]["p95_abs_ms"]
                    for regime in ("direct_straight", "refracted")
                    if fits[regime]["n_pairs"]
                }
        provided[name] = {
            "segy": gather_config.segy,
            "reference": gather_config.reference,
            "reference_has_slowness": reference.has_slowness,
            "reference_has_paths": paths is not None,
            "reference_comments": list(reference.comments),
            "n_receivers_at_source": int(geometry.at_source.size),
            "branches": branches,
        }
    reference_slowness_p95 = max(
        (p95 for entry in reference_slowness_checks.values() for p95 in entry.values()),
        default=0.0,
    )

    checks = {
        "c2b_exact_parameters_equal_exact_pz": {
            "max_abs_difference_s_per_m": c2b_deviation,
            "limit_s_per_m": EXACT_PZ_LIMIT_S_PER_M,
            "passed": c2b_deviation <= EXACT_PZ_LIMIT_S_PER_M,
        },
        "c3b_exact_parameters_equal_pair_mean_pz": {
            "max_abs_difference_s_per_m": c3b_deviation,
            "limit_s_per_m": EXACT_PZ_LIMIT_S_PER_M,
            "passed": c3b_deviation <= EXACT_PZ_LIMIT_S_PER_M,
        },
        "flat_models_identical": {
            "max_spread_ms": flat_spread_ms,
            "limit_ms": FLAT_LIMIT_MS,
            "passed": flat_spread_ms <= FLAT_LIMIT_MS,
        },
        "flat_estimates": {
            "max_v1_relative_error": flat_v1,
            "max_v2_relative_error": flat_v2,
            "max_crossover_error_intervals": flat_crossover,
            "limit_relative": ESTIMATE_LIMIT_RELATIVE,
            "limit_intervals": CROSSOVER_LIMIT_INTERVALS,
            "passed": flat_v1 <= ESTIMATE_LIMIT_RELATIVE
            and flat_v2 <= ESTIMATE_LIMIT_RELATIVE
            and flat_crossover <= CROSSOVER_LIMIT_INTERVALS,
        },
        "provided_reference_slowness_fits": {
            "p95_abs_ms": reference_slowness_checks,
            "limit_ms": config.adequacy_p95_ms,
            "passed": reference_slowness_p95 <= config.adequacy_p95_ms,
        },
    }
    passed = all(c["passed"] for c in checks.values())
    for name, check in checks.items():
        log.info("check %s: %s", name, "passed" if check["passed"] else "FAILED")

    summary = summarise_model_fits(all_stats)
    decision = decide(
        summary,
        config.pass_fraction,
        config.robust_fraction,
        tuple(config.robustness_regimes),
    )
    log.info("decision rule: selected %s", decision["selected"])
    run.finish(
        {
            "all_checks_passed": passed,
            "checks": checks,
            "adequacy_p95_ms": config.adequacy_p95_ms,
            "fit_summary": summary,
            "fit_summary_by_surface": {
                name: summarise_model_fits(stats) for name, stats in by_surface.items()
            },
            "decision_rule": decision,
            "provided_gathers": provided,
            "scenarios": scenarios,
        }
    )
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
