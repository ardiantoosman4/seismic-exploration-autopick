# Decision records

Every research or software decision has one record here. Records are never deleted. When a
decision changes, a new record supersedes the old one, and both stay.

- **R-NNN, research decisions:** scope, method and model choices. Each needs Research Plan V5,
  experimental evidence, or an explicit decision by the project owner.
- **S-NNN, software decisions:** tools, structure and conventions. Each needs the owner's
  approval.

Open questions live in [STATUS.md](../../STATUS.md) under *Pending decisions* until they are
decided here.

## Index

| ID | Title | Type | Status | Date |
|---|---|---|---|---|
| [R-001](R-001-research-scope-v5.md) | Research scope follows Research Plan V5 | Research | Accepted | 2026-12-19 |
| [R-002](R-002-no-eikonal-no-synthetic-generation.md) | No eikonal simulation or synthetic waveform generation in this repository | Research | Accepted | 2026-12-19 |
| [R-003](R-003-unet-benchmark-deferred.md) | U-Net benchmark implemented later | Research | Accepted | 2026-12-19 |
| [R-004](R-004-crossover-amendment-c3b.md) | crossover amendment: candidate C3b, and robustness judged on direct pairs | Research | Accepted | 2026-12-19 |
| [R-005](R-005-crossover-amendment-non-flat-reference.md) | crossover amendment: non-flat provided gathers, scored with the reference slowness | Research | Accepted | 2026-12-19 |
| [R-006](R-006-vertical-slowness-model-c3b.md) | The vertical-slowness model is C3b (Q-001) | Research | Accepted | 2026-12-19 |
| [R-007](R-007-reference-instant-minimum-phase.md) | Picks are scored against the kinematic arrival time, on minimum-phase gathers (Q-004) | Research | Accepted | 2026-12-19 |
| [R-008](R-008-dataset-splits.md) | Dataset splits: every gather on hand is for development; one model, one split | Research | Accepted | 2026-12-19 |
| [R-009](R-009-one-sided-onset-likelihood.md) | The single-trace onset likelihood allows only a rise in variance (Q-008) | Research | Accepted | 2026-12-19 |
| [R-010](R-010-filterpicker-comparison.md) | FilterPicker is scored beside the onset likelihood in M5 | Research | Accepted | 2026-12-19 |
| [R-011](R-011-filterpicker-tuning.md) | FilterPicker's settings are tuned on development gathers by hits | Research | Accepted | 2026-12-19 |
| [S-001](S-001-environment.md) | Environment: Python 3.11 with uv, on macOS and Windows | Software | Accepted | 2026-12-19 |
| [S-002](S-002-architecture.md) | Package architecture and import rules | Software | Accepted | 2026-12-19 |
| [S-003](S-003-data-figure-evidence-policy.md) | Data, figure and evidence policy | Software | Accepted | 2026-12-19 |
| [S-004](S-004-conventions.md) | Coordinate, time, file and accuracy conventions | Software | Accepted | 2026-12-19 |
| [S-005](S-005-git-workflow.md) | Git workflow | Software | Accepted | 2026-12-19 |
| [S-006](S-006-filterpicker-dependency.md) | Dependency on the PyPI package `filterpicker` (R-010) | Software | Accepted | 2026-12-19 |

## Template

Copy this into `R-NNN-<slug>.md` or `S-NNN-<slug>.md`:

```markdown
# R-NNN: <title>

| Type | Status | Date | Decided by |
|---|---|---|---|
| Research or Software | Proposed / Accepted / Superseded by X-NNN | YYYY-MM-DD | <who> |

## Context
What question had to be answered, and why now.

## Decision
What was decided, precisely enough to check later.

## Alternatives considered
Each alternative, and why it was not chosen.

## Evidence
Links to experiment reports, promoted run evidence, tests, or the owner's decision.

## Consequences
What changes, what it costs, and what it rules out.
```
