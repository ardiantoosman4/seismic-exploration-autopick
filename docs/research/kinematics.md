# Kinematics: moveout formulations and vertical slowness without an eikonal solver

The kinematic model itself is defined in V5 §4 (signed moveout and the candidates C1, C2, C3), §7
(slant-stack moveout) and §8 (transition cost). This document adds what V5 does not contain:

- how Milestone 1 compares the moveout formulations;
- the closed-form reference times used in that comparison;
- how $\hat p_z$ can be obtained now that this repository has no eikonal solver
  ([R-002](../decisions/R-002-no-eikonal-no-synthetic-generation.md)).

Symbols and signs follow [notation.md](notation.md).

**Status of this document:**
- §1–§3 are definitions.
- §4 describes physical expectations that M1 and M3 must test; they are not results.
- §5 is a proposal, pending decision Q-001 in [STATUS.md](../../STATUS.md).

## 1. Three moveout formulations (Milestone 1)

For adjacent receivers $j-1$ and $j$ in one branch:

| Formulation | Predicted increment | Role (V5) |
|---|---|---|
| Horizontal | $\Delta T=\bar p_x\,\Delta u_j$ | Horizontal-only baseline (§12) |
| Arc length | $\Delta T=\bar p_x\,\Delta s_j$, with $\Delta s_j=\sqrt{\Delta u_j^2+\Delta z_j^2}$ | Benchmark only (§19) |
| Signed | $\Delta T=\bar p_x\,\Delta u_j+\hat p_z\,\Delta z_j$ | Proposed model (§4.1, §4.4) |

On a flat surface ($\Delta z_j=0$) the three formulations agree. They differ only where there is
relief:
- Arc length adds time whether the receiver moves up or down.
- The signed form adds time going uphill and removes it going downhill, when $\hat p_z>0$.

C1, C2 and C3 are variants of the signed form that differ only in $\hat p_z$ (V5 §4.4).

## 2. Closed-form reference times

R-002 removes V5's eikonal fields, so Milestone 1 compares the formulations against closed-form
travel times instead. These hold for:

- a homogeneous top layer of velocity $v_1$;
- above a **horizontal** refractor at elevation $z_R$, of velocity $v_2>v_1$;
- with **any** surface shape.

The source $(u_s,z_s)$ and the receivers $(u_r,z_r)$ lie in the top layer. Let
$x=|u_r-u_s|$ be the horizontal distance and $D=\sqrt{x^2+(z_r-z_s)^2}$ the straight-line
distance.

**Direct wave** (straight ray):

$$
T_d=\frac{D}{v_1},\qquad
p_x=\frac{x}{v_1D},\qquad
p_z=\frac{z_r-z_s}{v_1D}.
$$

**Head wave** along the refractor, with critical angle $\theta_c=\arcsin(v_1/v_2)$ and vertical
heights $h_s=z_s-z_R$ and $h_r=z_r-z_R$ above the refractor:

$$
T_h=\frac{x}{v_2}+\frac{(h_s+h_r)\cos\theta_c}{v_1},\qquad
p_x=\frac{1}{v_2},\qquad
p_z=\frac{\cos\theta_c}{v_1}=\sqrt{\frac{1}{v_1^2}-\frac{1}{v_2^2}}.
$$

$T_h$ exists only beyond the critical distance, $x\geq(h_s+h_r)\tan\theta_c$.

**First arrival:** $T=\min(T_d,T_h)$. The crossover distance $u_c$ is where $T_d=T_h$. At $u_c$
the travel time is continuous, but its gradient jumps.

**Validity checks.** Each ray must stay inside the top layer: the straight ray of the direct wave,
and the two critical-angle legs of the head wave. Under a valley, the straight line between two
surface points runs through the air, and the true direct arrival follows the surface instead.
Steep relief can also push a head-wave leg out of the medium. Receivers where a check fails are
flagged, and they are reported separately in the Milestone 1 comparison.

## 3. Milestone 1 comparison design

For each surface scenario from V5 §13.2 (flat, uniform slope, undulating, ridge and valley), each
branch and each receiver pair:

1. Compute the exact increment $\Delta T_j=T(r_j)-T(r_{j-1})$ from §2.
2. Compute the increment each formulation predicts, using the exact gradients at the two receivers
   for $\bar p_x$ and the regime value for $\hat p_z$.
3. Report the residual against offset for each formulation. Mark the crossover, and summarize the
   residuals (maximum, 95th percentile, RMS) per branch and per regime.

The report also contains the plots V5 asks for: travel time, $p_x$ and $p_z$ (true and predicted),
and the residual against offset. They stay in the local run folder, because figures are not
committed ([S-003](../decisions/S-003-data-figure-evidence-policy.md)).

## 4. Physical expectations (to be tested, not results)

From §2, on a surface with little relief:

- **Direct wave:** $p_{z,d}=(z_r-z_s)/(v_1D)$. This is close to 0 for a source and receivers near
  the surface, because the propagation is near-horizontal (V5 §4.2).
- **Refracted wave:** $p_{z,r}=\sqrt{1/v_1^2-1/v_2^2}$. This is constant along the branch for a
  horizontal refractor.

If these hold, a single C1 value cannot fit both sides of the crossover, while the two-regime C2
can. Dipping refractors, velocity gradients in the near surface, and strong relief break the
assumptions behind §2. The data-based part of Milestone 3 exists for that reason.

## 5. Obtaining $\hat p_z$ without an eikonal solver (proposal for Q-001)

V5 §11.2 selects $\hat p_z$ "through eikonal validation", which R-002 rules out here. Proposal:
derive the values from each gather's own kinematics.

1. **Near-surface velocity:** estimate $v_1$ as $1/p_x$ on the direct-wave part of the branch.
2. **Refractor velocity:** estimate $v_2$ as $1/p_x$ on the refracted part.
3. **Regime values:** $p_{z,r}=\sqrt{\max(0,\,1/v_1^2-1/v_2^2)}$, and $p_{z,d}\approx 0$ (or the
   direct-wave expression in §4 when source and receiver elevations differ).
4. **Crossover:** $u_c$ is where the trajectory's apparent slowness changes from about $1/v_1$ to
   about $1/v_2$.

This uses standard refraction relations; it needs no solver and introduces no free parameters.

**Alternatives** for M3 to compare:
- fit $\hat p_z$ to the increments of the reference times (requires reference files, Q-002);
- set $\hat p_z$ per survey in the configuration (manual, which V5 §11 discourages).

The choice is made in M3 and recorded as an R- decision.
