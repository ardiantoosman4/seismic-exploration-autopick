# S-004: Coordinate, time, file and accuracy conventions

| Type | Status | Date | Decided by |
|---|---|---|---|
| Software | Accepted | 2026-12-19 | Claude, delegated by the project owner ("choose what is appropriate") |

## Context

V5 fixes elevation positive up and $\Delta z_j=z_j-z_{j-1}$, with each branch processed outward
(§3). Several things remained open:
- the sign of the horizontal coordinate;
- the time origin;
- the file formats;
- the predefined accuracy tolerance (§14.1).

## Decision

- **Coordinates:**
  - projected coordinates in metres; elevation positive up;
  - a signed profile coordinate along the line, used for signed offsets in plots and reports;
  - within a branch, $u$ is the horizontal distance from the shot, so $\Delta u>0$ and $p_x\geq0$
    on both branches ([notation.md](../research/notation.md)).
- **Time:**
  - always relative to the source origin time;
  - seconds in code, milliseconds in files;
  - the SEG-Y delay recording time gives the time of the first sample, which may be negative.
- **Input:** SEG-Y with geometry in standard trace headers. Reference first-break files are CSV,
  keyed by `shot_id` and `receiver_id`, with times in ms ([data/README.md](../../data/README.md)).
- **Output:** the V5 §15 table as CSV; NULL is an empty time with `validity = NULL`
  ([conventions.md](../architecture/conventions.md)).
- **Accuracy:**
  - report the share of picks within ±1 and ±2 samples (V5 §14.1);
  - the predefined time tolerance defaults to **2 ms** and is configurable. It does not depend on
    the sample interval, so results compare across datasets.

## Alternatives considered

- **A signed $u$ within branches** ($p_x<0$ on the left branch). Not chosen: it needs two slowness
  grids and sign-dependent code.
- **Times relative to the first sample.** Not chosen: they break as soon as a gather has a non-zero
  delay.

## Evidence

V5 §3, §14.1 and §15. The owner delegated the open choices on 2026-12-19.

## Consequences

- The geometry code converts between profile coordinates and per-branch distances in one place
  (`io/geometry.py`).
- The reference-file format fixes the time origin: milliseconds after the source origin time.
  Times measured from the first sample must be converted before they go into a reference file.
