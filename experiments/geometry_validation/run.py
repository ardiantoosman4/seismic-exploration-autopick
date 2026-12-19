"""Run the geometry_validation experiment (docs/experiments/geometry_validation/README.md).

    uv run python experiments/geometry_validation/run.py [--config PATH]

Writes a run folder under results/geometry_validation/. Exit code 0 when every validity check of
the design passes, 1 otherwise. The scientific logic is in sepick.evaluation.moveout_comparison.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

from sepick.evaluation.moveout_comparison import (
    GaussianFeature,
    Surface,
    acquisition_deviation,
    branch_statistics,
    compare_branch,
    exact_pz_head_residual,
    formulation_spread,
    reference_agreement,
    summarise_fits,
)
from sepick.experiment import (
    GeometryValidationConfig,
    SurfaceConfig,
    load_config,
    repository_path,
    start_run,
)
from sepick.io.geometry import split_branches, spread_geometry
from sepick.io.picks import read_reference_times
from sepick.io.segy_reader import read_shot_gather
from sepick.kinematics.analytic import TwoLayerModel
from sepick.plotting import moveout_comparison_figure

ROOT = Path(__file__).resolve().parents[2]
EXPERIMENT = "geometry_validation"
DEFAULT_CONFIG = Path(__file__).resolve().parent / "config.yaml"

# Validity limits of the design (success criteria), and the header precision of the gather.
FLAT_LIMIT_MS = 1e-9
HEAD_LIMIT_MS = 1e-6
REFERENCE_ROUNDING_MS = 0.0005
POSITION_LIMIT_M = 0.005  # half the 1 cm resolution of a -100 scalar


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
    config = load_config(args.config, GeometryValidationConfig)
    provided = config.provided_gather
    segy_path = repository_path(ROOT, provided.segy)
    reference_path = repository_path(ROOT, provided.reference)

    run = start_run(
        ROOT, EXPERIMENT, config, config.label, inputs=[args.config, segy_path, reference_path]
    )
    log = run.logger

    variations = {"baseline": None, **config.variations}
    scenarios: dict[str, dict] = {}
    all_branch_stats: list[dict] = []
    flat_spread_ms = 0.0
    head_residual_ms = 0.0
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
                    compare_branch(b, source_z, model) for b in (left, right) if len(b) >= 2
                ]
                key = f"{surface_name}/{variation_name}/source_{source_position:g}m"
                branches = {}
                for comparison in comparisons:
                    stats = branch_statistics(comparison, config.adequacy_p95_ms)
                    branches[comparison.branch.side] = stats
                    all_branch_stats.append(stats)
                    head_residual_ms = max(
                        head_residual_ms, exact_pz_head_residual(comparison) * 1e3
                    )
                    if surface_name == config.flat_surface:
                        flat_spread_ms = max(flat_spread_ms, formulation_spread(comparison) * 1e3)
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
                figure = run.figures / (key.replace("/", "__") + ".png")
                moveout_comparison_figure(figure, key, comparisons, source_z)
                log.info("%s: %d branch(es)", key, len(comparisons))

    gather = read_shot_gather(segy_path)
    geometry = spread_geometry(gather)
    acquisition = acquisition_deviation(
        gather,
        provided.first_x,
        provided.spacing,
        provided.receiver_z,
        provided.source_x,
        provided.source_z,
    )
    agreement = reference_agreement(
        gather,
        geometry,
        read_reference_times(reference_path),
        TwoLayerModel(**provided.model.model_dump()),
    )
    position_errors = [v for k, v in acquisition.items() if k.endswith("_m")]
    checks = {
        "flat_formulations_identical": {
            "max_spread_ms": flat_spread_ms,
            "limit_ms": FLAT_LIMIT_MS,
            "passed": flat_spread_ms <= FLAT_LIMIT_MS,
        },
        "signed_exact_pz_head_wave": {
            "max_abs_residual_ms": head_residual_ms,
            "limit_ms": HEAD_LIMIT_MS,
            "passed": head_residual_ms <= HEAD_LIMIT_MS,
        },
        "provided_gather_geometry": {
            **acquisition,
            "limit_m": POSITION_LIMIT_M,
            "passed": acquisition["n_receivers"] == provided.receivers
            and max(position_errors) <= POSITION_LIMIT_M,
        },
        "provided_gather_reference_times": {
            **agreement,
            "limit_ms": REFERENCE_ROUNDING_MS,
            "passed": agreement["n_without_reference"] == 0
            and agreement["max_abs_difference_ms"] <= REFERENCE_ROUNDING_MS + 1e-9,
        },
    }
    passed = all(c["passed"] for c in checks.values())
    for name, check in checks.items():
        log.info("check %s: %s", name, "passed" if check["passed"] else "FAILED")

    run.finish(
        {
            "all_checks_passed": passed,
            "checks": checks,
            "adequacy_p95_ms": config.adequacy_p95_ms,
            "fit_summary": summarise_fits(all_branch_stats),
            "scenarios": scenarios,
        }
    )
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
