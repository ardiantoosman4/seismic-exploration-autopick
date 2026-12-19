# R-004: crossover amendment: candidate C3b, and robustness judged on direct pairs

| Type | Status | Date | Decided by |
|---|---|---|---|
| Research | Accepted | 2026-12-19 | Project owner |

## Context

The `crossover` experiment (M3) compared C1, C2a and C2b under a decision rule fixed before its
first run. In promoted run `20261219-113729-baseline` no model was selected
([report](../experiments/crossover/README.md#the-decision-rule)):

- **C2b missed the pass threshold.** It fit 101 of 108 direct branches (93.5 %, 95 % needed). All
  7 misses are on surface C2, and they are the same with exact parameters. So they come from the
  model's form, which takes $\hat p_z$ at receiver $j$, not from the estimates.
- **Every model missed the robustness threshold.** With $v_1$ 5 % low, each fits 97 of 108
  refracted branches (89.8 %, 90 % needed). The three models use the same
  $p_{z,r}=\sqrt{1/v_1^2-1/v_2^2}$ on refracted pairs, so this test cannot tell them apart.

By the design, the owner then chooses between C3e and reassessing the local linear formulation
(Q-001). The owner chose to average $\hat p_z$ over each receiver pair. V5 §4.4 defines that form
as Model C3: $\bar p_{z,j}=(p_{z,j-1}+p_{z,j})/2$. It is admissible because C1 and C2 failed
(V5 §4.4; AGENTS.md, working rule 4).

## Decision

1. **New candidate C3b**, added to the `crossover` experiment:
   $$\Delta T_j=\bar p_x\Delta u_j+\bar p_{z,j}\Delta z_j,\qquad
   \bar p_{z,j}=\tfrac12\left(\hat p_z(u_{j-1})+\hat p_z(u_j)\right),$$
   with $\hat p_z$ the C2b value at each receiver: the straight direct ray's
   $(z_j-z_s)/(v_1D_j)$ before $u_c$, and $p_{z,r}$ from $u_c$ on. The parameters are estimated as
   for the other models (kinematics.md §5.2). The decision rule takes the models in the order
   C1, C2a, C2b, C3b. C3e stays held back.
2. **Robustness is judged on direct pairs only.** A model is robust when, under each single
   perturbation, it fits at least 90 % of the branches with usable direct pairs. Refracted pairs
   under perturbation are still reported. The pass criterion is unchanged: with estimated
   parameters, at least 95 % in both the direct and the refracted regime.
3. **This changes a success criterion after seeing results.** The first run's report and
   evidence stay as they are. The amended run is reported separately, as amendment 1 of the
   design.

## Alternatives considered

- **Keep the criteria unchanged.** The rule could not select C3b: its refracted pairs use the same
  $p_{z,r}$ as every other model, so it would fit the same 97 of 108 refracted branches under
  $v_1$ × 0.95.
- **Evaluate C3e.** Held back by the design. Its $\hat p_z$ is sensitive near grazing incidence
  (kinematics.md §5.4).
- **Declare relief like surface C2 outside the method's domain.** Not chosen.
- **Shrink the perturbations to the estimate errors seen** (at most 1.4 % in $v_1$). Rejected: it
  would tune the criterion to the results.

## Evidence

- [crossover report](../experiments/crossover/README.md#results), run
  `20261219-113729-baseline` (commit `5545efe`).
- [geometry_validation results](../experiments/geometry_validation/README.md#which-formulation-fits):
  with the exact $p_z$ averaged over the pair, the signed formulation fit 104 of 108 direct
  branches.
- The owner's decision in chat, 2026-12-19 ("Pair-mean C2b"; robustness: "Direct pairs only").

## Consequences

- The amendment is written into [docs/experiments/crossover/README.md](../experiments/crossover/README.md#amendment-1-candidate-c3b-and-robustness-on-direct-pairs)
  before its run.
- `kinematics/vertical_slowness.py` gains C3b. The other models' code paths are unchanged, so the
  amended run must reproduce their statistics.
- **New limitation:** the refracted moveout depends on $v_1$ through $p_{z,r}$. On steep relief, a
  5 % error in $v_1$ exceeds the 0.25 ms fit threshold
  ([limitations.md](../research/limitations.md)).
- The model that M3 selects is recorded in a later R- record, after the amended run.
