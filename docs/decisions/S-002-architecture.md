# S-002: Package architecture and import rules

| Type | Status | Date | Decided by |
|---|---|---|---|
| Software | Accepted | 2026-12-19 | Project owner (plan approval) |

## Context

V5 §16 proposes a repository layout. Taken literally, some of it does not work in Python, and some
of it is outside the scope set by R-002.

## Decision

The V5 §16 module names and experiment folders are adopted, with these changes:

1. **Namespace.** All modules live under `src/sepick/`. V5 places a top-level package named `io`
   directly under `src/`, which would hide Python's standard-library `io` module and break imports.
2. **No `simulation/` package** (R-002). Closed-form reference times for validation live in
   `kinematics/analytic.py`.
3. **`benchmarks/` lives inside the package**, so benchmarks share the evaluation code and tests.
4. **Orchestration support.** Two modules support experiments:
   - `experiment.py`: config loading, run folders, manifests;
   - `plotting.py`: figures.

   Each experiment is a folder `experiments/<name>/` holding `run.py` and `config.yaml`. Run
   outputs go to `results/`.
5. **Two experiment folders beyond V5's list:** `benchmarking` (M10) and `real_data` (M11), created
   when those milestones start.

The **import rules** are listed in [overview.md](../architecture/overview.md) and enforced by
`tests/test_architecture.py`:
- only orchestration modules import orchestration code;
- the picker core never imports evaluation, benchmark or analytic reference code;
- `inference` stays generic.

Modules are created only when their milestone starts.

## Alternatives considered

- **The V5 tree exactly.** Not chosen: the `io` clash, and `simulation/` is out of scope.
- **A separate `geometry/` package.** Not chosen: V5's `io/geometry.py` placement is kept, to stay
  close to the plan.

## Evidence

The owner approved the project plan on 2026-12-19.

## Consequences

- Imports read `from sepick.kinematics import signed_moveout`.
- A violated import rule fails the test suite.
