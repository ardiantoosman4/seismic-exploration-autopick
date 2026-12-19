# crossover

**Milestone:** M3 (kinematic part; the picking part follows in M8) · **Status:** Reported,
with [amendment 1](#amendment-1-candidate-c3b-and-robustness-on-direct-pairs);
[amendment 2](#amendment-2-non-flat-provided-gathers) and its
[deviation 1](#deviation-1-from-amendment-2) ·
**Design approved by owner:** 2026-12-19, with C1, C2a and C2b as candidates and C3e held back

## Objective

Choose how $\hat p_z$ is obtained (Q-001), and which vertical-slowness model (V5 §4.4: C1, C2 or
C3) predicts first-arrival increments across direct and refracted arrivals.

Unlike M1, the $\hat p_z$ values here are **estimated from each branch's own kinematics**
([kinematics.md §5](../../research/kinematics.md#5-obtaining-the-vertical-slowness-without-an-eikonal-solver-options-for-q-001)),
not taken from the true model. This follows V5 §13.3. How the picker itself obtains $p_x$ for
those estimates is decided later (M7 or M8).

## Hypothesis

These follow from kinematics.md §5. They are to be tested:

1. With exact parameters, C2b fits nearly as often as the signed formulation with exact $p_z$ in
   M1. It uses the value at receiver $j$, $\hat p_z(u_j)$ as V5 §4.4 defines C2, where M1 used the
   mean over the pair.
2. C2a fails direct-wave pairs on undulating ground, as in M1.
3. C1 fails direct-wave pairs wherever the direct part of the branch has relief.
4. C2b with estimated parameters, and with parameters off by ±5 % ($v_1$, $v_2$) or by two
   receiver intervals ($u_c$), still fits on the smooth surfaces (A, B1, B2, D).

## Inputs

- **Analytic scenarios:** the 72 scenarios of `geometry_validation` (6 surfaces × the baseline and
  5 variations × 2 source positions), with the same definitions. The config repeats them, so
  this experiment does not depend on another experiment's config.
- **Provided gather:** `data/synthetic/flat_two_layer_minimum_phase/` with its reference times
  (not in git). Its surface is flat, so $\Delta z=0$ and every model predicts the same
  increments. It is a consistency check of the data path only. Non-flat gathers with reference
  times wait for Q-002.
- **Config:** [`experiments/crossover/config.yaml`](../../../experiments/crossover/config.yaml).
  `tests/test_experiment.py` checks that its scenarios equal those of `geometry_validation`.

**Code:** `kinematics/vertical_slowness.py` (the models and the estimates of kinematics.md §5.2),
`evaluation/vertical_slowness_comparison.py` (this design), and
[`experiments/crossover/run.py`](../../../experiments/crossover/run.py).

## Method

For each scenario and branch:

1. **Exact first arrivals and increments**, as in M1 (`kinematics.analytic`). Pairs whose ray
   leaves the top layer are excluded, as in M1.
2. **Parameters**, in three cases:
   - *exact*: the model's $v_1$ and $v_2$; $u_c$ at the first refracted receiver;
   - *estimated*: by the rules of kinematics.md §5.2, from the branch's closed-form $p_x$;
   - *perturbed*: the estimated values with one change at a time: $v_1$ ×0.95 and ×1.05, $v_2$
     ×0.95 and ×1.05, $u_c$ two receiver intervals nearer and farther.
3. **Predicted increments** $\bar p_x\Delta u_j+\hat p_z\Delta z_j$, with $\bar p_x$ the mean of
   the exact $p_x$ at the two receivers. $\hat p_z$ comes from C1, C2a and C2b. C3e is added only
   if C2b fails (kinematics.md §5.4), and only with the owner's approval.
4. **Residuals and statistics**, as in M1: maximum, 95th percentile and RMS of $|r_j|$ in ms, per
   scenario, branch, regime (direct, refracted, crossover pairs) and model. The module
   `evaluation.moveout_comparison` is reused.
5. **Gradient regularity** for the V5 §4.4 decision rule: for each branch and regime, the range
   and standard deviation of the exact $p_z$, and its number of sign changes.
6. **Provided gather:** residuals between predicted and reference increments, per branch, for
   C1, C2a and C2b. $p_x$ at each receiver is the central difference of the reference times
   (one-sided at the ends of a branch).

## Success criteria

Fixed before the first run.

**Validity of the run.** A failure is a bug, not a result:
- With exact parameters, C2b's $\hat p_z$ equals the exact $p_z$ at receiver $j$ on every usable
  direct pair, and $p_{z,r}$ on every refracted pair, to within 10⁻¹² s/m. The formulas are the
  same as in kinematics.md §2.
- On surface A, C1, C2a and C2b predict identical increments to within 10⁻⁹ ms.
- The parameter estimates on surface A are within 0.1 % of the model's $v_1$ and $v_2$, and
  $\hat u_c$ is within one receiver interval of the first refracted receiver.

**Fit** (unchanged from M1): a model fits a regime of a branch when the 95th percentile of
$|r_j|$ is at most **0.25 ms**. Crossover pairs are reported but not counted: M1 showed that no
formulation fits them, and the transition tolerance of M8 must absorb them.

**A model passes** when, with *estimated* parameters, it fits both the direct and the refracted
regime in at least **95 %** of the branches that have usable pairs of that regime.

**A model is robust** when, under each single perturbation, it still fits in at least **90 %** of
those branches.

**Decision rule** (V5 §4.4, applied in this order):
- Take the first model that passes and is robust, in the order C1, C2a, C2b.
- If none does, report it. The owner then decides whether to evaluate C3e or to reassess the local
  linear formulation. The gradient-regularity measures of step 5 inform that choice.

## Expected outputs

- `metrics.json`:
  - the validity checks;
  - the statistics per scenario, branch, regime, model and parameter case;
  - the parameter estimates and their errors;
  - the gradient-regularity measures;
  - a summary of fits per model and case;
  - the provided-gather residuals.
- Figures, kept in the local run folder: for each baseline scenario, $p_z$ exact and $\hat p_z$
  of each model against signed offset, with the residuals below.

## Results

**Evidence:** run [`20261219-113729-baseline`](evidence/20261219-113729-baseline/), from commit
`5545efe` with a clean working tree (macOS). Every number below is in its `metrics.json` or is
counted from that file's `scenarios`. The run covered the 72 scenarios of `geometry_validation`,
which hold 108 branches. The 12 figures (baseline scenarios) are in the local run folder only.

### Validity of the run

| Check | Result | Limit | Passed |
|---|---|---|---|
| C2b with exact parameters: largest $\lvert\hat p_z-p_z\rvert$ at receiver $j$ of usable direct and refracted pairs | 0 s/m | 10⁻¹² s/m | yes |
| Surface A: largest difference between the models' increments, every case | 0 ms | 10⁻⁹ ms | yes |
| Surface A: largest error of $\hat v_1$; $\hat v_2$; $\hat u_c$ | 0.0084 %; 0 %; 0 intervals | 0.1 %; 0.1 %; 1 interval | yes |

In every branch the refracted receivers form a single run, so one crossover per branch describes
the regimes, as the C2 models assume.

### Parameter estimates

Largest error over the 18 branches of each surface:

| Surface | A | B1 | B2 | C1 | C2 | D |
|---|---|---|---|---|---|---|
| $\hat v_1$ | 0.0084 % | 0.063 % | 0.28 % | < 0.0001 % | 1.36 % | 0.0084 % |
| $\hat v_2$ | 0 | 0 | 0 | 0 | 0 | 0 |
| $\hat u_c$ (receiver intervals) | 0 | 0 | 0 | 0 | 0 | 0 |

$\hat v_1=1/\max p_x$ can only be too high, since $p_x\le 1/v_1$. On C2 the only receivers with an
exact direct arrival lie near the shot, where rays are steep, so the error is largest there.

### Usable pairs

As in `geometry_validation`, pairs whose ray leaves the top layer are excluded: 0 of 5102 pairs on
A, B1 and B2; 1722 on C1; 1929 on C2; 479 on D. Usable direct-wave pairs per branch:

| Surface | A | B1 | B2 | C1 | C2 | D |
|---|---|---|---|---|---|---|
| Usable direct pairs per branch | 46–234 | 41–244 | 33–260 | 3–59 | 1–28 | 27–234 |

### Which model fits

Branches where the 95th percentile of $\lvert r_j\rvert$ is at most 0.25 ms, out of 108 (direct;
refracted), per parameter case (`fit_summary`):

| Parameters | C1 | C2a | C2b |
|---|---|---|---|
| Exact | 51; 108 | 73; 108 | 101; 108 |
| Estimated | 51; 108 | 73; 108 | 101; 108 |
| $v_1$ × 0.95 | 46; 97 | 73; 97 | 101; 97 |
| $v_1$ × 1.05 | 53; 99 | 73; 99 | 93; 99 |
| $v_2$ × 0.95 | 53; 107 | 73; 107 | 101; 107 |
| $v_2$ × 1.05 | 48; 108 | 73; 108 | 101; 108 |
| $u_c$ two intervals nearer | 51; 108 | 71; 108 | 100; 108 |
| $u_c$ two intervals farther | 51; 108 | 73; 108 | 101; 108 |

Crossover pairs, reported but not counted, fit in 13 of 66 branches for every model and case
(12 for C2a with $u_c$ farther).

By surface, with estimated parameters, out of 18 branches (direct; refracted). In brackets, the
fewest under any single perturbation, per regime (`fit_summary_by_surface`):

| Surface | C1 | C2a | C2b |
|---|---|---|---|
| A | 18; 18 (18; 18) | 18; 18 (18; 18) | 18; 18 (18; 18) |
| B1 | 15; 18 (15; 18) | 18; 18 (18; 18) | 18; 18 (18; 18) |
| B2 | 10; 18 (5; 18) | 18; 18 (16; 18) | 18; 18 (17; 18) |
| C1 | 0; 18 (0; 18) | 1; 18 (1; 18) | 18; 18 (18; 18) |
| C2 | 0; 18 (0; 8) | 0; 18 (0; 8) | 11; 18 (3; 8) |
| D | 8; 18 (8; 17) | 18; 18 (18; 17) | 18; 18 (18; 17) |

95th percentile of $\lvert r_j\rvert$ in ms on the baseline with estimated parameters, the larger
over the branches of both source positions:

| Surface | A | B1 | B2 | C1 | C2 | D |
|---|---|---|---|---|---|---|
| Direct, C1 | 0.0006 | 0.108 | 0.280 | 0.777 | 2.970 | 1.984 |
| Direct, C2a | 0.0006 | 0.023 | 0.075 | 0.448 | 2.404 | 0.067 |
| Direct, C2b | 0.0006 | 0.0023 | 0.0065 | 0.063 | 0.473 | 0.0079 |
| Refracted, every model | 0.0000 | 0.0001 | 0.0008 | 0.0000 | 0.020 | 0.0001 |
| Crossover, every model | 1.305 | 0.998 | 1.120 | — | — | 1.305 |

— : no usable crossover pair.

### Where C2b misses

With estimated parameters, C2b misses 7 branches, all direct and all on C2. With exact
parameters it misses the same 7:

| Scenarios (C2) | Branch | Usable direct pairs | p95, estimated (exact) |
|---|---|---|---|
| baseline, $v_2$ 2000, $v_2$ 4000, refractor 200 m; source at 2000 m | left | 3 | 0.473 (0.475) ms |
| 5 m spacing; source at 2000 m | left | 7 | 0.305 (0.304) ms |
| 25 m spacing; both sources | right | 5 | 0.762 (0.762) ms |

Under the perturbations, C2b misses these further branches:

| Perturbation | Direct | Refracted |
|---|---|---|
| $v_1$ × 0.95 | — | 11: 10 on C2; D, 25 m spacing, source at 0 m (0.363 ms) |
| $v_1$ × 1.05 | 8, all right branches on C2 (0.291 ms) | 9: 8 on C2; the same D branch (0.339 ms) |
| $v_2$ × 0.95 | — | 1: C2, 25 m spacing, left (0.397 ms) |
| $v_2$ × 1.05 | — | — |
| $u_c$ two intervals nearer | 1: B2, 25 m spacing, source at 0 m (0.363 ms) | — |
| $u_c$ two intervals farther | — | — |

The refracted misses under $v_1$ are shared by all three models, which use the same $p_{z,r}$ there.

### Gradient regularity

Over the receivers with an exact first arrival, the largest per branch (`gradient_regularity`):

| Surface | A | B1 | B2 | C1 | C2 | D |
|---|---|---|---|---|---|---|
| Direct $p_z$: sign changes | 0 | 1 | 1 | 0 | 1 | 1 |
| Direct $p_z$: range (ms/m) | 0.591 | 0.603 | 0.620 | 0.605 | 0.686 | 0.625 |

The refracted $p_z$ is constant on every branch: range 0, no sign change.

### The decision rule

| Model | Estimated: direct; refracted | Worst perturbation: direct; refracted | Passes (≥ 95 %) | Robust (≥ 90 %) |
|---|---|---|---|---|
| C1 | 47.2 %; 100 % | 42.6 % ($v_1$ × 0.95); 89.8 % ($v_1$ × 0.95) | no | no |
| C2a | 67.6 %; 100 % | 65.7 % ($u_c$ nearer); 89.8 % ($v_1$ × 0.95) | no | no |
| C2b | 93.5 %; 100 % | 86.1 % ($v_1$ × 1.05); 89.8 % ($v_1$ × 0.95) | no | no |

**No model is selected** (`decision_rule.selected` is null).

Without surface C2, counted from `fit_summary_by_surface`: C2b fits 90 of 90 branches in each
regime with estimated parameters, and at least 89 of 90 under every perturbation. C1 fits 51 and
C2a 73 of the 90 direct branches.

### Provided gather

The flat gather has its shot at 200 m and one receiver at the shot (Q-006).

- **Left branch skipped.** Its 20 receivers lie within 190 m of the shot and never see the head
  wave first, so its parameters cannot be estimated.
- **Right branch, 180 receivers.** The estimates are $\hat v_1$ = 1500.04 m/s,
  $\hat v_2$ = 2500.00 m/s and $\hat u_c$ = 1180 m. On surface A, with the same model and source
  elevation, the first refracted receiver is at 1180 m.
- **The three models predict identical increments** (difference 0 ms), as $\Delta z=0$.
- **Residuals against the reference increments** (every model):

  | Regime | Pairs | p95 | Maximum |
  |---|---|---|---|
  | Direct | 116 | 0.0032 ms | 0.174 ms |
  | Refracted | 62 | < 10⁻¹³ ms | 0.660 ms |
  | Crossover | 1 | 0.653 ms | 0.653 ms |

  The refracted maximum is consistent with the first refracted pair. There the central difference
  straddles the jump in slowness: half the jump times half the interval,
  $(1/1500-1/2500)\times 10/4$ s = 0.67 ms. `test_reference_branch_on_closed_form_times` shows the
  same effect on closed-form times.

### Against the hypotheses

1. **C2b with exact parameters: confirmed, nearly.** It fits 101 of 108 direct branches. M1's
   signed formulation with the exact $p_z$ fits 104. Both fit all 108 refracted branches. The
   three extra misses are on C2: the left branch at 5 m spacing, and the right branches at 25 m.
   The difference is that C2b takes $\hat p_z$ at receiver $j$, where M1 took the mean over the
   pair.
2. **C2a fails direct-wave pairs on undulating ground: confirmed.** It fits 1 of 36 branches on
   C1 and C2, and every branch on A, B1, B2 and D.
3. **C1 fails direct-wave pairs where the direct part has relief: confirmed.** It fits every
   branch only on A: 15 of 18 on B1, 10 on B2, 8 on D, none on C1 and C2. On D's baseline its
   95th percentile reaches 1.98 ms.
4. **C2b on the smooth surfaces: mostly confirmed.** With estimated parameters it fits all 72
   branches of A, B1, B2 and D in both regimes. Under the perturbations, two branches miss, both
   at 25 m spacing:
   - B2: direct pairs with $u_c$ two intervals nearer (0.363 ms);
   - D: refracted pairs with $v_1$ off by 5 % either way (0.363 and 0.339 ms).

## Conclusions and decisions

- **The decision rule selects no model.** C2b comes closest. It misses the pass threshold on
  direct pairs (93.5 % against 95 %) and the robustness threshold on refracted pairs under
  $v_1$ × 0.95 (89.8 % against 90 %). By the design, the owner now decides between evaluating C3e
  and reassessing the local linear formulation (Q-001). No decision record is made here.
- **Every shortfall of C2b comes from surface C2** (±20 m over a 200 m wavelength), apart from
  the two 25 m branches under perturbation. Without C2 it passes and is robust.
  - **Its direct-pair misses are the same with exact parameters,** so they come from the model's
    form, not from the estimates.
  - **They rest on few pairs:** 3–7 usable direct pairs per branch. The baseline figure places
    them next to the shot, where the exact $p_z$ changes fastest.
- **The gradient is not irregular by the measures of method step 5.** On usable receivers the
  direct $p_z$ changes sign at most once per branch, and the refracted $p_z$ is constant.
- **The sensitivity to $v_1$ is common to all models.** They all use
  $p_{z,r}=\sqrt{1/v_1^2-1/v_2^2}$ beyond the crossover. A relative error $\epsilon$ in $v_1$
  changes $p_{z,r}$ by about $\epsilon/(1-v_1^2/v_2^2)$: 7.8 % for a 5 % error at
  $v_1/v_2=0.6$. On C2's steep $\Delta z$ that exceeds 0.25 ms. The estimates themselves were
  within 1.4 %.
- **Options for the owner, with the evidence that bears on each:**
  - **Evaluate C3e,** as the design allows when C1 and C2 fail. It needs the owner's approval.
  - **Take $\hat p_z$ as the mean over the pair** in C2b, instead of its value at $u_j$. V5 §8
    writes the transition with $\bar p_{z,j}$. M1's signed formulation with the exact $p_z$
    did this and fit 104 of 108 direct branches; its misses are all C2's left branch with 3
    usable pairs. This is a new candidate and needs a design amendment.
  - **Declare relief like C2 outside the method's domain.** That would change the success
    criteria after seeing the results, so it needs a decision record.
- **Input to M8:** crossover pairs fit in 13 of 66 branches for every model, as in M1. The
  transition tolerance must absorb them.
- **Data part:** the provided flat gather confirms the data path, but it cannot tell the models
  apart. That needs non-flat gathers with reference times (Q-002).

## Deviations from the design

None in the method or the criteria. Two points the design left open were settled during
implementation:

1. **The estimates use only receivers whose first arrival is exact** (method step 2). Elsewhere
   the closed-form $p_x$ is not that of the true arrival, because the ray leaves the top layer.
2. **A provided-gather branch that never reaches the head wave is skipped** (method step 6), and
   the reason is recorded in `metrics.json`: its parameters cannot be estimated. The provided
   gather's left branch is one: its 20 receivers lie within 190 m of the shot.

Three runs from the uncommitted working tree checked the code before the commit. They are not
evidence.

- `20261219-113333-baseline` stopped at the provided gather's left branch, which led to point 2.
  It wrote no metrics.
- `20261219-113350-baseline` completed. Its numbers are the evidence run's; only one key name
  differs (`crossover_u_m`, renamed `u_crossover_m` to follow notation.md).
- `20261219-113536-baseline` has metrics identical to the evidence run's.

## Amendment 1: candidate C3b, and robustness on direct pairs

**Decided by owner:** 2026-12-19, after the results above
([R-004](../../decisions/R-004-crossover-amendment-c3b.md)). Fixed before the amended run.

### What changes

1. **Candidate C3b.** The increment uses
   $\bar p_{z,j}=\tfrac12\left(\hat p_z(u_{j-1})+\hat p_z(u_j)\right)$, V5 §4.4's Model C3. The
   receiver values $\hat p_z(u)$ are those of C2b, from the same estimated parameters. The
   decision rule takes the models in the order C1, C2a, C2b, C3b. C3e stays held back.
2. **Robustness on direct pairs only.** A model is robust when, under each single perturbation,
   it fits at least 90 % of the branches with usable direct pairs. Refracted pairs under
   perturbation are still reported. The pass criterion is unchanged.

Everything else is unchanged: scenarios, parameter cases, fit threshold, pass threshold and the
provided-gather check. The config records the change as `robustness_regimes: [direct]`, under the
label `amendment1`.

### Hypothesis

1. With exact parameters, C3b's $\bar p_{z,j}$ on usable direct and refracted pairs is the mean of
   the exact $p_z$ at the two receivers. That is the value M1's signed formulation with exact
   $p_z$ used, so C3b should fit the same 104 of 108 direct branches, and all refracted ones.
2. With estimated parameters it fits about as often, since the estimates are within 1.4 %.
3. On refracted pairs, C3b equals C2b and every other model.

### Additional validity checks

A failure is a bug, not a result:
- With exact parameters, C3b's $\bar p_{z,j}$ equals the mean of the exact $p_z$ at $j-1$ and $j$
  on every usable direct and refracted pair, to within 10⁻¹² s/m.
- C1, C2a and C2b are computed as before, so their statistics in `metrics.json` must equal those
  of run `20261219-113729-baseline`. This is checked by comparing the two files, and reported
  here.

### Results of amendment 1

**Evidence:** run [`20261219-114858-amendment1`](evidence/20261219-114858-amendment1/), from commit
`f026da1` with a clean working tree (macOS). Every number below is in its `metrics.json` or is
counted from it. The scenarios, branches and parameter cases are those of the first run.

**Validity of the run**

| Check | Result | Limit | Passed |
|---|---|---|---|
| C3b with exact parameters: largest $\lvert\bar p_{z,j}-\tfrac12(p_{z,j-1}+p_{z,j})\rvert$ on usable direct and refracted pairs | 0 s/m | 10⁻¹² s/m | yes |
| C1, C2a, C2b: every statistic, fit summary and provided-gather result against run `20261219-113729-baseline` | identical | identical | yes |
| The first run's checks (C2b exact; surface A) | as in the first run | as in the first run | yes |

**Which model fits.** Branches that fit, out of 108 (direct; refracted), for C3b. C1, C2a and C2b
are as in the [first run](#which-model-fits).

| Parameters | C3b | C2b, for comparison |
|---|---|---|
| Exact | 104; 108 | 101; 108 |
| Estimated | 104; 108 | 101; 108 |
| $v_1$ × 0.95 | 102; 97 | 101; 97 |
| $v_1$ × 1.05 | 102; 99 | 93; 99 |
| $v_2$ × 0.95 | 104; 107 | 101; 107 |
| $v_2$ × 1.05 | 104; 108 | 101; 108 |
| $u_c$ two intervals nearer | 104; 108 | 100; 108 |
| $u_c$ two intervals farther | 104; 104 | 101; 108 |

Crossover pairs fit for C3b in 14 of 66 branches (13 with $u_c$ moved).

By surface, with estimated parameters, out of 18 (direct; refracted); in brackets the fewest under
any single perturbation, per regime:

| Surface | A | B1 | B2 | C1 | C2 | D |
|---|---|---|---|---|---|---|
| C3b | 18; 18 (18; 18) | 18; 18 (18; 18) | 18; 18 (18; 18) | 18; 18 (18; 16) | 14; 18 (12; 8) | 18; 18 (18; 17) |

95th percentile of $\lvert r_j\rvert$ in ms on the baseline with estimated parameters, the larger
over both source positions, for C3b (C2b in brackets):

| Surface | A | B1 | B2 | C1 | C2 | D |
|---|---|---|---|---|---|---|
| Direct | 0.0006 (0.0006) | 0.0008 (0.0023) | 0.0016 (0.0065) | 0.123 (0.063) | 0.284 (0.473) | 0.0029 (0.0079) |
| Refracted | as C2b | as C2b | as C2b | as C2b | as C2b | as C2b |
| Crossover | 1.305 | 0.947 | 1.260 | — | — | 1.305 |

**Where C3b misses.** With estimated parameters, 4 branches, all direct: the left branch of C2
with the source at 2000 m, on the baseline and the $v_2$ 2000, $v_2$ 4000 and refractor 200 m
variations. Each has 3 usable direct pairs; p95 0.284 ms (0.285 ms with exact parameters). These
are the four branches M1's signed formulation with exact $p_z$ missed, with the same 0.285 ms.

Under the perturbations, C3b misses these further branches:

| Perturbation | Direct | Refracted |
|---|---|---|
| $v_1$ × 0.95 | 2: C2, 25 m spacing, right branches (0.262 ms) | 11, as every model |
| $v_1$ × 1.05 | 2: the same branches (0.273 ms) | 9, as every model |
| $v_2$ × 0.95 | — | 1, as every model |
| $v_2$ × 1.05 | — | — |
| $u_c$ two intervals nearer | — | — |
| $u_c$ two intervals farther | — | 4: C1 and C2, 25 m spacing, source at 2000 m (0.387–1.106 ms) |

With $u_c$ moved farther, the refracted receivers just past the true crossover get direct-wave
values. C2b uses each such value for one pair; C3b's mean spreads it over two. C2b misses no
refracted branch in that case.

**The decision rule, as amended** (robustness on direct pairs):

| Model | Estimated: direct; refracted | Worst perturbation, direct | Worst perturbation, refracted (reported) | Passes (≥ 95 %) | Robust (≥ 90 %, direct) |
|---|---|---|---|---|---|
| C1 | 47.2 %; 100 % | 42.6 % ($v_1$ × 0.95) | 89.8 % | no | no |
| C2a | 67.6 %; 100 % | 65.7 % ($u_c$ nearer) | 89.8 % | no | no |
| C2b | 93.5 %; 100 % | 86.1 % ($v_1$ × 1.05) | 89.8 % | no | no |
| C3b | 96.3 %; 100 % | 94.4 % ($v_1$ × 0.95) | 89.8 % | yes | yes |

**Selected: C3b** (`decision_rule.selected`).

**Provided gather.** On the flat gather C3b predicts the same increments as the other models
(difference 0 ms), so its residuals are those of the [first run](#provided-gather).

**Against the hypotheses of amendment 1**

1. **Confirmed.** With exact parameters, C3b fits the same 104 of 108 direct branches as M1's
   signed formulation with exact $p_z$, and misses the same four. It fits all refracted branches.
2. **Confirmed.** With estimated parameters it fits 104 of 108 direct branches as well.
3. **Confirmed, except with $u_c$ moved farther.** On refracted pairs C3b matches every other
   model with exact and estimated parameters, and under each velocity perturbation. With $u_c$
   two intervals farther it misses 4 refracted branches that C2b fits.

### Conclusions of amendment 1

- **Under the amended rule, C3b is selected.** It is the first model, in the order C1, C2a, C2b,
  C3b, that passes and is robust on direct pairs. Making it the picker's model needs an
  R- decision, which the owner approves (M3's last criterion). This report records no decision.
- **What the selection rests on:**
  - the closed-form two-layer model with a horizontal refractor (kinematics.md §2);
  - parameters estimated from closed-form $p_x$ at receivers whose first arrival is exact;
  - one flat provided gather, which cannot tell the models apart (Q-002).
- **What C3b still misses:**
  - C2's left branch with the source at 2000 m: 3 usable pairs, 0.284 ms;
  - refracted pairs when $v_1$ is off by 5 % on steep relief, shared by every model
    ([limitations.md](../../research/limitations.md));
  - refracted pairs at 25 m spacing on undulating ground when $u_c$ is placed two intervals too
    far.
- **Input to M8:** crossover pairs still fit in only 14 of 66 branches. The transition tolerance
  must absorb them.

### Deviations from amendment 1

None. A run from the uncommitted working tree (`20261219-114713-amendment1`) checked the code
before the commit. It is not evidence. Its metrics are identical to the evidence run's.

## Amendment 2: non-flat provided gathers

**Decided by owner:** 2026-12-19
([R-005](../../decisions/R-005-crossover-amendment-non-flat-reference.md)). Fixed before the
amended run.

### Why

On a non-flat gather, the central difference of the reference times is not $p_x$. Along the
surface the slope of the times is $p_x+p_z\,\mathrm dz/\mathrm du$, so the predicted increment
would count the topography twice. A check run on `topo_dip_undulating` (not evidence) showed it.
C2a, with $\hat p_z=0$ on direct pairs, came out best only because its prediction re-adds the
reference times.

### What changes

1. **Provided gathers become a list** (`provided_gathers` in the config, label `amendment2`):
   - `data/synthetic/flat_two_layer_minimum_phase/`, unchanged, with the same reference file;
   - `data/synthetic/topo_dip_undulating/`, copied from forward-modelling-seismic run
     `topo_dip_undulating-20261206-150934` once its reference file has the slowness and path
     columns. Its model: an undulating surface (±25 m, 1500 m wavelength), a top layer at
     1600 m/s over a 5° dipping interface, then 2400 and 3200 m/s. The shot is at 1500 m, 10 m
     deep, with 100 receivers 15 m apart on each side.
2. **$p_x$ from the reference file.** Its optional columns give the gradient of the first-arrival
   time at each receiver, $\partial T/\partial x$ and $\partial T/\partial z$ ($z$ the elevation,
   positive up), in the columns `px_ms_per_m` and `pelev_ms_per_m`, with the path kind in `path`
   ([format](../../../data/README.md#optional-slowness-and-path-columns)). On a branch,
   $p_x=\partial T/\partial x$ on the right and $-\partial T/\partial x$ on the left, so that it is
   $\partial T/\partial u$. $\bar p_x$ is the mean over the pair, as in the analytic part.
   - The central difference stays allowed only on a branch whose receivers all share one
     elevation, where it is $p_x$. The flat gather's file has no slowness columns, so it is
     scored as before.
   - Any other branch without the columns is refused, and the run stops with a message naming
     the columns.
3. **Regimes from the reference paths.** With a path column, a pair is:
   - **direct** when both first arrivals are direct, reported in total and split into
     **straight** and **along the surface** (a path wrapping around a trough);
   - **refracted** when both are refracted;
   - **crossover** when one is direct and the other refracted.

   A pair with a transmitted path or no label is in no regime; the report counts such pairs.
   The models still take $\hat v_1$, $\hat v_2$ and $\hat u_c$ estimated from $p_x$
   (kinematics.md §5.2). The report gives $\hat u_c$ against the first receiver whose reference
   path is refracted. Without a path column, the regime follows $\hat u_c$, as before.
4. **Vertical-slowness diagnostic.** For each model, the 95th percentile and maximum of
   $\lvert\hat p_{z,j}-\bar p_{z,j}^{\,\text{ref}}\rvert$ per regime. Here
   $\bar p_{z,j}^{\,\text{ref}}$ is the mean of the reference $p_z$ at the two receivers.
5. **The selection rule is unchanged** (R-004). It is applied to the analytic scenarios, which
   are not changed. The provided-gather results are reported for the R- record that selects
   the model.

### Hypothesis

1. **C3b fits the straight direct pairs and the refracted pairs** of both branches of
   `topo_dip_undulating`.
2. **C3b also fits the pairs along the surface,** with a 95th percentile below 0.15 ms.
   - The surface slope is at most $2\pi\cdot25/1500\approx0.105$, so $|\Delta z|\le1.6$ m
     between receivers.
   - A ray along the surface has $p_z=s/(v_1\sqrt{1+s^2})$, with $s$ the outward surface slope.
   - Taking that as the true $p_z$ at every receiver more than 300 m from the shot, C3b's
     error $\lvert\bar p_{z,j}-\bar p_{z,j}^{\,\text{ref}}\rvert\,\lvert\Delta z_j\rvert$ is at most 0.12 ms.
     The first troughs are 375 m (right) and 1125 m (left) from the shot, so every path along the
     surface lies beyond 300 m.
3. **The crossover estimate.**
   - On the left branch, the only one with refracted arrivals, $\hat u_c$ is within one receiver
     interval of the first refracted receiver.
   - On the right branch every first arrival is direct. If $p_x$ dips near the far end, the
     estimator will still report a crossover, because its rule (kinematics.md §5.2) has no
     minimum contrast between $1/v_1$ and $1/v_2$. That would be a finding for how the picker
     estimates its parameters (M7 or M8), not a model failure.

### Additional validity checks

A failure is a bug, not a result:
- **On each branch with slowness columns:** with the reference $\bar p_x$ and
  $\bar p_{z,j}^{\,\text{ref}}$, the signed formulation fits the straight direct pairs and the
  refracted pairs (95th percentile of $\lvert r_j\rvert$ within 0.25 ms).
- **The flat gather's results** equal those of run `20261219-114858-amendment1`.
- **The analytic part** (every scenario statistic, the fit summaries and the decision) equals
  that of run `20261219-114858-amendment1`.

The last two are checked by comparing the two `metrics.json` files, and reported here.

### Deviation 1 from amendment 2

**Decided by owner:** 2026-12-19 ("Score it and rerun"), after a run and before the evidence run.

- **What happened.** Run `20261219-131254-amendment2`, from commit `b633067` with a clean tree,
  skipped the right branch of `topo_dip_undulating`. Every first arrival there is direct. With
  the reference $p_x$ the estimate correctly found no refracted regime and raised an error. The
  code then skipped the branch, as it does a branch too short to reach the head wave. So none of
  its 99 pairs were scored, among them 83 of the gather's 102 receivers with a path along the
  surface, the main test of hypothesis 2. That run is not promoted and is not evidence.
- **The change.** A branch whose reference paths show no refracted arrival is scored with
  $\hat v_1$ alone (kinematics.md §5.2, step 1). Every receiver lies before $u_c$, so C2a, C2b
  and C3b take their direct-wave values. C1 uses $p_{z,r}$, which needs $v_2$, so it is reported
  as not applicable there. A branch without a path column is handled as before.
- **Unchanged:** the criteria, the hypotheses, the analytic part and every branch that has a
  refracted arrival. The evidence run must reproduce the left branch of run
  `20261219-131254-amendment2` exactly.

### Results of amendment 2

**Evidence:** run [`20261219-131728-amendment2`](evidence/20261219-131728-amendment2/), from commit
`d2aa293` with a clean working tree (macOS). Every number below is in its `metrics.json` or is
counted from it.

The reference file of `topo_dip_undulating` is format 2, written by forward-modelling-seismic
commit `800814c`. Its comments, copied into `metrics.json`, give these error estimates:
- times: at most 0.0005 ms between adjacent receivers;
- slowness: at most 0.000001 ms/m per component.

**Validity of the run**

| Check | Result | Limit | Passed |
|---|---|---|---|
| Signed formulation with the reference slowness, p95 of $\lvert r_j\rvert$: left branch, straight direct / refracted pairs | 0.0019 / 0.0041 ms | 0.25 ms | yes |
| The same, right branch, straight direct pairs (it has no refracted pair) | 0.063 ms | 0.25 ms | yes |
| Analytic part (every scenario statistic, fit summaries, decision) and flat gather, against run `20261219-114858-amendment1` | identical | identical | yes |
| Left branch of `topo_dip_undulating`, against run `20261219-131254-amendment2` ([deviation 1](#deviation-1-from-amendment-2)) | identical | identical | yes |
| The checks of the first run and of amendment 1 | as before | as before | yes |

The analytic part is unchanged, so the decision rule still selects C3b.

**Paths and parameter estimates**

| Branch | Receivers | Straight direct | Direct along the surface | Refracted | $\hat v_1$ | $\hat v_2$ | $\hat u_c$ |
|---|---|---|---|---|---|---|---|
| Left | 100 | 72 | 19 | 9 | 1600.0 m/s | 2670 m/s | 1380 m |
| Right | 100 | 17 | 83 | 0 | 1600.0 m/s | — | — |

- **Left branch:**
  - $\hat v_1$ equals the model's 1600 m/s.
  - $\hat u_c$ is the first receiver whose reference path is refracted.
  - $\hat v_2$ is the apparent velocity of the head wave shot up-dip, faster than the refractor's
    2400 m/s. Since $p_{z,r}=\sqrt{1/\hat v_1^2-\hat p_x^2}$ in the top layer, it still gives the
    reference $p_z$ on refracted pairs, to within $4\times10^{-10}$ s/m.
- **Right branch:** it has no refracted arrival, so it is scored with $\hat v_1$ alone, and C1 is
  not applicable ([deviation 1](#deviation-1-from-amendment-2)).
- **Every pair has a regime:** no pair has a transmitted path or no label.

**Residuals.** The 95th percentile of $\lvert r_j\rvert$ in ms:

| Branch, pairs | Pairs | C1 | C2a | C2b | C3b | Reference slowness |
|---|---|---|---|---|---|---|
| Left, straight direct | 71 | 0.767 | 0.218 | 0.014 | 0.002 | 0.002 |
| Left, direct along the surface | 19 | 0.563 | 0.065 | 0.067 | 0.068 | 0.0008 |
| Left, refracted | 8 | 0.004 | 0.004 | 0.004 | 0.004 | 0.004 |
| Left, crossover | 1 | 1.253 | 1.253 | 1.253 | 0.912 | 0.951 |
| Right, straight direct | 16 | n/a | 0.148 | 0.029 | 0.063 | 0.063 |
| Right, direct along the surface | 83 | n/a | 0.101 | 0.089 | 0.090 | 0.0007 |

Within the 0.25 ms threshold: every model on every direct and refracted row, except C1 on direct
pairs. The single crossover pair exceeds it for every model, and for the reference slowness too.

**Where the residuals come from.** A model's residual is the reference-slowness residual plus
$(\hat p_{z,j}-\bar p_{z,j}^{\,\text{ref}})\,\Delta z_j$. The vertical-slowness error, as a 95th
percentile in s/m:

| Pairs | C2a | C2b | C3b |
|---|---|---|---|
| Straight direct, left / right | $1.5\times10^{-4}$ / $1.4\times10^{-4}$ | $8.2\times10^{-6}$ / $4.6\times10^{-5}$ | $2\times10^{-8}$ / $4\times10^{-8}$ |
| Along the surface, left / right | $5.2\times10^{-5}$ / $6.5\times10^{-5}$ | $5.4\times10^{-5}$ / $5.9\times10^{-5}$ | $5.4\times10^{-5}$ / $5.9\times10^{-5}$ |

- **Straight pairs.** C3b's $\hat p_{z,j}$ is the reference value, so its residual is the
  formulation's own linearisation error. That error is largest on the pair 15–30 m from the
  shot, where $p_x$ changes fastest: 0.129 ms on the left and 0.173 ms on the right, for C3b and
  the reference slowness alike. On the next pair it is already below 0.03 ms. On the right, C2b's error in $p_z$ partly cancels that
  linearisation error. That is why its 95th percentile is the lower of the two.
- **Along the surface.** There the ray runs along the ground, not straight from the source, and
  every model's $\hat p_z$ is off by about $6\times10^{-5}$ s/m. Over steps of at most 1.6 m that
  stays below 0.1 ms.

**Against the hypotheses of amendment 2**

1. **Confirmed.** C3b fits the straight direct pairs of both branches (0.002 and 0.063 ms) and the
   refracted pairs of the left branch (0.004 ms). The right branch has no refracted pair.
2. **Confirmed.** On pairs along the surface C3b's 95th percentile is 0.068 ms (left) and 0.090
   ms (right), below the 0.15 ms predicted and the 0.12 ms geometric estimate.
3. **Confirmed on the left; on the right the predicted error did not occur.**
   - On the left, $\hat u_c$ is the first refracted receiver.
   - On the right, the estimate with the reference $p_x$ found no refracted regime, which is
     correct. The false crossover of the earlier check run came from taking $p_x$ as the slope
     of the times. Deviation 1 was needed to score the branch at all.

### Conclusions of amendment 2

- **C3b holds on the non-flat gather.** It fits every direct and refracted regime of both
  branches, including the 102 receivers whose first arrival runs along the surface. Only the one
  pair that straddles the switch from direct to refracted wave misses, as it does for every model
  and for the reference slowness itself.
- **This gather does not separate C2a, C2b and C3b.** Its relief is gentle, with slopes of at
  most 0.105, so every model except C1 fits. The analytic part, with steeper relief, is what
  separates them.
- **Arrivals along the surface are a limit of the straight-ray models.** There C3b's $\hat p_z$
  is off by about $6\times10^{-5}$ s/m. That is harmless at these slopes, but the error grows
  with the slope, and steeper relief with such arrivals is not tested
  ([limitations.md](../../research/limitations.md)).
- **With the true $p_x$ the estimates are exact.**
  - $\hat v_1$ and $\hat u_c$ are exact.
  - $\hat v_2$ is the apparent velocity up the dipping refractor, which keeps the refracted
    $p_z$ exact.
  - An all-direct branch is recognised as such.
- **The scope of this evidence:**
  - one synthetic gather and one shot;
  - layers of constant velocity;
  - forward-modelling outputs still labelled UNVALIDATED, although this test uses only the
    gather's geometry and the solver's reference times.
- **Next:** the R- decision that selects the model (R-006), for the owner.

### Deviations from amendment 2

- [Deviation 1](#deviation-1-from-amendment-2), decided by the owner before this run.
- Two earlier runs are not evidence:
  - run `20261219-131254-amendment2`, from a clean tree, which skipped the right branch;
  - check run `20261219-131626-amendment2`, from the working tree with deviation 1.

  Their `topo_dip_undulating` results equal this run's (the first run's on the left branch).

