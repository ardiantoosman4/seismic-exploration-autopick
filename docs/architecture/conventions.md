# Conventions: data, outputs, configuration and runs

Symbols and sign conventions are in [notation.md](../research/notation.md). Input file placement
and formats are in [data/README.md](../../data/README.md). The decisions behind both pages are
[S-003](../decisions/S-003-data-figure-evidence-policy.md) and
[S-004](../decisions/S-004-conventions.md).

## Units and time

- Code works in SI units: m, s, m/s, s/m.
- Files store times in **milliseconds after the source origin time**.
- Times are always relative to the source origin time. The reader converts the SEG-Y delay
  recording time into the time of the first sample, and that time may be negative.
- Coordinates are projected coordinates in metres. Elevations are positive up.

## Picks output (V5 §15)

The output is one CSV file per input SEG-Y file, with one row per trace:

```csv
shot_id,receiver_id,source_x,source_y,source_z,receiver_x,receiver_y,receiver_z,first_break_ms,validity
1,1,200.00,0.00,-10.00,0.00,0.00,0.00,152.413,accepted
1,2,200.00,0.00,-10.00,10.00,0.00,0.00,,NULL
```

- `source_z` and `receiver_z` are elevations. The source elevation is the surface elevation at the
  source minus the source depth.
- `validity` is `accepted` or `NULL`. A NULL row has an empty `first_break_ms` (V5 §9.5).
- The key columns `shot_id` and `receiver_id` are the same as in reference files, so picks and
  references join row by row.

## Configuration

- Configs are YAML files, validated with Pydantic models in the orchestration layer
  (`sepick.experiment`). Scientific functions receive explicit arguments, never config objects.
- Each experiment's config lives in `experiments/<name>/config.yaml`. Variants sit next to it as
  `config_<variant>.yaml`.
- Picker parameters live in `configs/baseline.yaml` from M5 onwards. At M9 they are frozen as
  `configs/frozen-<YYYYmmdd>.yaml`, which is never edited after that (V5 §11.4).
- Machine-specific overrides go in `configs/local/`, which is not committed.
- Paths in configs are relative to the repository root and use `/`, so they work on macOS and
  Windows.

## Run folders

Each experiment run writes a new folder, `results/<experiment>/<YYYYmmdd-HHMMSS>-<label>/`, and
never overwrites an existing one:

| File | Contents |
|---|---|
| `config.yaml` | The resolved configuration, with every default filled in |
| `manifest.yaml` | Git commit and dirty flag; sepick, Python and package versions; platform; input files with SHA-256 hashes; random seeds; start and end time |
| `metrics.json` | Every number the run reports |
| `figures/` | Plots (local only) |
| `logs/` | Log output |

## Evidence promotion

When a run supports a claim in an experiment report, promote it:
1. Copy `config.yaml`, `manifest.yaml` and `metrics.json` to
   `docs/experiments/<experiment>/evidence/<run-folder-name>/`.
2. Commit them.
3. Link that folder from the report and from STATUS.md.

Rules:
- Promote only from a clean working tree; the manifest's dirty flag must be false.
- Never promote figures. Anyone can regenerate them from the run folder with the same commit and
  config.
- Metrics from real data may be committed. Real data and figures may not.

## What is tracked

| Tracked in git | Local only |
|---|---|
| `src/`, `tests/`, `experiments/` scripts and configs, `configs/` | All of `data/`, except `data/README.md`, the `.gitkeep` files and (from M4) `data/catalog.yaml` |
| `docs/`, including promoted text evidence | `results/` run folders |
| `pyproject.toml`, `uv.lock`, `.python-version` | All figures (png, jpg, svg, pdf, …) |
| Notebooks, with outputs cleared | `.venv/`, caches, `configs/local/`, secrets |
