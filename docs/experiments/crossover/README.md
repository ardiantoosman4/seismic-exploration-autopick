# crossover

**Milestone:** M3 (kinematic part; the picking part follows in M8) · **Status:** Implemented;
no promoted run yet · **Design approved by owner:** 2026-12-19, with C1, C2a and C2b as candidates
and C3e held back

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

None yet.

## Conclusions and decisions

None yet.

## Deviations from the design

None in the method or the criteria. Two points the design left open were settled during
implementation:

1. **The estimates use only receivers whose first arrival is exact** (method step 2). Elsewhere
   the closed-form $p_x$ is not that of the true arrival, because the ray leaves the top layer.
2. **A provided-gather branch that never reaches the head wave is skipped** (method step 6), and
   the reason is recorded in `metrics.json`: its parameters cannot be estimated. The provided
   gather's left branch is one: its 20 receivers lie within 190 m of the shot.
