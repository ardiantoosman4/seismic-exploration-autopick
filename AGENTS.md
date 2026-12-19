# AGENTS.md for sepick

Rules for AI coding agents (Claude Code and others) working in this repository. CLAUDE.md imports
this file. Where a rule is defined in another file, it is stated here in one line with a link to
that file, which holds the details.

## Read first

1. [STATUS.md](STATUS.md): the active milestone, its deliverables, pending decisions, and the
   rules for updating the file.
2. [docs/research/research-plan-v5.md](docs/research/research-plan-v5.md): the scientific source of
   record. Read it together with the [decision records](docs/decisions/README.md) that supersede
   parts of it.
3. Before writing code:
   - [docs/architecture/overview.md](docs/architecture/overview.md): layers and import rules;
   - [docs/architecture/conventions.md](docs/architecture/conventions.md): outputs, configs, run
     folders and evidence;
   - [docs/research/notation.md](docs/research/notation.md): symbols and their code names, units,
     signs and the time origin.

Commands for setup, tests, lint and experiments are in the [README](README.md#commands).

## What this project is

A research picker for the first breaks of direct and refracted waves. The method is summarised in
the [README](README.md#method) and defined in V5.

## Scope guard

Never add any of the following, not even as preparation:

- arrival-time uncertainty, posterior probabilities or calibration, Forward–Backward inference,
  or probabilistic reliability estimates ([R-001](docs/decisions/R-001-research-scope-v5.md));
- full 3D propagation, crossline effects, or automatic elevation statics (R-001);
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
   and metrics are promoted as evidence
   ([conventions.md](docs/architecture/conventions.md#evidence-promotion)).
6. **Update STATUS.md** after every task, following the rules at the top of that file. Never mark a
   milestone Completed.
7. **Report at the end of every task:** files changed, commands run, test results, STATUS changes
   and open issues.
8. **Commit on `main`** once the owner approves the work. Never push unless asked
   ([S-005](docs/decisions/S-005-git-workflow.md)).

## Data and figures

- Never commit data of any kind (SEG-Y files, reference times, processed files; real or
  synthetic), and never commit figures
  ([S-003](docs/decisions/S-003-data-figure-evidence-policy.md)). Inputs go where
  [data/README.md](data/README.md) says.
- Inputs are read-only. Processing writes new files under `data/processed/` or `results/`.
- Keep three things separate:
  - the provided gathers;
  - the reference first-break times;
  - the picks produced by the code under test.

  Never use the picker's own picks as its reference.

## Platforms ([S-001](docs/decisions/S-001-environment.md))

The code runs on macOS and natively on Windows. It must work on both:

- Use `pathlib` for every path. Never hard-code absolute paths.
- Use no shell-specific commands in code. Call `subprocess` with argument lists, never shell
  strings.
- Never create file names that differ only in case.
- When setup steps differ between platforms, document both in the README, labelled *macOS* and
  *Windows*. Mark the side you could not check as "Not checked yet".

## Code conventions

- Python 3.11, with type hints everywhere.
- Write vectorised NumPy and SciPy code. Use Numba only where profiling shows a need (S-001).
- The docstring of a scientific function states its equation (citing the V5 section) and its
  units.
- Prefer small functions that take arrays and dataclasses. Scientific modules never read config
  files or global state.
- Respect the import rules in
  [docs/architecture/overview.md](docs/architecture/overview.md#import-rules), which
  `tests/test_architecture.py` enforces.
- Error messages say what is wrong and how to fix it.
- Write unit tests for all math, sign conventions and geometry:
  - Write test SEG-Y files to `tmp_path`; never commit binary fixtures.
  - A test that needs files in `data/` gets `@pytest.mark.data` and skips itself when the files
    are absent.
  - Mark long tests with `@pytest.mark.slow`.
- Notebooks are for exploration only. Clear their outputs before committing (S-003), and move
  reusable code into `src/sepick/`.
