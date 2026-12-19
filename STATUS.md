# Project Status

**Updated:** 2026-12-19 · **Active milestone:** M6, First-arrival preference (next task: the M6
design)

This is the only file that records milestone progress and what has been validated. The
milestones and phases follow Research Plan V5 §17, as changed by [R-002](docs/decisions/R-002-no-eikonal-no-synthetic-generation.md) (no eikonal
simulation, no synthetic waveform generation) and
[R-003](docs/decisions/R-003-unet-benchmark-deferred.md) (U-Net later).

## Rules for updating this file

These rules apply to anyone who updates this file, AI agents included. Make the update in the
same commit as the work it describes.

1. After every task that changes a milestone, a decision or the evidence, update:
   - the snapshot;
   - the affected milestone block;
   - the **Updated** date.

   Whenever a milestone changes status, also add a row to the status history.
2. Status values are:
   - **Not started**;
   - **In progress**;
   - **Blocked**: name the blocker and what would unblock it;
   - **Completed**;
   - **Dropped**: link the decision record.
3. Code that exists and tests that pass do not by themselves meet a scientific acceptance
   criterion. Only documented evidence does.
4. Evidence must be a tracked file, cited together with the commit:
   - a section of an experiment report in `docs/experiments/`;
   - promoted run evidence (config, manifest, metrics);
   - or a named test.

   A path under `results/` is not evidence on its own, because `results/` is not in git.
5. An agent never sets **Completed**. When every criterion links to evidence, it writes
   "In progress: criteria met, awaiting review". The owner approves in chat, and the approval
   date goes into the status history.
6. New open questions go under *Pending decisions*. Once a question is decided:
   - write a record in `docs/decisions/`;
   - move the question to the *Decision–evidence map* with a link to that record.
7. Results are never edited after the fact. A superseded run is marked as superseded and linked
   to the run that replaces it.

## Snapshot

- **Done:**
  - project scaffold (layout, uv environment, documentation, decision records, import-rule
    tests). This is not a milestone;
  - M1, Geometry validation: completed, approved by the owner on 2026-12-19
    ([report](docs/experiments/geometry_validation/README.md#results));
  - M3, Vertical-slowness model selection: completed, approved by the owner on 2026-12-19
    ([R-006](docs/decisions/R-006-vertical-slowness-model-c3b.md): C3b);
  - M4, Dataset preparation: completed, approved by the owner on 2026-12-19
    ([dataset_check results](docs/experiments/dataset_check/README.md#results); three development gathers catalogued);
  - M5, Single-trace onset detection: completed, approved by the owner on 2026-12-19
    ([single_trace_onset results](docs/experiments/single_trace_onset/README.md#results-of-deviation-1); $\Lambda$ one-sided under R-009).
- **M3 in brief:** the first `crossover` run ([report](docs/experiments/crossover/README.md#results)) selected no model. The owner
  then decided [amendment 1](docs/experiments/crossover/README.md#amendment-1-candidate-c3b-and-robustness-on-direct-pairs) ([R-004](docs/decisions/R-004-crossover-amendment-c3b.md)): candidate C3b, which averages C2b's
  $\hat p_z$ over each pair (V5 §4.4, Model C3), and robustness judged on direct pairs. Its
  promoted run `20261219-114858-amendment1` ([results](docs/experiments/crossover/README.md#results-of-amendment-1)) selects C3b under the amended
  rule. The owner then decided [amendment 2](docs/experiments/crossover/README.md#amendment-2-non-flat-provided-gathers) ([R-005](docs/decisions/R-005-crossover-amendment-non-flat-reference.md)): the non-flat
  gather `topo_dip_undulating`, scored with the reference travel-time gradient and path kinds.
  A first run skipped the gather's all-direct right branch, so the owner decided
  [deviation 1](docs/experiments/crossover/README.md#deviation-1-from-amendment-2): such a branch is scored with $\hat v_1$ alone. Its promoted run
  `20261219-131728-amendment2` ([results](docs/experiments/crossover/README.md#results-of-amendment-2)) shows C3b fitting every direct and refracted
  regime of both branches. The owner accepted
  [R-006](docs/decisions/R-006-vertical-slowness-model-c3b.md): the vertical-slowness model is C3b.
- **Decided for accuracy scoring** ([R-007](docs/decisions/R-007-reference-instant-minimum-phase.md), Q-004): picks are scored against the
  kinematic `first_break_ms`, on gathers made with a minimum-phase wavelet. Forward-modelling-seismic
  made a minimum-phase version of `topo_dip_undulating`, which M4 catalogued.
- **M4 in brief:** the owner approved the [`dataset_check` design](docs/experiments/dataset_check/README.md),
  and with it [R-008](docs/decisions/R-008-dataset-splits.md): every gather on hand is in the development split, and gathers of
  one model share a split. Its promoted run `20261219-133739-baseline`
  ([results](docs/experiments/dataset_check/README.md#results)) checks the three catalogued gathers: every hash matches, every
  gather reads, and every reference file joins without a mismatch. Every M4 criterion now links
  to evidence.
- **Now:** M6, First-arrival preference: not started. Its next task is a design for the owner's
  approval.
- **M5 in brief:** the first picker, scored against the reference files.
  - The first run (`20261219-135024-baseline`) missed near the shot, because its likelihood
    also scored a fall in variance. On the owner's request ("correct it"), $\Lambda$ now allows
    only a rise ([R-009](docs/decisions/R-009-one-sided-onset-likelihood.md)).
  - The rerun, [`20261219-140034-deviation1`](docs/experiments/single_trace_onset/README.md#results-of-deviation-1)
    (commit `8684fb2`), is M5's record:
    - within 45 m of the shot, no minimum-phase trace is now picked more than 50 ms off;
    - QC flags exactly the muted traces;
    - on the clean gathers the MAE is 11.48 and 12.92 ms without a filter, and 4.60 and 5.43 ms
      with the band-pass;
    - under noise, beyond 300 m from the shot, weak first arrivals are still missed. That is
      M6's task.
  - On the owner's request, FilterPicker (Lomax et al. 2012) is scored beside $\Lambda$ as
    [amendment 1](docs/experiments/single_trace_onset/README.md#amendment-1-filterpicker)
    ([R-010](docs/decisions/R-010-filterpicker-comparison.md), with the PyPI package under
    [S-006](docs/decisions/S-006-filterpicker-dependency.md)). Run `20261219-141057-amendment1`
    (commit `44188d4`), with untuned settings:
    - on the clean gathers it picks every trace 347 to 355 ms early (median), on a faint linear
      event ahead of the arrival;
    - on the noisy copies it picks at most 2 traces of 201.
  - On the owner's request, [`filter_picker_tuning`](docs/experiments/filter_picker_tuning/README.md)
    tunes its settings on the development gathers ([R-011](docs/decisions/R-011-filterpicker-tuning.md)).
    Run `20261219-141845-baseline` (commit `c327ad7`) chose long-term window 0.07 s, `t_up_s`
    0.04 s and thresholds 5 and 3. With them, 0 to 10 % of each gather's traces are picked
    within 5 ms.
  - `single_trace_onset` [amendment 2](docs/experiments/single_trace_onset/README.md#results-of-amendment-2),
    run `20261219-143830-amendment2` (commit `89df0e4`), uses the tuned settings:
    - on 7 of the 8 noisy gathers, tuned FilterPicker puts slightly more picks within 5 ms than
      $\Lambda$ (at most 0.100), but with a larger MAE on all 8;
    - on the clean gathers it is still about 350 ms early;
    - $\Lambda$ stays the onset evidence (R-010).
- **Data on hand (local, not committed):**
  - `data/synthetic/flat_two_layer_minimum_phase/`, a flat forward-modelling gather with
    closed-form reference first breaks;
  - `data/synthetic/topo_dip_undulating/`, a non-flat one with reference first breaks from the
    forward-modelling Phase 11 solver, with the slowness and path columns of its format 2
    (commit `800814c`);
  - `data/synthetic/topo_dip_undulating_minimum_phase/`, the same model with a minimum-phase
    wavelet (R-007), from forward-modelling run `topo_dip_undulating_minimum_phase-20261219-132758`;
  - ten processed copies of the two minimum-phase gathers, from forward-modelling-seismic's
    export: noise at 20, 10, 5 and 0 dB, and one with eight dead channels, for each gather.

  All 13 are registered in [`data/catalog.yaml`](data/catalog.yaml), with their hashes, and
  `dataset_check` run `20261219-135023-baseline` checks them.
- **Blocked:** accuracy metrics on real gathers wait for reference first-break files (Q-002).

## Milestones

| ID | Phase | Milestone | Status | Evidence | Updated |
|---|---|---|---|---|---|
| M1 | 1 Establish the physics | Geometry validation | Completed | [Report](docs/experiments/geometry_validation/README.md#results); tests (M1 block) | 2026-12-19 |
| M2 | 1 Establish the physics | Eikonal simulation | Dropped ([R-002](docs/decisions/R-002-no-eikonal-no-synthetic-generation.md)) | — | 2026-12-19 |
| M3 | 1 Establish the physics | Vertical-slowness model selection (C1/C2/C3) | Completed | [crossover report](docs/experiments/crossover/README.md#results); [R-006](docs/decisions/R-006-vertical-slowness-model-c3b.md) | 2026-12-19 |
| M4 | 2 Develop the picker | Dataset preparation | Completed | [dataset_check results](docs/experiments/dataset_check/README.md#results) | 2026-12-19 |
| M5 | 2 Develop the picker | Single-trace onset detection | Completed | [single_trace_onset results](docs/experiments/single_trace_onset/README.md#results-of-deviation-1); [R-009](docs/decisions/R-009-one-sided-onset-likelihood.md) | 2026-12-19 |
| M6 | 2 Develop the picker | First-arrival preference | Not started | — | 2026-12-19 |
| M7 | 2 Develop the picker | Elevation-aware slant stack | Not started | — | 2026-12-19 |
| M8 | 2 Develop the picker | Kinematic DP and gap bridging | Not started | — | 2026-12-19 |
| M9 | 3 Establish research validity | Performance and parameter sensitivity | Not started | — | 2026-12-19 |
| M10 | 3 Establish research validity | Benchmarking | Not started | — | 2026-12-19 |
| M11 | 3 Establish research validity | Real seismic validation | Not started | — | 2026-12-19 |
| M12 | 3 Establish research validity | Scientific analysis and publication | Not started | — | 2026-12-19 |

## Milestone details

### M1: Geometry validation

- **Status:** Completed. The owner approved it in chat on 2026-12-19.
- **Objective:** read provided SEG-Y shot gathers with their actual geometry, and verify the
  horizontal, arc-length and signed moveout formulations against closed-form travel times
  (V5 §3, §4.1, §17 M1).
- **Deliverables:**
  - `io/segy_reader.py`, `io/geometry.py`;
  - `kinematics/horizontal_moveout.py`, `arc_length_moveout.py`, `signed_moveout.py` and
    `analytic.py`;
  - `experiment.py` (configs, run folders, manifests) and `plotting.py`;
  - `evaluation/moveout_comparison.py`: the comparison itself, and the check on a provided gather;
  - `io/picks.py`: the reference-file reader, brought forward from M4 for that check;
  - the `geometry_validation` experiment and its report.
- **Acceptance criteria:**
  - [x] The reader returns:
    - the samples and the sample interval;
    - the time of the first sample relative to the source (negative delays included);
    - source and receiver X, Y and elevation, with the header scalars applied;
    - the shot and receiver IDs and the dead-trace mask.

    Unit tests on SEG-Y files written in a temporary folder pass. Evidence:
    `tests/test_segy_reader.py` (commit `e8265f0`).
  - [x] On a provided gather with known acquisition, the geometry read back matches it. For
    example, the forward-modelling `flat_two_layer` gather has 201 receivers 10 m apart and the
    source at x = 200 m. Evidence, on `data/synthetic/flat_two_layer_minimum_phase/`: the data
    tests `test_provided_gather_geometry` (`tests/test_segy_reader.py`) and
    `test_provided_gather_branches` (`tests/test_geometry.py`).
    `test_provided_reference_times_match_the_closed_form` (`tests/test_analytic.py`) also matches
    its reference times (commit `e8265f0`). The evidence run repeats both checks.
  - [x] Geometry tests pass for split spread, end-on spread, irregular spacing, dead receivers
    kept in place, and sloping surfaces. They cover ordering, branches, and signed Δu and Δz.
    Evidence: `tests/test_geometry.py` (commit `e8265f0`).
  - [x] The report carries out the comparison designed in
    [kinematics.md §3](docs/research/kinematics.md#3-milestone-1-comparison-design): each
    formulation's predicted increments against the exact closed-form increments. Evidence:
    [the report's results](docs/experiments/geometry_validation/README.md#results), from run
    [`20261219-111619-baseline`](docs/experiments/geometry_validation/evidence/20261219-111619-baseline/)
    (commit `e8265f0`, clean tree).
- **Experiments and docs:** [geometry_validation](docs/experiments/geometry_validation/README.md) (design approved 2026-12-19;
  reported); [docs/research/kinematics.md](docs/research/kinematics.md).
- **Evidence:** the named tests above, and the promoted run. The moveout and closed-form code is
  also tested in `tests/test_moveout.py`, `tests/test_analytic.py` and
  `tests/test_moveout_comparison.py`.
- **Outstanding issues:** SEG-Y files holding several shots (Q-003); receivers at the shot
  (Q-006).

### M2: Eikonal simulation

- **Status:** Dropped. There is no eikonal solver in this repository
  ([R-002](docs/decisions/R-002-no-eikonal-no-synthetic-generation.md)).

### M3: Vertical-slowness model selection (C1/C2/C3)

- **Status:** Completed. The owner approved it in chat on 2026-12-19.
- **Objective:** find the simplest vertical-slowness model that predicts first-arrival increments
  across direct and refracted arrivals. Start with C1, then C2; use C3 only if both fail. This
  replaces V5's eikonal gradient analysis (R-002).
- **Deliverables:** `kinematics/vertical_slowness.py`; the `crossover` experiment (kinematic
  part); a research decision record that selects the model. The experiment's comparison is in
  `evaluation/vertical_slowness_comparison.py`.
- **Acceptance criteria:**
  - [x] The way $\hat p_z$ is obtained without an eikonal solver is decided and recorded (Q-001).
    Evidence: [R-006](docs/decisions/R-006-vertical-slowness-model-c3b.md), accepted by the owner on 2026-12-19: C3b, with its
    parameters estimated from the branch's $p_x$.
  - [x] Analytic cases: the M1 comparison reports C1 and C2 residuals per regime, with the
    crossover marked. Evidence: [geometry_validation results](docs/experiments/geometry_validation/README.md#results), run
    `20261219-111619-baseline` (commit `e8265f0`). There, C1 is the best constant and C2 uses the
    true regime values; `crossover` repeats this with estimated values.
  - [x] Provided gathers with reference times: the residual between predicted and reference
    increments is reported for C1 and C2, per branch. The only such gather is flat, where every
    model predicts the same increments; a meaningful test needs non-flat gathers (Q-002).
    Progress: reported for that gather's right branch ([provided gather](docs/experiments/crossover/README.md#provided-gather));
    its left branch cannot be assessed. [Amendment 2](docs/experiments/crossover/README.md#amendment-2-non-flat-provided-gathers) ([R-005](docs/decisions/R-005-crossover-amendment-non-flat-reference.md)) adds the
    non-flat `topo_dip_undulating`, with [deviation 1](docs/experiments/crossover/README.md#deviation-1-from-amendment-2). Evidence: reported per branch
    and regime ([results of amendment 2](docs/experiments/crossover/README.md#results-of-amendment-2), run [`20261219-131728-amendment2`](docs/experiments/crossover/evidence/20261219-131728-amendment2/), commit
    `d2aa293`). Real gathers still have no reference times (Q-002).
  - [x] The V5 §4.4 decision rule is applied, including "highly irregular gradient → reassess the
    local linear formulation". C3 is evaluated only if C1 and C2 fail. Evidence: applied to C1,
    C2a and C2b ([decision rule](docs/experiments/crossover/README.md#the-decision-rule)); none passes. The owner then added the
    C3 candidate C3b and judged robustness on direct pairs ([R-004](docs/decisions/R-004-crossover-amendment-c3b.md)). The
    amended rule selects C3b ([results of amendment 1](docs/experiments/crossover/README.md#results-of-amendment-1), run
    [`20261219-114858-amendment1`](docs/experiments/crossover/evidence/20261219-114858-amendment1/), commit `f026da1`).
  - [x] The selected model is recorded as an R- decision, with links to the evidence. Evidence:
    [R-006](docs/decisions/R-006-vertical-slowness-model-c3b.md), which links the three promoted `crossover` runs and the
    [geometry_validation results](docs/experiments/geometry_validation/README.md#which-formulation-fits).
- **Experiments and docs:** [crossover](docs/experiments/crossover/README.md) (design approved 2026-12-19; reported;
  [amendment 1](docs/experiments/crossover/README.md#amendment-1-candidate-c3b-and-robustness-on-direct-pairs) decided 2026-12-19, reported;
  [amendment 2](docs/experiments/crossover/README.md#amendment-2-non-flat-provided-gathers) decided 2026-12-19, with [deviation 1](docs/experiments/crossover/README.md#deviation-1-from-amendment-2), reported);
  [kinematics.md §5](docs/research/kinematics.md#5-obtaining-the-vertical-slowness-without-an-eikonal-solver-options-for-q-001)
  (the Q-001 options).
- **Evidence:** the analytic criterion above, and runs
  [`20261219-113729-baseline`](docs/experiments/crossover/evidence/20261219-113729-baseline/) (commit `5545efe`) and
  [`20261219-114858-amendment1`](docs/experiments/crossover/evidence/20261219-114858-amendment1/) (commit `f026da1`) and
  [`20261219-131728-amendment2`](docs/experiments/crossover/evidence/20261219-131728-amendment2/) (commit `d2aa293`), all from a clean tree. The code is tested in
  `tests/test_vertical_slowness.py` and `tests/test_vertical_slowness_comparison.py`.
- **Outstanding issues:**
  - On the flat gather, only the right branch can be assessed: the left branch ends 190 m from
    the shot, before the head wave arrives first.
  - The estimate rule of kinematics.md §5.2 has no minimum slowness contrast between $1/v_1$
    and $1/v_2$. With the reference $p_x$ it found no refraction on the all-direct right branch
    of `topo_dip_undulating`, correctly ([results of amendment 2](docs/experiments/crossover/README.md#results-of-amendment-2)). The false crossover
    seen earlier came from taking $p_x$ as the slope of the times. How the picker estimates its
    parameters is decided in M7 or M8.
  - Arrivals along the surface are a limit of the straight-ray models; steeper relief with such
    arrivals is untested ([limitations.md](docs/research/limitations.md)).

### M4: Dataset preparation

- **Status:** Completed. The owner approved it in chat on 2026-12-19.
- **Objective:** register the provided SEG-Y gathers, so that every experiment states exactly
  which data it used. This replaces synthetic waveform generation (R-002).
- **Deliverables:**
  - `data/catalog.yaml`, metadata only, committed. It lists each gather with its scenario, its
    reference file, its split and the SHA-256 hash of the file;
  - `io/picks.py`: the reference-file reader exists since M1; M4 adds the join to a gather's
    traces and the mismatch report.
- **Acceptance criteria:**
  - [x] Every catalogued gather reads through `io/segy_reader.py`, and its hash is recorded.
    Evidence: [dataset_check results](docs/experiments/dataset_check/README.md#results), run [`20261219-133739-baseline`](docs/experiments/dataset_check/evidence/20261219-133739-baseline/)
    (commit `51b7726`): 3 of 3 gathers read, and both hashes of each match the catalogue.
  - [x] Reference files in the [data/README.md](data/README.md) format are read and joined to
    traces by `shot_id` and `receiver_id`. Mismatches are reported. Evidence: `join_reference`
    (`io/picks.py`), tested in `tests/test_picks.py` for each kind of mismatch; the same run
    joins all three reference files with no mismatch (commit `51b7726`).
  - [x] Every gather is assigned to the development, validation or test split (V5 §11.4). Test
    gathers are not used before M9. Evidence: [`data/catalog.yaml`](data/catalog.yaml), validated by
    `tests/test_catalog.py`; every gather is in development ([R-008](docs/decisions/R-008-dataset-splits.md)). The test
    `test_no_experiment_names_a_test_gather_before_m9` guards the rule (commit `51b7726`).
  - [x] Every gather is labelled with its V5 §13.2 surface scenario (flat, slope, undulating,
    ridge and valley) and any degradations (noise, dead receivers). Evidence: the catalogue and
    the same run's per-gather labels: one flat and two undulating gathers, none degraded.
- **Experiments and docs:** [dataset_check](docs/experiments/dataset_check/README.md) (design approved 2026-12-19; reported);
  [R-008](docs/decisions/R-008-dataset-splits.md) (splits).
- **Evidence:** run [`20261219-133739-baseline`](docs/experiments/dataset_check/evidence/20261219-133739-baseline/) (commit `51b7726`, clean tree); the
  tests in `tests/test_picks.py` and `tests/test_catalog.py`.
- **Outstanding issues:**
  - no catalogued gather has noise or dead receivers, which M5 (errors per noise level), M8 and
    the dead-receiver experiment need;
  - validation and test models (Q-007); real gathers (Q-002).

### M5: Single-trace onset detection

- **Status:** Completed. The owner approved it in chat on 2026-12-19, with the rerun under
  [R-009](docs/decisions/R-009-one-sided-onset-likelihood.md) as its record. Amendments 1 and 2
  compare FilterPicker ([R-010](docs/decisions/R-010-filterpicker-comparison.md),
  [R-011](docs/decisions/R-011-filterpicker-tuning.md)); the criteria are about $\Lambda$.
- **Objective:** the Gaussian variance-change onset likelihood $\Lambda_{\text{single},j}(t)$
  (V5 §5), with filtering, envelope and trace QC.
- **Deliverables:** `preprocessing/filtering.py`, `trace_qc.py`; `likelihood/single_trace.py`;
  `evaluation/accuracy.py`, `coverage.py`; `configs/baseline.yaml`. `envelope.py` moved to M7
  ([design](docs/experiments/single_trace_onset/README.md#design-choices-for-the-owner), choice 6).
  `benchmarks/filter_picker.py` is added ahead of M10 for amendment 1 (R-010).
- **Acceptance criteria:**
  - [x] Unit test: on a trace with a known variance change, the likelihood peaks at that change.
    `tests/test_single_trace.py::test_peaks_at_a_known_variance_change`, commit `20c6507`.
  - [x] Trace QC flags dead traces (SEG-Y trace ID 2, all-zero or flat traces), checked against
    known dead traces. `tests/test_trace_qc.py`, and the run's check `qc_matches_known_dead`:
    8 of 8 on each dead-trace copy, none elsewhere (both runs).
  - [x] On provided gathers with reference times, the onset error (MAE, share within 1 and 2
    samples) is reported per scenario and noise level.
    [Results of deviation 1](docs/experiments/single_trace_onset/README.md#results-of-deviation-1).
- **Experiments and docs:** [single_trace_onset](docs/experiments/single_trace_onset/README.md) (design approved 2026-12-19).
- **Evidence:** run [`20261219-140034-deviation1`](docs/experiments/single_trace_onset/evidence/20261219-140034-deviation1/),
  from commit `8684fb2` with a clean tree. It supersedes run `20261219-135024-baseline` (commit
  `20c6507`), the record of the two-sided likelihood.
- **Outstanding issues:**
  - The single-trace picker misses weak first arrivals under noise, beyond about 300 m from the
    shot, and picks later, stronger phases. Preferring the first arrival is M6's task.
  - FilterPicker's settings were tuned on the same gathers its results are reported on
    (R-011). A fair comparison needs validation gathers (Q-007, M10).
  - The clean synthetic gathers carry a faint linear event ahead of `first_break_ms`, which
    would reach the shot before it fires. It is a question for forward-modelling-seismic.

### M6: First-arrival preference

- **Status:** Not started.
- **Objective:** the normalized evidence $L_j$, persistence $G_j$ and cumulative penalty
  $\Phi_{\text{pre},j}$ (V5 §6), tested before they are integrated into the DP.
- **Deliverables:** `likelihood/onset_persistence.py`; `evaluation/shingling.py`; the `shingling`
  experiment.
- **Acceptance criteria:**
  - [ ] The first-arrival identification rate (FAR) and the later-phase rate are reported with
    and without the penalty, on gathers with strong later phases.
  - [ ] The V5 §6.5 stress tests are run as far as the provided data allows: stronger later
    phase, weaker first arrival, pre-arrival noise, impulsive bursts, coherent noise.
  - [ ] If the penalty proves too sensitive, it is compared with an earliest-credible-onset gate.
- **Evidence:** none yet.

### M7: Elevation-aware slant stack

- **Status:** Not started.
- **Objective:** a signed, leave-one-out local slant stack with a normalized coherence score
  (V5 §7).
- **Deliverables:** `likelihood/signed_slant_stack.py`, `likelihood/onset_combination.py`;
  `preprocessing/envelope.py`, moved from M5.
- **Acceptance criteria:**
  - [ ] The time-shift sign is verified with an event of known moveout.
  - [ ] The stack is leave-one-out, and the normalized coherence stays within [0, 1].
  - [ ] Raw-waveform and envelope stacking are compared.
  - [ ] Signed and horizontal-only stacking are compared on sloping and undulating gathers.
- **Evidence:** none yet.

### M8: Kinematic DP and gap bridging

- **Status:** Not started.
- **Objective:** a Viterbi picker over $s_j=(t_j,p_{x,j})$ with Huber transition costs,
  crossover handling and gap bridging (V5 §8–§10).
- **Deliverables:** `inference/` (state space, transitions, gap bridging, Viterbi,
  backtracking); `picking/` (first break, pick validation); writing picks in `io/picks.py`;
  `evaluation/runtime.py`.
- **Acceptance criteria:**
  - [ ] Viterbi equals the brute-force minimum on small problems.
  - [ ] Transitions are banded. Runtime and memory are measured; Numba is added only where
    profiling shows a need.
  - [ ] Option A gap bridging works as V5 §9 specifies:
    - dead receivers stay in the lattice with a neutral unary cost;
    - their output is NULL;
    - gaps longer than the maximum bridge length are flagged.
  - [ ] Behaviour across the crossover is shown on gathers with a direct-to-refracted transition.
  - [ ] The output file follows V5 §15 ([conventions](docs/architecture/conventions.md)).
- **Evidence:** none yet.

### M9: Performance and parameter sensitivity

- **Status:** Not started.
- **Objective:** measure performance per scenario and parameter stability, then freeze the
  configuration (V5 §11, §13, §14).
- **Deliverables:**
  - `evaluation/topography.py`, `sensitivity.py`;
  - the experiments `flat_topography`, `uniform_slope`, `undulating_topography`, `crossover`,
    `shingling`, `dead_receivers` and `parameter_sensitivity`;
  - a frozen configuration.
- **Acceptance criteria:**
  - [ ] V5 §14 metrics are reported per scenario on the validation gathers.
  - [ ] Each important parameter is swept from 0.5 to 1.5 times its baseline value. A small
    factorial or Latin hypercube design covers interactions.
  - [ ] Parameters are selected on development and validation gathers only, then frozen (file
    and hash recorded). Test gathers are evaluated once, with the frozen configuration.
  - [ ] The dead-receiver experiment (V5 §13.5) is run by masking traces of provided gathers.
- **Evidence:** none yet.

### M10: Benchmarking

- **Status:** Not started.
- **Objective:** compare with conventional methods and run ablations on the same gathers and
  metrics (V5 §12).
- **Deliverables:** `benchmarks/sta_lta.py`, `aic.py`, `slant_stack.py`; the `benchmarking`
  experiment.
- **Acceptance criteria:**
  - [ ] STA/LTA, AIC and slant-stack-only are run on the same gathers and metrics as the picker.
  - [ ] Ablations are run on the same gathers and metrics: single-trace onset, horizontal-only
    stack, signed stack, full DP, and arc-length moveout.
  - [ ] The 2D U-Net is deferred ([R-003](docs/decisions/R-003-unet-benchmark-deferred.md)).
- **Evidence:** none yet.

### M11: Real seismic validation

- **Status:** Not started. Needs real gathers and manually verified picks.
- **Objective:** apply the frozen configuration to field data, with no tuning per gather
  (V5 §11.4).
- **Deliverables:** the `real_data` experiment.
- **Acceptance criteria:**
  - [ ] Picks are compared with manually verified first breaks.
  - [ ] Real data and figures stay local; only metrics are committed
    ([S-003](docs/decisions/S-003-data-figure-evidence-policy.md)).
- **Evidence:** none yet.

### M12: Scientific analysis and publication

- **Status:** Not started.
- **Acceptance criteria:**
  - [ ] Limitations, ablations, runtime and generalization are analysed.
  - [ ] Every claim in the manuscript traces back to an entry in the decision–evidence map.
- **Evidence:** none yet.

## Pending decisions

| ID | Question | Blocks | Resolved by |
|---|---|---|---|
| Q-002 | Reference first-break files for the provided gathers ([format](data/README.md#reference-first-break-times)). Synthetic gathers: forward-modelling-seismic writes `<gather>.firstbreaks.csv`, with closed-form times on flat models (its D-016) and its Phase 11 travel-time solver on non-flat ones, now with the slowness and path columns of its format 2 (commit `800814c`). The minimum-phase version of `topo_dip_undulating` was delivered ([R-007](docs/decisions/R-007-reference-instant-minimum-phase.md)). Real gathers: no source yet. | Accuracy metrics on real gathers in M5–M11 | The owner (real gathers) |
| Q-003 | SEG-Y files with several shots: group traces by field record number | Real data (M11) | The owner, once the real-data format is known |
| Q-005 | How the V5 §9.4 gap-dependent tolerances apply under Option A, where every transition links adjacent receivers | M8 | M8 design |
| Q-006 | Which branch a receiver at zero horizontal offset from the shot belongs to. For now it belongs to neither (`io/geometry.py`, `at_source`). The provided flat gather has one (receiver 21). Proposal: it starts both branches as their first receiver, and M8 decides how its two picks are merged. | M8 | M8 design |
| Q-007 | Validation and test gathers: models of their own, with different velocity contrasts, topographies and receiver spacings ([R-008](docs/decisions/R-008-dataset-splits.md)) | M9 | forward-modelling-seismic, on the owner's request |

## Decision–evidence map

| Decision | Type | Evidence | Date |
|---|---|---|---|
| [R-001](docs/decisions/R-001-research-scope-v5.md) Research scope follows V5 | Research | [Research Plan V5](docs/research/research-plan-v5.md) | 2026-12-19 |
| [R-002](docs/decisions/R-002-no-eikonal-no-synthetic-generation.md) No eikonal, no synthetic generation | Research | Owner decision | 2026-12-19 |
| [R-003](docs/decisions/R-003-unet-benchmark-deferred.md) U-Net later | Research | Owner decision | 2026-12-19 |
| [S-001](docs/decisions/S-001-environment.md) to [S-005](docs/decisions/S-005-git-workflow.md) | Software | Owner decisions and approval of the project plan (each record's Evidence section) | 2026-12-19 |
| [R-004](docs/decisions/R-004-crossover-amendment-c3b.md) crossover amendment 1: candidate C3b, robustness on direct pairs | Research | Owner decision; [results of amendment 1](docs/experiments/crossover/README.md#results-of-amendment-1), run [`20261219-114858-amendment1`](docs/experiments/crossover/evidence/20261219-114858-amendment1/) | 2026-12-19 |
| [R-005](docs/decisions/R-005-crossover-amendment-non-flat-reference.md) crossover amendment 2: non-flat gathers, reference slowness | Research | Owner decision; [results of amendment 2](docs/experiments/crossover/README.md#results-of-amendment-2), run [`20261219-131728-amendment2`](docs/experiments/crossover/evidence/20261219-131728-amendment2/) | 2026-12-19 |
| [R-006](docs/decisions/R-006-vertical-slowness-model-c3b.md) The vertical-slowness model is C3b (Q-001) | Research | The three promoted `crossover` runs ([report](docs/experiments/crossover/README.md)) | 2026-12-19 |
| [R-007](docs/decisions/R-007-reference-instant-minimum-phase.md) Picks are scored against the kinematic time, on minimum-phase gathers (Q-004) | Research | Owner decision; the lags measured in forward-modelling-seismic's D-016 and Q-009 | 2026-12-19 |
| [R-008](docs/decisions/R-008-dataset-splits.md) Every gather on hand is for development; one model, one split | Research | Owner decision ([dataset_check design](docs/experiments/dataset_check/README.md)) | 2026-12-19 |
| [R-009](docs/decisions/R-009-one-sided-onset-likelihood.md) The single-trace onset likelihood allows only a rise in variance (Q-008) | Research | Owner request ("correct it"); run [`20261219-135024-baseline`](docs/experiments/single_trace_onset/evidence/20261219-135024-baseline/) and its [results](docs/experiments/single_trace_onset/README.md#results) | 2026-12-19 |
| [R-010](docs/decisions/R-010-filterpicker-comparison.md) FilterPicker is scored beside the onset likelihood in M5 | Research | Owner decision in chat | 2026-12-19 |
| [R-011](docs/decisions/R-011-filterpicker-tuning.md) FilterPicker's settings are tuned on development gathers by hits | Research | Owner decision in chat | 2026-12-19 |
| [S-006](docs/decisions/S-006-filterpicker-dependency.md) Dependency on the PyPI package `filterpicker` | Software | Owner decision in chat; `tests/test_filter_picker.py` | 2026-12-19 |

## Status history

| Date | Milestone | Change | Evidence |
|---|---|---|---|
| 2026-12-19 | M2 | Not started → Dropped | [R-002](docs/decisions/R-002-no-eikonal-no-synthetic-generation.md) |
| 2026-12-19 | M3 | Redefined: eikonal gradient analysis → vertical-slowness model selection without an eikonal solver | R-002 |
| 2026-12-19 | M4 | Redefined: synthetic waveform generation → dataset preparation | R-002 |
| 2026-12-19 | M1 | Not started → In progress | Commit `e8265f0`; tests named in the M1 block |
| 2026-12-19 | M1 | In progress → In progress: criteria met, awaiting review | [Report](docs/experiments/geometry_validation/README.md#results), run `20261219-111619-baseline` |
| 2026-12-19 | M1 | In progress → Completed: approved by the owner in chat ("Approve M1") | [Report](docs/experiments/geometry_validation/README.md#results), commit `295ca26` |
| 2026-12-19 | M3 | Not started → In progress | Q-001 options and the `crossover` design (this update) |
| 2026-12-19 | M3 | In progress → In progress: criteria met, awaiting review | [R-006](docs/decisions/R-006-vertical-slowness-model-c3b.md); run `20261219-131728-amendment2` (commit `d2aa293`) |
| 2026-12-19 | M3 | In progress → Completed: approved by the owner in chat ("Approve M3") | [R-006](docs/decisions/R-006-vertical-slowness-model-c3b.md); [crossover report](docs/experiments/crossover/README.md#results-of-amendment-2) |
| 2026-12-19 | M4 | Not started → In progress | The [`dataset_check` design](docs/experiments/dataset_check/README.md) (this update) |
| 2026-12-19 | M4 | In progress → In progress: criteria met, awaiting review | [dataset_check results](docs/experiments/dataset_check/README.md#results), run `20261219-133739-baseline` (commit `51b7726`) |
| 2026-12-19 | M4 | In progress → Completed: approved by the owner in chat ("Approve M4") | [dataset_check results](docs/experiments/dataset_check/README.md#results), commit `51b7726` |
| 2026-12-19 | M5 | Not started → In progress | The [`single_trace_onset` design](docs/experiments/single_trace_onset/README.md) (this update) |
| 2026-12-19 | M5 | In progress → In progress: criteria met, awaiting review | [single_trace_onset results](docs/experiments/single_trace_onset/README.md#results), run `20261219-135024-baseline` (commit `20c6507`) |
| 2026-12-19 | M5 | Evidence replaced, still awaiting review: rerun under R-009 | [Results of deviation 1](docs/experiments/single_trace_onset/README.md#results-of-deviation-1), run `20261219-140034-deviation1` (commit `8684fb2`) |
| 2026-12-19 | M5 | In progress → Completed: approved by the owner in chat ("Approve M5") | [Results of deviation 1](docs/experiments/single_trace_onset/README.md#results-of-deviation-1), commit `8684fb2`; FilterPicker in [amendment 2](docs/experiments/single_trace_onset/README.md#results-of-amendment-2) |
