"""Figures for experiment runs. Figures stay in the local run folder and are never committed
(S-003); anyone can regenerate them from the run's commit and config.

Colours: one fixed hue per moveout formulation (M1) or vertical-slowness model (M3), in the
categorical order of the validated reference palette (dataviz skill; adjacent-pair colour-vision
checks pass for these five). The exact (closed-form) values are drawn in the text colour. Every
multi-series panel has a legend, and the run's metrics.json is the table view of the same
numbers.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # files only; no display needed on any platform

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from sepick.evaluation.moveout_comparison import FORMULATIONS, SIGNED, BranchComparison  # noqa: E402
from sepick.evaluation.vertical_slowness_comparison import ModelComparison  # noqa: E402
from sepick.kinematics.vertical_slowness import MODELS  # noqa: E402

TEXT = "#191919"
TEXT_SECONDARY = "#666666"
GRID = "#e6e6e6"
SERIES = {
    "horizontal": "#257de0",
    "arc_length": "#f47230",
    "signed_exact_pz": "#00b894",
    "signed_c2": "#f2a600",
    "signed_c1": "#ee7fac",
}
MODEL_SERIES = {"C1": "#257de0", "C2a": "#f47230", "C2b": "#00b894", "C3b": "#f2a600"}
LABELS = {
    "horizontal": "horizontal",
    "arc_length": "arc length",
    "signed_exact_pz": "signed, exact $p_z$",
    "signed_c2": "signed, C2 regime values",
    "signed_c1": "signed, C1 best constant",
}


def _style(ax: plt.Axes, ylabel: str) -> None:
    ax.set_ylabel(ylabel, color=TEXT)
    ax.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(TEXT_SECONDARY)
    ax.tick_params(colors=TEXT_SECONDARY, labelcolor=TEXT)


def moveout_comparison_figure(
    path: Path,
    title: str,
    comparisons: Sequence[BranchComparison],
    source_z: float,
) -> None:
    """Five panels against signed offset (m): surface and source; first-arrival time; p_x; p_z
    exact and the p̂_z of each signed formulation; residual of each formulation (ms). Dashed lines
    mark the crossover of each branch; pairs whose first arrival is not exact are left out."""
    fig, axes = plt.subplots(5, 1, figsize=(9, 13), sharex=True, constrained_layout=True)
    surface_ax, time_ax, px_ax, pz_ax, residual_ax = axes
    excluded, labelled = 0, False
    for comparison in comparisons:
        branch, arrivals = comparison.branch, comparison.arrivals
        if len(branch) < 2:
            continue
        sign = -1.0 if branch.side == "left" else 1.0
        offset = sign * branch.u
        pair_offset = 0.5 * (offset[:-1] + offset[1:])
        first = not labelled  # legend entries once
        labelled = True

        surface_ax.plot(offset, branch.z, color=TEXT, linewidth=2)
        time_ax.plot(offset, arrivals.travel_time * 1e3, color=TEXT, linewidth=2)
        px_ax.plot(offset, arrivals.px * 1e3, color=TEXT, linewidth=2)
        pz_ax.plot(
            offset, arrivals.pz * 1e3, color=TEXT, linewidth=2, label="exact" if first else None
        )
        for name in SIGNED[1:]:  # the exact-p_z variant is the mean of the black line
            pz_ax.plot(
                pair_offset,
                comparison.pz_model[name] * 1e3,
                color=SERIES[name],
                linewidth=2,
                label=LABELS[name] if first else None,
            )
        for name in FORMULATIONS:
            residual = np.where(comparison.usable, comparison.residual[name], np.nan)
            residual_ax.plot(
                pair_offset,
                residual * 1e3,
                color=SERIES[name],
                linewidth=2,
                label=LABELS[name] if first else None,
            )
        excluded += int(np.count_nonzero(~comparison.usable))

        crossover = comparison.first_refracted_u()
        if np.isfinite(crossover):
            for ax in axes:
                ax.axvline(sign * crossover, color=TEXT_SECONDARY, linewidth=1, linestyle="--")

    surface_ax.plot(
        [0.0], [source_z], marker="*", markersize=12, color=TEXT, linestyle="none", label="source"
    )
    surface_ax.legend(frameon=False, loc="lower left", bbox_to_anchor=(0.0, 1.0))
    _style(surface_ax, "elevation (m)")
    _style(time_ax, "first arrival (ms)")
    _style(px_ax, "$p_x$ (ms/m)")
    _style(pz_ax, "$p_z$, $\\hat p_z$ (ms/m)")
    _style(residual_ax, "residual (ms)")
    pz_ax.legend(frameon=False, loc="lower left", bbox_to_anchor=(0.0, 1.0), ncols=3)
    residual_ax.legend(frameon=False, loc="lower left", bbox_to_anchor=(0.0, 1.0), ncols=3)
    residual_ax.set_xlabel("signed offset (m); dashed: first refracted receiver", color=TEXT)
    note = f"; {excluded} pairs left out (ray leaves the top layer)" if excluded else ""
    fig.suptitle(title + note, color=TEXT)
    fig.savefig(path, dpi=110)
    plt.close(fig)


def vertical_slowness_figure(
    path: Path,
    title: str,
    comparisons: Sequence[ModelComparison],
    case: str = "estimated",
    threshold_ms: float | None = None,
) -> None:
    """Three panels against signed offset (m): surface and source; p_z exact at each receiver and
    each model's pair value p̂_z,j at the pair's midpoint; residual of each model (ms), all for one
    parameter case. Dashed lines mark the first
    refracted receiver of each branch, dotted lines the fit threshold; pairs whose first arrival is
    not exact are left out."""
    fig, axes = plt.subplots(3, 1, figsize=(9, 9), sharex=True, constrained_layout=True)
    surface_ax, pz_ax, residual_ax = axes
    excluded, labelled, source_z = 0, False, None
    for comparison in comparisons:
        branch, arrivals = comparison.branch, comparison.arrivals
        sign = -1.0 if branch.side == "left" else 1.0
        offset = sign * branch.u
        pair_offset = 0.5 * (offset[:-1] + offset[1:])
        first = not labelled
        labelled, source_z = True, comparison.source_z

        surface_ax.plot(offset, branch.z, color=TEXT, linewidth=2)
        exact_pz = np.where(arrivals.exact, arrivals.pz, np.nan)
        pz_ax.plot(
            offset, exact_pz * 1e3, color=TEXT, linewidth=4, label="exact" if first else None
        )
        residual = comparison.residual(case)
        for m in MODELS:
            pz_ax.plot(
                pair_offset,
                comparison.pz_model[case][m] * 1e3,
                color=MODEL_SERIES[m],
                linewidth=1.5,
                label=m if first else None,
            )
            residual_ax.plot(
                pair_offset,
                np.where(comparison.usable, residual[m], np.nan) * 1e3,
                color=MODEL_SERIES[m],
                linewidth=1.5,
                label=m if first else None,
            )
        excluded += int(np.count_nonzero(~comparison.usable))
        crossover = comparison.first_refracted_u()
        if np.isfinite(crossover):
            for ax in axes:
                ax.axvline(sign * crossover, color=TEXT_SECONDARY, linewidth=1, linestyle="--")

    if source_z is not None:
        surface_ax.plot(
            [0.0],
            [source_z],
            marker="*",
            markersize=12,
            color=TEXT,
            linestyle="none",
            label="source",
        )
        surface_ax.legend(frameon=False, loc="lower left", bbox_to_anchor=(0.0, 1.0))
    if threshold_ms is not None:
        for level in (-threshold_ms, threshold_ms):
            residual_ax.axhline(level, color=TEXT_SECONDARY, linewidth=1, linestyle=":")
    _style(surface_ax, "elevation (m)")
    _style(pz_ax, "$p_z$, $\\hat p_z$ (ms/m)")
    _style(residual_ax, "residual (ms)")
    pz_ax.legend(frameon=False, loc="lower left", bbox_to_anchor=(0.0, 1.0), ncols=5)
    residual_ax.legend(frameon=False, loc="lower left", bbox_to_anchor=(0.0, 1.0), ncols=4)
    residual_ax.set_xlabel(
        "signed offset (m); dashed: first refracted receiver; dotted: fit threshold", color=TEXT
    )
    note = f"; {excluded} pairs left out (ray leaves the top layer)" if excluded else ""
    fig.suptitle(f"{title} ({case} parameters){note}", color=TEXT)
    fig.savefig(path, dpi=110)
    plt.close(fig)


ONSET_SERIES = {"none": "#257de0", "bandpass": "#f47230"}
PICKER_MARKERS = {"onset_llr": ("o", "Λ"), "filter_picker": ("x", "FilterPicker")}
REFERENCE_SERIES = {"first_break_ms": TEXT, "waveform_onset_ms": TEXT_SECONDARY}


def onset_picks_figure(
    path: Path,
    offset_m: np.ndarray,
    times_s: np.ndarray,
    data: np.ndarray,
    picks_s: dict[str, dict[str, np.ndarray]],
    references_s: dict[str, np.ndarray],
    title: str,
) -> None:
    """The gather as an image (each trace scaled to its own peak), with the single-trace picks and
    the reference times, against signed offset.

    ``picks_s`` maps a picker to its picks per preprocessing variant. The colour shows the
    variant, and the marker the picker.
    """
    order = np.argsort(offset_m)
    peak = np.nanmax(np.abs(data), axis=1, keepdims=True)
    scaled = np.divide(data, peak, out=np.zeros_like(data, dtype=float), where=peak > 0)
    fig, ax = plt.subplots(figsize=(10, 6.5), layout="constrained")
    ax.imshow(
        scaled[order].T,
        aspect="auto",
        cmap="gray_r",
        vmin=-1,
        vmax=1,
        extent=(
            float(offset_m[order][0]),
            float(offset_m[order][-1]),
            float(times_s[-1] * 1e3),
            float(times_s[0] * 1e3),
        ),
    )
    for name, values in references_s.items():
        ax.plot(
            offset_m[order],
            values[order] * 1e3,
            color=REFERENCE_SERIES.get(name, TEXT),
            linewidth=1.2,
            linestyle="-" if name == "first_break_ms" else "--",
            label=f"reference {name}",
        )
    for picker, variants in picks_s.items():
        marker, label = PICKER_MARKERS.get(picker, ("o", picker))
        for name, values in variants.items():
            ax.plot(
                offset_m[order],
                values[order] * 1e3,
                linestyle="none",
                marker=marker,
                markersize=3 if marker == "o" else 4,
                color=ONSET_SERIES.get(name, TEXT_SECONDARY),
                label=f"{label} pick, {name}",
            )
    ax.set_xlabel("Signed offset (m)", color=TEXT)
    _style(ax, "Time after the shot (ms)")
    ax.grid(False)
    ax.set_title(title, color=TEXT, loc="left")
    ax.legend(frameon=False, loc="lower right")
    fig.savefig(path, dpi=110)
    plt.close(fig)
