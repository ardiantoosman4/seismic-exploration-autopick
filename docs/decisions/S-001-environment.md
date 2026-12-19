# S-001: Environment: Python 3.11 with uv, on macOS and Windows

| Type | Status | Date | Decided by |
|---|---|---|---|
| Software | Accepted | 2026-12-19 | Project owner (plan approval) |

## Context

The project runs on a Mac (Apple Silicon) and a Windows PC, and both must use the same package
versions.

## Decision

- **Python 3.11**, set in `.python-version`.
- **A uv project.** `pyproject.toml` declares the direct dependencies with lower bounds. The
  committed `uv.lock` pins every package, direct and indirect, for both platforms. `uv sync`
  creates `.venv/`.
- **Direct dependencies:** NumPy, SciPy, ObsPy, Matplotlib, PyYAML, Pydantic v2.
- **Development tools:** pytest and ruff.
- **Added later, with a reason:**
  - Numba, at M8, only if profiling justifies it;
  - PyTorch, when the U-Net is scheduled (R-003).
- **Windows runs natively** in PowerShell. WSL is not needed, because the project is pure Python.
- **Cross-platform code:**
  - `pathlib` for every path;
  - no shell-specific commands;
  - LF line endings enforced by `.gitattributes`.

## Alternatives considered

- **`requirements.txt` with exact pins** (the convention in forward-modelling-seismic). Not chosen,
  for two reasons:
  - `uv.lock` also pins indirect dependencies for both platforms;
  - an installable package is importable from experiment scripts and notebooks without path
    workarounds.
- **WSL on Windows.** Not needed; no compiled third-party tools are involved.

## Evidence

The owner approved uv, and setup for both platforms, on 2026-12-19.

## Consequences

- Change a dependency with `uv add` or `uv remove`, commit the updated `uv.lock`, and run the tests
  on both machines.
- The Windows setup guide stays marked "not checked yet" until someone has run it on Windows.
