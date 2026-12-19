# Architecture overview

`sepick` is a plain Python package (`src/sepick/`) with thin experiment scripts around it. It has
no services, database or GUI. The layout follows the V5 §16 tree, with the changes recorded in
[S-002](../decisions/S-002-architecture.md). A module is created only when its milestone starts;
today only the package root exists.

## Layers and modules

| Layer | Modules (V5 names) | Responsibility | Milestone |
|---|---|---|---|
| Input and geometry | `io/segy_reader.py` | Read SEG-Y shot gathers with ObsPy: samples, sample interval, first-sample time, IDs, coordinates, elevations, dead-trace codes | M1 |
| | `io/geometry.py` | Profile coordinate, receiver ordering, split-spread branches, signed Δu and Δz, validity mask | M1 |
| | `io/picks.py` | Read reference first-break files; write picks in the V5 §15 format | M4, M8 |
| Preprocessing | `preprocessing/filtering.py`, `trace_qc.py`, `envelope.py` | Band-pass filtering, trace quality control, envelopes | M5 |
| Waveform evidence | `likelihood/single_trace.py` | Single-trace onset likelihood (V5 §5) | M5 |
| | `likelihood/onset_persistence.py` | Normalized evidence, persistence, late-pick penalty (V5 §6) | M6 |
| | `likelihood/signed_slant_stack.py`, `onset_combination.py` | Elevation-aware slant stack and coherence; the unary cost (V5 §6.3, §7) | M7 |
| Kinematics | `kinematics/horizontal_moveout.py`, `arc_length_moveout.py`, `signed_moveout.py` | Predicted travel-time increments (V5 §4) | M1 |
| | `kinematics/vertical_slowness.py` | $\hat p_z$ models C1 and C2 (C3 only if needed) | M3 |
| | `kinematics/analytic.py` | Closed-form reference times for validation only ([kinematics.md](../research/kinematics.md)) | M1 |
| Inference | `inference/state_space.py`, `transitions.py`, `gap_bridging.py`, `viterbi.py`, `backtracking.py` | Generic minimum-cost DP over $(t,p_x)$ states with banded Huber transitions (V5 §8–§10) | M8 |
| Picking | `picking/first_break.py`, `pick_validation.py` | Run the pipeline on a gather; apply the output rules, such as NULL for dead receivers | M8 |
| Assessment | `evaluation/accuracy.py`, `coverage.py`, `shingling.py`, `topography.py`, `sensitivity.py`, `runtime.py` | V5 §14 metrics against reference times | M9 |
| | `benchmarks/sta_lta.py`, `aic.py`, `slant_stack.py` | Baseline pickers (V5 §12); `unet/` later (R-003) | M10 |
| Orchestration | `experiment.py`, `plotting.py` | Config loading, run folders, manifests, figures | M1 |

Experiment scripts in `experiments/<name>/run.py` read a YAML config. They call package
functions, write a run folder under `results/`, and contain no scientific logic of their own.

## Import rules

These rules are enforced by `tests/test_architecture.py`:

1. **Only the orchestration modules** (`experiment`, `plotting`) may import `experiment` or
   `plotting`.
2. **The picker core never sees the answers.** The core is `io`, `preprocessing`, `likelihood`,
   `kinematics`, `inference` and `picking`. It never imports `evaluation`, `benchmarks` or
   `kinematics.analytic`.
3. **`inference` is generic.** It imports only NumPy, SciPy (and Numba, if profiling justifies
   it) and itself, so it can be tested against brute force on plain arrays.

Scientific functions take arrays and small dataclasses and return the same. They never read
config files, environment variables or global state.

## Data flow

```text
SEG-Y file ──► io.segy_reader ──► ShotGather
                                    │
                                    ▼
                          io.geometry: order, branches, Δu, Δz, validity
                                    │
                                    ▼
             preprocessing: filtering, trace QC (dead mask), envelope
                                    │
                                    ▼
   likelihood: onset L_j(t) ─► persistence / late-pick penalty ─┐
               slant stack + coherence C_j(t, p_x) ◄── kinematics (p̂_z model)
                                    │                            │
                                    ▼                            ▼
                         unary cost U_j(t, p_x)          transition cost Ψ
                                    └──────────┬─────────────────┘
                                               ▼
                    inference: banded Viterbi per branch, Option A gap bridging
                                               │
                                               ▼
               picking: first-break time or NULL per receiver ──► io.picks (V5 §15 CSV)
                                               │
                                               ▼
        evaluation (separate): picks vs reference first-break files ──► metrics
```

## Key interfaces (planned; fixed during M1)

| Object | Contents |
|---|---|
| `ShotGather` | `data[n_traces, n_samples]`; `dt_s`; `t_first_s` (time of the first sample after the source origin, may be negative); `shot_id`; `receiver_id[n]`; source X, Y, elevation; receiver X, Y, elevation arrays; `valid[n]` |
| `Branch` | Indices of one side of the spread in outward order, with `u`, `du`, `dz` per receiver |
| `Picks` | `pick_time_s[n]` (NaN means NULL) and `validity[n]`, written as the V5 §15 table ([conventions.md](conventions.md)) |
| Reference times | `reference_time_s[n]` (NaN where no reference exists), joined to traces by `shot_id` and `receiver_id` |
