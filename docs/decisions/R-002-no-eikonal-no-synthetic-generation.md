# R-002: No eikonal simulation or synthetic waveform generation in this repository

| Type | Status | Date | Decided by |
|---|---|---|---|
| Research | Accepted | 2026-12-19 | Project owner |

## Context

V5 uses an eikonal solver (scikit-fmm or PyKonal) for two jobs:
- to validate the vertical-slowness model (§4.3, §13.3, Milestones 2–3, Experiment 01);
- to generate synthetic waveforms for testing (§13.1, Milestone 4).

The owner wants this repository focused on processing seismic data to pick the first breaks of
direct and refracted waves.

## Decision

- This repository processes **provided SEG-Y shot gathers**. SEG-Y input is mandatory. It contains
  **no eikonal solver** and **does not generate synthetic waveforms**.
- Reference first-break times for accuracy evaluation are supplied later as **separate files**, in
  the format defined in [data/README.md](../../data/README.md#reference-first-break-times).
- Processing-only perturbations of provided gathers are allowed, for example marking valid traces
  as dead, or applying known static shifts. Noisy or muted variants come from the data provider.

## Alternatives considered

- **Eikonal solver in this repository** (V5 as written). Not chosen: the owner wants data
  generation kept out of the picking code.
- **Reuse a solver from the forward-modelling project.** Not needed now. That project plans its own
  independent travel-time reference, and its output can arrive here as reference files.

## Evidence

Owner decision, 2026-12-19.

## Consequences

- **Milestone 2** (eikonal simulation) is dropped.
- **Milestone 4** becomes dataset preparation: catalogue the provided gathers, read the reference
  files, and assign the development, validation and test splits.
- **Milestone 3** chooses C1 or C2 (C3 only if both fail) from:
  - closed-form analytic cases (the Milestone 1 comparison, see
    [kinematics.md](../research/kinematics.md));
  - provided gathers that have reference times.

  How $\hat p_z$ is obtained is open (Q-001 in STATUS.md); V5 §11.2 said "selected through eikonal
  validation".
- **Accuracy metrics** wait for reference files. Until then, only coverage and runtime can be
  reported.
- **V5 sections affected:**
  - the introduction's first principle ("Let the eikonal experiment determine …");
  - §4.3; in §4.4, the eikonal condition on C1 and the decision-rule table;
  - §11.2 ($\hat p_z$);
  - §13.1–§13.3; §13.4, whose traces are not constructed here;
  - §16 (eikonal row, `simulation/`, notebooks 02 and 03);
  - §17 Milestones 2–4;
  - §18 Contribution 2 (validation against eikonal gradients);
  - §19 rows "Vertical slowness" and "Synthetic validation";
  - §20.1; §21 (Experiment 01).
- **Limitation:** kinematic validation no longer covers arbitrary topography with travel-time
  fields; see [limitations.md](../research/limitations.md).
