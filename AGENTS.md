# AGENTS.md for sepick

Rules for AI coding agents (Claude Code and others) working in this repository. CLAUDE.md imports
this file.

## Read first

1. [STATUS.md](STATUS.md): the active milestone, pending decisions, and the rules for updating
   the file.
2. [docs/research/research-plan-v5.md](docs/research/research-plan-v5.md): the scientific source of
   record. Read it together with the [decision records](docs/decisions/README.md) that supersede
   parts of it.
3. [docs/architecture/overview.md](docs/architecture/overview.md) and
   [conventions.md](docs/architecture/conventions.md), before writing code.

## What this project is

Research code that picks first breaks (the direct and refracted first arrivals) on provided 2D
SEG-Y shot gathers, using the actual source and receiver elevations. It combines:

- single-trace onset evidence;
- elevation-aware local slant stacking;
- signed topographic kinematics;
- minimum-cost dynamic programming (Viterbi) with gap bridging.

The output is a first-break time, or NULL, for every receiver.

## Scope guard

Never add any of the following, not even as preparation:

- arrival-time uncertainty, posterior probabilities or calibration, Forward–Backward inference,
  or probabilistic reliability estimates;
- full 3D propagation, crossline effects, or automatic elevation statics;
- an eikonal solver or synthetic waveform generation
  ([R-002](docs/decisions/R-002-no-eikonal-no-synthetic-generation.md));
- the U-Net benchmark before it is scheduled
  ([R-003](docs/decisions/R-003-unet-benchmark-deferred.md));
- a database, web service, API, GUI, or a heavyweight experiment-management tool.

Anything outside V5, as amended by the decision records, needs a proposal and a new decision
record first.

## Working rules

1. **Work on one milestone at a time**: the active one in STATUS.md. Create a module only when its
   milestone starts.
2. **Inspect before changing.** Read the relevant files first, and explain the plan before
   making substantial changes.
3. **No silent decisions.** Propose any research or software decision and wait for the owner's
   approval. Then record it as an R- or S- record in `docs/decisions/`.
4. **Implement candidate models only when experiments call for them.** Start with C1 and C2. Add
   C3 only if both fail.
5. **Never invent results.** Every number in the docs comes from a run whose config, manifest
   and metrics are promoted as evidence.
6. **Update STATUS.md** by its rules after every task. Never mark a milestone Completed.
7. **Report at the end of every task:** files changed, commands run, test results, STATUS
   changes and open issues.
8. **Commit on `main`** once the owner approves the work. Never push unless asked
   ([S-005](docs/decisions/S-005-git-workflow.md)).

## Data and figures ([S-003](docs/decisions/S-003-data-figure-evidence-policy.md))

- Never commit SEG-Y files, reference times or other data (real or synthetic), and never commit
  figures. Where inputs go is described in [data/README.md](data/README.md).
- Inputs are read-only. Processing writes new files under `data/processed/` or `results/`.
- Keep three things separate:
  - the provided gathers;
  - the reference first-break times;
  - the picks produced by the code under test.

  Never use the picker's own picks as its reference.

## Platforms ([S-001](docs/decisions/S-001-environment.md))

The code runs on macOS and natively on Windows. It must work on both:

- Use `pathlib` for every path. Never hard-code absolute paths. Paths in config files are
  relative to the repository root and use `/`.
- Use no shell-specific commands in code. Call `subprocess` with argument lists, never shell
  strings.
- Never create file names that differ only in case.
- Text files use LF line endings, which `.gitattributes` enforces.
- When setup steps differ between platforms, document both in the README, labelled *macOS* and
  *Windows*. Mark the side you could not verify as unverified.

## Scientific conventions ([S-004](docs/decisions/S-004-conventions.md))

Symbols and their code names are in [docs/research/notation.md](docs/research/notation.md).

- Code uses SI units: m, s, m/s, s/m. Files store times in ms after the source origin time.
- z is elevation, positive up.
- Each branch is processed outward from the shot, and u is the horizontal distance from the
  shot along the profile. So Δu > 0 and p_x ≥ 0. Δz_j = z_j − z_{j−1}.
- Times are relative to the source origin time, not to the first sample. SEG-Y delays can be
  negative.
- Dead or unusable receivers stay in the geometry, and their output is NULL.

## Code conventions

- Python 3.11, with type hints everywhere.
- Write vectorised NumPy and SciPy code. Use Numba only where profiling shows a need.
- The docstring of a scientific function states its equation (citing the V5 section) and its
  units.
- Prefer small functions that take arrays and dataclasses. Scientific modules never read config
  files or global state.
- Respect the import rules in
  [docs/architecture/overview.md](docs/architecture/overview.md), which
  `tests/test_architecture.py` enforces.
- Error messages say what is wrong and how to fix it.
- Write unit tests for all math, sign conventions and geometry:
  - Write test SEG-Y files to `tmp_path`; never commit binary fixtures.
  - A test that needs files in `data/` gets `@pytest.mark.data` and skips itself when the files
    are absent.
  - Mark long tests with `@pytest.mark.slow`.
- Notebooks are for exploration only. Clear their outputs before committing, and move reusable
  code into `src/sepick/`.

## Commands

| Purpose | Command |
|---|---|
| Install or update the environment | `uv sync` |
| Run the tests | `uv run pytest` |
| Run the fast tests that need no data | `uv run pytest -m "not slow and not data"` |
| Lint and format | `uv run ruff check .` and `uv run ruff format .` |
| Run an experiment (once one exists) | `uv run python experiments/<name>/run.py experiments/<name>/config.yaml` |
