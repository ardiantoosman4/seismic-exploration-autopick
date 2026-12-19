# geometry_validation

**Milestone:** M1 · **Status:** Running · **Design approved by owner:** 2026-12-19, including the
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

None yet.

## Conclusions and decisions

None yet.

## Deviations from the design

None yet.
