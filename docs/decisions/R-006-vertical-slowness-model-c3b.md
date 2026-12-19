# R-006: The vertical-slowness model is C3b (Q-001)

| Type | Status | Date | Decided by |
|---|---|---|---|
| Research | Accepted | 2026-12-19 | Project owner, in chat ("Accept R-006") |

## Context

The signed moveout $\Delta T_j=\bar p_x\Delta u_j+\hat p_{z,j}\Delta z_j$ (V5 §4) needs a vertical
slowness $\hat p_z$ that the picker cannot measure. Without an eikonal solver
([R-002](R-002-no-eikonal-no-synthetic-generation.md)), Q-001 asked how to obtain it. The options
are in [kinematics.md §5](../research/kinematics.md#5-obtaining-the-vertical-slowness-without-an-eikonal-solver-options-for-q-001).
The `crossover` experiment (M3) compared them in three promoted runs:

- **First run** (`20261219-113729-baseline`): no model passed. C2b fitted 93.5 % of direct
  branches, against the 95 % required.
- **Amendment 1** (`20261219-114858-amendment1`, [R-004](R-004-crossover-amendment-c3b.md)): it
  added C3b, the pair mean of C2b's values (V5 §4.4, Model C3), and judged robustness on direct
  pairs. The rule selects C3b.
- **Amendment 2** (`20261219-131728-amendment2`,
  [R-005](R-005-crossover-amendment-non-flat-reference.md)): it scored the models on the
  non-flat gather `topo_dip_undulating`, against an independent travel-time reference.

## Decision

1. **The picker's vertical-slowness model is C3b:**
   $$\hat p_{z,j}=\tfrac12\left(\hat p_z(u_{j-1})+\hat p_z(u_j)\right),$$
   where the receiver value $\hat p_z(u)$ is:
   - before $u_c$: the straight direct ray's $(z-z_s)/(v_1D)$, with $D$ the distance from the
     source;
   - from $u_c$ on: $p_{z,r}=\sqrt{1/v_1^2-1/v_2^2}$.

   The code is `pair_vertical_slowness("C3b", …)` in `kinematics/vertical_slowness.py`.
2. **Its parameters $v_1$, $v_2$ and $u_c$ are estimated from the branch's $p_x$**
   (kinematics.md §5.2). On a branch with no refracted regime, only $v_1$ is estimated. How the
   picker obtains $p_x$ without picks, for example from the slant stack or a first pass, is
   decided in M7 or M8.
3. **This closes Q-001.**

## Domain and known limits

- **The kind of model tested:** a homogeneous top layer over a horizontal refractor (analytic
  part) or a dipping one (`topo_dip_undulating`, where $\hat v_2$ is the apparent velocity).
- **What is untested:**
  - a top layer whose velocity increases with depth;
  - real data (Q-002).
- **Arrivals that run along the surface** are tested only at slopes up to 0.105. There the
  straight-ray $\hat p_z$ is off by about $6\times10^{-5}$ s/m.
- **On refracted pairs every model depends on $v_1$** through $p_{z,r}$. With $v_1$ 5 % low,
  refracted pairs on steep relief exceed 0.25 ms ([limitations.md](../research/limitations.md)).
- **Pairs that straddle the switch from direct to refracted wave** are predicted by no model.
  M8's transition tolerance must absorb them.
- **The parameter-estimate rule has no minimum contrast** between $1/v_1$ and $1/v_2$.

## Alternatives considered

| Model | Result | Why not |
|---|---|---|
| C1 (constant $p_{z,r}$) | 47.2 % of direct branches fit; fails the direct pairs of `topo_dip_undulating` | Wrong on direct pairs |
| C2a (0, then $p_{z,r}$) | 67.6 % of direct branches fit | Fails on steep relief |
| C2b (C3b's receiver values, taken at receiver $j$) | 93.5 % of direct branches fit; worst perturbation 86.1 % | Below the pass and robustness thresholds |
| C3e (from $p_x$ and $p_x^2+p_z^2=1/v_1^2$) | Not evaluated | Held back by the design; sensitive near grazing incidence |
| Reassess the local linear formulation | — | Not needed: C3b passes |

## Evidence

- [crossover, results of amendment 1](../experiments/crossover/README.md#results-of-amendment-1),
  run `20261219-114858-amendment1` (commit `f026da1`). C3b fits 96.3 % of direct and 100 % of
  refracted branches with estimated parameters, and at least 94.4 % of direct branches under
  every perturbation.
- [crossover, results of amendment 2](../experiments/crossover/README.md#results-of-amendment-2),
  run `20261219-131728-amendment2` (commit `d2aa293`). On `topo_dip_undulating`, C3b fits every
  direct and refracted regime of both branches, with a 95th percentile of at most 0.090 ms.
- [geometry_validation](../experiments/geometry_validation/README.md#which-formulation-fits)
  (M1). The signed formulation with the exact $p_z$ averaged over the pair fits 104 of 108 direct
  branches, the same branches as C3b.

## Consequences

- M7, the slant stack, and M8, the transition cost, use C3b for $\hat p_z$.
- M3's criteria are met once this record is accepted. Then the owner decides whether M3 is
  completed.
- Q-001 moves to the decision–evidence map in STATUS.md.
