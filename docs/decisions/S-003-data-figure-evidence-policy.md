# S-003: Data, figure and evidence policy

| Type | Status | Date | Decided by |
|---|---|---|---|
| Software | Accepted | 2026-12-19 | Project owner |

## Context

The repository is private. Seismic data is large, and real data may be confidential. Research
claims still need evidence that can be traced in git.

## Decision

- **No data in git.** This covers SEG-Y files (synthetic or real), reference first-break files,
  and processed products. Data lives under `data/`, which git ignores except for its README, the
  `.gitkeep` files and (from M4) the metadata-only `data/catalog.yaml`.
- **No figures in git**, of any format. Figures are regenerated from run folders.
- **Evidence is text.** A run that supports a claim is promoted by copying its resolved config,
  manifest and metrics into `docs/experiments/<name>/evidence/<run>/`
  ([conventions.md](../architecture/conventions.md#evidence-promotion)).
- Run folders under `results/` stay local.
- Notebooks are committed with their outputs cleared.

## Alternatives considered

Committing curated figures alongside text evidence. Not chosen: the owner does not want figures,
or anything derived from real data beyond metrics, in the repository.

## Evidence

Owner decision, 2026-12-19: "private, but skip the real data and figure".

## Consequences

- `.gitignore` excludes data folders, seismic and array formats, and all figure formats.
- Reproducing a figure needs the commit, the config and the input files. The manifest records the
  input files' SHA-256 hashes.
