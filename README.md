# sepick: elevation-aware automatic first-break picking

Research code for **Elevation-Aware Automatic First-Break Picking Using Spatial Waveform Coherence
and Kinematic Constraints for Seismic Refraction Data** (Research Plan V5).

> **Status: early research.** The project structure, environment and documentation are in place.
> The picker is **not implemented and not validated yet**. Progress is tracked in
> [STATUS.md](STATUS.md).

## Research problem

In a shot gather, the earliest seismic arrival is often neither the strongest nor the most
coherent event, which makes automatic first-break picking unreliable. This project targets:

- weak first arrivals and low signal-to-noise ratios;
- overlapping seismic phases (shingling);
- the direct-to-refracted crossover;
- dead or malfunctioning receivers;
- irregular receiver spacing;
- undulating surface topography;
- variable near-surface velocity.

**Central hypothesis** (V5 §1.3): combining individual-trace onset evidence, spatially coherent
waveform evidence, and physically validated elevation-aware kinematic constraints can improve
automatic first-break picking accuracy compared with conventional trace-by-trace and
horizontal-only spatial picking methods. The objectives are listed in
[V5 §1.4](docs/research/research-plan-v5.md#14-research-objectives).

## Method

The picker processes **provided 2D SEG-Y shot gathers** using the actual source and receiver
coordinates and elevations:

1. **Seismic input**: shot gathers, sampling interval, source and receiver X, Y, Z, trace validity.
2. **Geometry and preprocessing**: receiver ordering, split-spread branches, signed horizontal
   and vertical displacement (Δu, Δz), trace quality control.
3. **Waveform evidence**: single-trace onset likelihood, an explicit first-arrival preference,
   and elevation-aware local slant stacking with normalized coherence.
4. **Kinematics**: horizontal apparent slowness plus signed topographic moveout; the
   vertical-slowness model (C1, C2 or C3) is chosen from evidence.
5. **Inference**: minimum-cost dynamic programming (Viterbi) over states s_j = (t_j, p_x,j) with
   Huber transition costs and explicit gap bridging across dead receivers.
6. **Output**: a first-break time, or NULL, for every receiver. The output keeps the actual
   acquisition geometry, and no elevation statics are applied.

**Out of scope:**
- arrival-time uncertainty, posterior probability or calibration;
- Forward–Backward inference, probabilistic reliability estimates;
- full 3D propagation, automatic elevation statics;
- eikonal simulation and synthetic waveform generation, which happen outside this repository
  ([R-002](docs/decisions/R-002-no-eikonal-no-synthetic-generation.md)).

## Capabilities

| Capability | Milestone | State |
|---|---|---|
| Project structure, environment, documentation, import-rule tests | — | Implemented |
| SEG-Y reading and acquisition geometry | M1 | Planned |
| Horizontal, arc-length and signed moveout | M1 | Planned |
| Vertical-slowness model selection (C1/C2/C3) | M3 | Planned |
| Dataset catalogue and reference first-break files | M4 | Planned |
| Single-trace onset likelihood | M5 | Planned |
| First-arrival preference | M6 | Planned |
| Elevation-aware slant stack | M7 | Planned |
| Viterbi picking with gap bridging | M8 | Planned |
| Performance and sensitivity evaluation | M9 | Planned |
| Benchmarks: STA/LTA, AIC, slant stack | M10 | Planned |
| Benchmark: 2D U-Net | M10 | Later ([R-003](docs/decisions/R-003-unet-benchmark-deferred.md)) |

"Implemented" means the code exists and its tests pass. A capability counts as validated only
when STATUS.md links it to documented evidence. Nothing scientific is validated yet.

## Repository layout

```text
src/sepick/      the Python package (layers and import rules: docs/architecture/overview.md)
tests/           pytest suite
experiments/     one folder per experiment: run.py + config.yaml
configs/         picker parameter sets (from M5)
data/            input data: kept local, never committed (see data/README.md)
results/         experiment run folders: kept local, never committed
notebooks/       exploration only
docs/            research, architecture, experiments, decisions
```

## Setup

Both platforms use [uv](https://docs.astral.sh/uv/). It installs Python 3.11 and the exact
package versions recorded in `uv.lock`, so the Mac and the Windows PC get the same environment.

### macOS (Apple Silicon)

Steps 3 and 4 were checked on macOS 26 (Apple Silicon) on 2026-12-19. Step 2 works once the
repository has been pushed to GitHub. Run each command in the **Terminal** app.

1. Install [Homebrew](https://brew.sh) if you do not have it, then uv:

   ```bash
   brew install uv
   ```

2. Get the project:

   ```bash
   git clone https://github.com/ardiantoosman4/seismic-exploration-autopick.git
   ```

   ```bash
   cd seismic-exploration-autopick
   ```

3. Create the environment. This creates `.venv/`, installs Python 3.11 if needed, and installs
   the locked packages:

   ```bash
   uv sync
   ```

4. Check the setup. Every test should pass:

   ```bash
   uv run pytest
   ```

### Windows

**Not checked yet on a Windows machine.** These are the expected commands. Run them in
**PowerShell**. The project runs as a native Windows program; WSL is not needed.

1. Install [Git for Windows](https://git-scm.com/download/win) if you do not have it, then uv:

   ```powershell
   winget install --id astral-sh.uv -e
   ```

   Close PowerShell and open it again, so it finds `uv`.

2. Get the project:

   ```powershell
   git clone https://github.com/ardiantoosman4/seismic-exploration-autopick.git
   ```

   ```powershell
   cd seismic-exploration-autopick
   ```

3. Create the environment:

   ```powershell
   uv sync
   ```

4. Check the setup. Every test should pass:

   ```powershell
   uv run pytest
   ```

The repository keeps LF line endings on every platform through `.gitattributes`, so no Git
setting is needed.

### Using the environment

`uv run <command>` runs a command inside `.venv/` without activating it. To activate it instead:

| | Command |
|---|---|
| macOS | `source .venv/bin/activate` |
| Windows (PowerShell) | `.venv\Scripts\Activate.ps1` |

## Running tests

| Purpose | Command |
|---|---|
| Full suite | `uv run pytest` |
| Skip long tests | `uv run pytest -m "not slow"` |
| Skip tests that need files in `data/` | `uv run pytest -m "not data"` |
| Lint | `uv run ruff check .` |
| Format | `uv run ruff format .` |

## Running experiments

No experiment exists yet. Each experiment will live in `experiments/<name>/` and be run as:

```bash
uv run python experiments/<name>/run.py experiments/<name>/config.yaml
```

Each run writes a new folder `results/<name>/<YYYYmmdd-HHMMSS>-<label>/`, which stays local. That
folder holds the resolved configuration, a manifest (git commit, package versions, input file
hashes), metrics and figures. The conventions are in
[docs/architecture/conventions.md](docs/architecture/conventions.md).

## Data

SEG-Y shot gathers are the required input. They are never committed. Reference first-break times
for accuracy evaluation are separate files, supplied later. Where to put each file, the SEG-Y
headers sepick reads, and the reference-file format are all in [data/README.md](data/README.md).

## Documentation

Each fact lives in one place, and other files link to it.

| File | Job |
|---|---|
| [STATUS.md](STATUS.md) | Where the project is: milestones, evidence, pending decisions |
| [docs/research/research-plan-v5.md](docs/research/research-plan-v5.md) | Scientific source of record (Research Plan V5) |
| [docs/research/](docs/research/) | Notation, kinematics, limitations |
| [docs/architecture/](docs/architecture/) | Package structure, data flow, conventions |
| [docs/experiments/](docs/experiments/README.md) | Experiment designs and results |
| [docs/decisions/](docs/decisions/README.md) | Research (R-) and software (S-) decisions |
| [data/README.md](data/README.md) | Input data placement and formats |
| [AGENTS.md](AGENTS.md) | Rules for AI coding agents (CLAUDE.md imports it) |

## Related project

[forward-modelling-seismic](https://github.com/ardiantoosman4/forward-modelling-seismic) builds
2D velocity models and runs SPECFEM2D to produce synthetic SEG-Y shot gathers. Those gathers can be
used as input here. They are labelled unvalidated in that project until its validation stage is
complete.

## License

Private research repository. No license is granted.
