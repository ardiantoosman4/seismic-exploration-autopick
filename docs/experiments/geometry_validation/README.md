# geometry_validation

**Milestone:** M1 · **Status:** Reported · **Design approved by owner:** 2026-12-19, including the
three design choices listed under *Method*

## Objective

Carry out the comparison of [kinematics.md §3](../../research/kinematics.md#3-milestone-1-comparison-design):
- predict the travel-time increment between adjacent receivers with the horizontal, arc-length and
  signed moveout formulations;
- compare each prediction with the exact closed-form increment, on the four surface types of V5
  §13.2 and across the direct-to-refracted crossover.

Also confirm that the geometry read from a provided SEG-Y gather matches its known acquisition
(STATUS.md, M1).

## Hypothesis

These are the expectations of [kinematics.md §4](../../research/kinematics.md#4-physical-expectations-to-be-tested-not-results)
and of the form of the closed-form times. They are to be tested, not assumed:

1. On a flat surface the three formulations predict identical increments ($\Delta z_j=0$).
2. With the exact $p_z$, the signed formulation is exact for head-wave pairs on any surface,
   because $T_h$ is linear in $u$ and $z_r$. Its error on direct-wave pairs is only the
   linearization error, which shrinks with receiver spacing.
3. The arc-length and horizontal formulations err by an amount that grows with $|\Delta z_j|$.
   Arc length errs in the same direction going uphill and downhill.
4. A single constant $\hat p_z$ cannot fit both sides of the crossover, while the two regime values
   of C2 can.

## Inputs

- **Provided gather:** `data/synthetic/flat_two_layer_minimum_phase/` (forward-modelling-seismic,
  flat two-layer model; not in git). The run checks its geometry and its reference times.
- **Closed-form models** ([kinematics.md §2](../../research/kinematics.md#2-closed-form-reference-times)):
  a top layer of velocity $v_1$ over a horizontal refractor of velocity $v_2$, under the surfaces
  below. These are arrays of positions and times only. Nothing here generates waveforms (R-002).
- **Config:** `experiments/geometry_validation/config.yaml`, written after approval.

**Baseline scenario:**

| Parameter | Value | Reason |
|---|---|---|
| $v_1$, $v_2$ | 1500 m/s, 2500 m/s | Same as the provided gather |
| Refractor | horizontal, 300 m below the datum | Same as the provided gather |
| Receivers | 401, every 10 m, profile coordinate 0 to 4000 m | Offsets beyond the crossover on both branches |
| Source | 10 m below the surface, at 2000 m (split spread) and at 0 m (end-on) | Both spread types |

On a flat surface the baseline crossover is near 1.2 km offset (formula of kinematics.md §2).

**Surfaces (V5 §13.2):** elevation $z(c)$ in metres along the profile coordinate $c$.

| ID | Surface | Definition | Steepest slope |
|---|---|---|---|
| A | Flat | $z=0$ | 0° |
| B1, B2 | Uniform slope | $z=0.02\,(c-2000)$ and $z=0.05\,(c-2000)$ | 1.1°, 2.9° |
| C1, C2 | Undulating | $z=A\sin(2\pi c/\lambda)$ with ($A$, $\lambda$) = (10 m, 400 m) and (20 m, 200 m) | 9°, 32° |
| D | Ridge and valley | A Gaussian ridge 40 m high at 1500 m and a Gaussian valley 40 m deep at 2700 m, each with a 60 m standard deviation | 22° |

Every surface stays at least 100 m above the refractor, in the baseline and in every variation.

**One-at-a-time variations** from the baseline, on every surface:
- receiver spacing 5 m and 25 m;
- $v_2$ = 2000 m/s and 4000 m/s;
- refractor 200 m below the datum.

## Method

For each scenario, each branch (`io.geometry`) and each pair of adjacent receivers $j-1$, $j$:

1. **Exact times.** `kinematics.analytic.first_arrivals` gives the first arrival, its gradient,
   its regime (direct or refracted) and whether its ray stays in the top layer.
2. **Exact increment** $\Delta T_j=T_j-T_{j-1}$.
3. **Predicted increments**, all with $\bar p_x$ the mean of the exact $p_x$ at the two receivers:
   - horizontal: $\bar p_x\Delta u_j$;
   - arc length: $\bar p_x\sqrt{\Delta u_j^2+\Delta z_j^2}$;
   - signed, with exact $p_z$: $\hat p_z$ = mean of the exact $p_z$ at the two receivers. This
     isolates the linearization error;
   - signed, C2 regime values: $\hat p_z(u_j)=p_{z,d}=0$ if receiver $j$ has a direct first arrival,
     $p_{z,r}=\sqrt{1/v_1^2-1/v_2^2}$ if refracted. These are the values the Q-001 proposal would
     obtain for this model;
   - signed, C1: one $\hat p_z$ per branch, the least-squares best constant. This is the most
     favourable C1, not a method of choosing it.
4. **Residual** $r_j$ = predicted − exact increment, in ms.
5. **Grouping.** Pairs are grouped by regime: both receivers direct, both refracted, or straddling
   the crossover. Pairs where either first arrival is not exact (its ray leaves the top layer) are
   excluded from the statistics and counted.
6. **Statistics** for each scenario, branch, regime and formulation: maximum $|r_j|$, 95th
   percentile of $|r_j|$, and RMS.
7. **Geometry check** on the provided gather:
   - the geometry read back matches its acquisition (201 receivers 10 m apart, source at 200 m and
     10 m deep);
   - its reference `first_break_ms` agrees with `first_arrivals` to within the file's 0.0005 ms
     rounding.

**Design choices for approval:**
- **$\hat p_z$ for the signed rows.** kinematics.md §3 says "the regime value". This design reads
  it as the three variants above. The variant with exact $p_z$ separates linearization error from
  the error of the $\hat p_z$ model.
- **$p_{z,d}=0$.** This is the simple direct-wave value. Its error for a source 10 m deep is part
  of what the run measures.
- **The adequacy threshold** in the success criteria.

## Success criteria

Fixed before the first run.

**Validity of the run.** If any of these fails, the run is a bug to fix, not a result:
- On surface A, the horizontal, arc-length and signed increments are identical, to within
  10⁻⁹ ms.
- The signed formulation with exact $p_z$ has $|r_j|\le 10^{-6}$ ms on every exact head-wave pair.
- The geometry and reference-time checks on the provided gather pass.

**Measured outcome** (reported, not pass or fail): the statistics of step 6.

**Proposed adequacy threshold:** a formulation fits a regime of a scenario when the 95th
percentile of $|r_j|$ is at most **0.25 ms**, a quarter of the provided gathers' 1 ms sample
interval. The threshold is per receiver pair; the transition tolerance $\tau_t$ of M8 is not set
yet. The results inform Q-001 and M3. They do not select C1, C2 or C3: M3 does.

## Expected outputs

- `metrics.json`:
  - the statistics of step 6;
  - the number of pairs excluded per scenario and branch;
  - the crossover offset per branch;
  - the results of the validity checks.
- Figures, kept in the local run folder (S-003): for each scenario and branch:
  - travel time against signed offset;
  - $p_x$ against offset;
  - $p_z$ against offset, exact and the $\hat p_z$ of each signed variant;
  - residual against offset for each formulation, with the crossover marked.

## Results

**Evidence:** run [`20261219-111619-baseline`](evidence/20261219-111619-baseline/), from commit
`e8265f0` with a clean working tree (macOS). Every number below is in its `metrics.json` or is
counted from that file's `scenarios`. The run covered 72 scenarios: 6 surfaces × (the baseline
and 5 variations) × 2 source positions. They hold 108 branches; end-on spreads have one. The 72
figures are in the local run folder only.

### Validity of the run

| Check | Result | Limit | Passed |
|---|---|---|---|
| Surface A: largest difference between formulations | 0 ms | 10⁻⁹ ms | yes |
| Signed, exact $p_z$, on exact head-wave pairs: largest $\lvert r_j\rvert$ | 5.9 × 10⁻¹³ ms | 10⁻⁶ ms | yes |
| Provided gather: 201 receivers; largest position error (receivers, source) | 0 m | 0.005 m | yes |
| Provided gather: largest difference from its reference times (201 of 201 receivers) | 0.000498 ms | 0.0005 ms (file rounding) | yes |

### Pairs excluded

Pairs whose first arrival is not exact, because its ray leaves the top layer:

| Surface | A | B1 | B2 | C1 | C2 | D |
|---|---|---|---|---|---|---|
| Excluded / all pairs | 0 / 5102 | 0 / 5102 | 0 / 5102 | 1722 / 5102 | 1929 / 5102 | 479 / 5102 |

On the undulating surfaces, about a third of all pairs are excluded. Their straight direct rays
cross the air above troughs. The direct-wave results on C1 and C2 therefore rest on the
receivers the source sees in a straight line. No pair straddling the crossover is usable there.

### Which formulation fits

Branches where the 95th percentile of $\lvert r_j\rvert$ is at most 0.25 ms, out of the branches
with usable pairs of that regime (`fit_summary`):

| Regime | Horizontal | Arc length | Signed, exact $p_z$ | Signed, C2 values | Signed, C1 constant |
|---|---|---|---|---|---|
| Direct | 73 / 108 | 69 / 108 | 104 / 108 | 73 / 108 | 69 / 108 |
| Refracted | 50 / 108 | 50 / 108 | 108 / 108 | 108 / 108 | 100 / 108 |
| Crossover | 12 / 66 | 12 / 66 | 14 / 66 | 13 / 66 | 12 / 66 |

By surface, as fits out of 18 branches (direct; refracted):

| Surface | Horizontal | Arc length | Signed, exact $p_z$ | Signed, C2 values | Signed, C1 constant |
|---|---|---|---|---|---|
| A | 18; 18 | 18; 18 | 18; 18 | 18; 18 | 18; 18 |
| B1 | 18; 15 | 18; 15 | 18; 18 | 18; 18 | 18; 18 |
| B2 | 18; 6 | 18; 6 | 18; 18 | 18; 18 | 16; 16 |
| C1 | 1; 0 | 2; 0 | 18; 18 | 1; 18 | 0; 17 |
| C2 | 0; 0 | 0; 0 | 14; 18 | 0; 18 | 0; 14 |
| D | 18; 11 | 13; 11 | 18; 18 | 18; 18 | 17; 17 |

95th percentile of $\lvert r_j\rvert$ in ms on the baseline, the larger over the branches of both
source positions:

| Surface | Regime | Horizontal | Arc length | Signed, exact $p_z$ | Signed, C2 values | Signed, C1 constant |
|---|---|---|---|---|---|---|
| B1 | direct | 0.023 | 0.022 | 0.001 | 0.023 | 0.075 |
| B1 | refracted | 0.107 | 0.107 | 0.000 | 0.000 | 0.059 |
| B2 | direct | 0.075 | 0.067 | 0.001 | 0.075 | 0.195 |
| B2 | refracted | 0.267 | 0.272 | 0.000 | 0.000 | 0.154 |
| C1 | direct | 0.448 | 0.390 | 0.123 | 0.448 | 0.720 |
| C1 | refracted | 0.834 | 0.883 | 0.000 | 0.000 | 0.163 |
| C2 | direct | 2.404 | 1.987 | 0.285 | 2.404 | 2.880 |
| C2 | refracted | 3.296 | 3.998 | 0.000 | 0.000 | 0.293 |
| D | direct | 0.067 | 0.375 | 0.003 | 0.067 | 0.033 |
| D | refracted | 2.007 | 1.827 | 0.000 | 0.000 | 0.000 |

On surface A every formulation's 95th percentile is at most 0.001 ms, except at the crossover.

### Against the hypotheses

1. **Flat surface: confirmed.** The formulations agree exactly (difference 0 ms).
2. **Signed formulation with exact $p_z$: confirmed.**
   - **Head-wave pairs:** exact on every surface (largest $\lvert r_j\rvert$ 5.9 × 10⁻¹³ ms).
   - **Direct-wave pairs:** it fits 104 of 108 branches. The four misses are all the left branch of
     C2 with the source at 2000 m, which has only 3 usable direct pairs (95th percentile
     0.285 ms).
   - **Spacing:** its direct-wave error grows with receiver spacing. On the right branch of the
     baseline split spread, the 95th percentile at 5, 10 and 25 m spacing is 0.0001, 0.0006 and
     0.0038 ms on A, and 0.0047, 0.019 and 0.075 ms on C1. The largest single residual is
     0.13–0.14 ms at 10 m spacing on A and B2. The run's figures place it next to the source,
     where $p_x$ changes fastest.
3. **Horizontal and arc length: confirmed, with a correction.**
   - **Error grows with relief.** On refracted pairs their 95th percentile grows from 0.107 ms
     (B1) to 0.27 ms (B2) and 0.83–4.0 ms (C1, C2).
   - **Arc length is no better than horizontal.** Both miss the term $p_z\Delta z$, which
     changes sign with $\Delta z$. Arc length adds $\bar p_x(\Delta s_j-\Delta u_j)\ge 0$ uphill
     and downhill alike, as expected. But that term is small next to the missing one, so on
     refracted pairs the two fit the same 50 of 108 branches.
   - **Where arc length is worse:** on steep flanks the added term is a further error. On D's
     direct pairs it raises the 95th percentile from 0.067 ms (horizontal) to 0.375 ms.
4. **A single constant against two regimes: partly confirmed.**
   - **The best constant falls between the regimes.** The best constant per branch fits fewer
     branches than C2 on refracted pairs (100 against 108 of 108). It lies between the two regime
     values: 0.23–0.26 ms/m on B1 and B2, and 0.43–0.51 ms/m on C1 and C2, against
     $p_{z,r}$ = 0.533 ms/m.
   - **C2's refracted value is exact,** as it must be for a horizontal refractor.
   - **C2's direct value of 0 is the weak part.** It fits B1, B2 and D, but only 1 of 36
     undulating branches. There the signed formulation with exact $p_z$ still fits 32 of 36:
     the direct-wave $p_z$ is small but not zero, and the steep $\Delta z$ of undulating ground
     multiplies it.
5. **Crossover pairs fit no formulation in most branches** (12–14 of 66). The travel-time
   gradient jumps at the crossover (kinematics.md §2), so a mean of the two receivers' gradients
   cannot describe the pair. The residual depends on where the crossover falls within the pair
   and on the spacing: on A, 0.64, 1.31 and 2.03 ms at 5, 10 and 25 m spacing.

## Conclusions and decisions

- **Formulations.** For the kinematic model of kinematics.md §2, the signed formulation with the
  right $\hat p_z$ predicts every exact refracted increment and nearly every direct increment
  within 0.25 ms. Horizontal and arc-length moveout do not, once the surface slopes by about 3°
  or more (B2, C1, C2, and D's flanks). Arc length is no improvement on horizontal.
- **Input to Q-001 and M3.** $p_{z,r}=\sqrt{1/v_1^2-1/v_2^2}$ is exact here. $p_{z,d}=0$ suffices
  on smooth slopes but not on undulating ground. Choosing $\hat p_z$, and so C1, C2 or C3, is M3's
  decision with the owner. No decision record is made here.
- **Input to M8.** A pair that straddles the crossover carries a residual of up to about 1.4 ms at
  10 m spacing (1.39 ms on B2), whatever the formulation. Its transition tolerance must allow for that (V5 §8.1).
- **Limitation.** Closed-form direct-wave times are invalid for a third of the pairs on undulating
  surfaces. A travel-time reference that follows the surface (forward-modelling-seismic Phase 11,
  Q-002) would cover them.

## Deviations from the design

None. A first run from an uncommitted working tree (`20261219-111103-baseline`) checked the code
before the commit. It is not evidence. Its metrics are identical to the evidence run's.
