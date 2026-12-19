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
- §5 sets out the options for decision Q-001; M3 compared them, and
  [R-006](../decisions/R-006-vertical-slowness-model-c3b.md) selects C3b.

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

## 5. Obtaining the vertical slowness without an eikonal solver (options for Q-001)

V5 §11.2 selects $\hat p_z$ "through eikonal validation", which R-002 rules out here. The options
below derive $\hat p_z$ from each gather's own kinematics. M3 compares them in the `crossover`
experiment. From its results the owner decided Q-001: C3b
([R-006](../decisions/R-006-vertical-slowness-model-c3b.md)).

### 5.1 What M1 showed

From the [geometry_validation conclusions](../experiments/geometry_validation/README.md#conclusions-and-decisions):

- With the exact $p_z$, the signed formulation fits; the choice of $\hat p_z$ is what matters.
- $p_{z,r}=\sqrt{1/v_1^2-1/v_2^2}$ is exact for a horizontal refractor.
- $p_{z,d}=0$ fits smooth slopes but not undulating ground. There the direct-wave $p_z$ is small,
  but the large $\Delta z$ multiplies it. The direct-wave value needs as much care as the
  refracted one.

### 5.2 Parameters from the gather

Every option uses some of these, estimated along a branch:

1. **Near-surface velocity $v_1$.** In the top layer $p_x\le 1/v_1$, with equality for a
   horizontal ray (§5.3). So $\hat v_1=1/\max_j p_{x,j}$.
2. **Refractor velocity $v_2$.** $\hat v_2=1/p_x$, the median over the receivers beyond the
   crossover.
3. **Crossover $u_c$.** The start of the last run of receivers whose $p_x$ is below the midpoint
   $(1/\hat v_1+1/\hat v_2)/2$.

On a branch whose reference paths show no refracted arrival, only $\hat v_1$ is estimated. Every
receiver then lies before $u_c$, and the models that need $v_2$ are not applicable
([crossover amendment 2, deviation 1](../experiments/crossover/README.md#deviation-1-from-amendment-2)).

In M3 the $p_x$ values come from the closed-form times (analytic part) or from the reference
files (data part). There they are the reference travel-time gradient. Only on a flat branch may
they be the central difference of the reference times, since along a slope that difference also
contains $p_z$ times the slope
([R-005](../decisions/R-005-crossover-amendment-non-flat-reference.md)). How the picker obtains them without picks (for example from the slant stack, or a
first pass) is decided later, in M7 or M8.

### 5.3 A relation every option can use

At a receiver in the top layer, the eikonal equation gives $p_x^2+p_z^2=1/v_1^2$. The model of §2
satisfies it exactly for both waves:
- direct: $p_x=u/(v_1D)$, $p_z=(z_r-z_s)/(v_1D)$;
- head: $p_x=1/v_2$, $p_z=\cos\theta_c/v_1$.

This is a relation at one point, not an eikonal solver, so R-002 does not exclude it. It gives
$|p_z|$ but not its sign.

### 5.4 Options

| ID | $\hat p_z$ for the pair $j-1$, $j$ | Parameters | V5 §4.4 class |
|---|---|---|---|
| C1 | $p_{z,r}$ on the whole branch | $v_1$, $v_2$ | C1 |
| C2a | 0 before $u_c$, $p_{z,r}$ after: the first proposal of this section | $v_1$, $v_2$, $u_c$ | C2 |
| C2b | Before $u_c$, the straight direct ray's $(z_j-z_s)/(v_1D_j)$; after, $p_{z,r}$ | $v_1$, $v_2$, $u_c$ | C2, with a geometric direct-wave value |
| C3b | $\bar p_{z,j}$, the mean of C2b's values at $j-1$ and $j$. Added by [R-004](../decisions/R-004-crossover-amendment-c3b.md) after C1 and C2 failed | $v_1$, $v_2$, $u_c$ | C3, with the straight-ray geometry as its "independent physical information" |
| C3e | $\sqrt{\max(0,\,1/v_1^2-\bar p_x^2)}$ from the pair's own $\bar p_x$, with the sign of $z_j-z_s$ before $u_c$ and positive after | $v_1$, $u_c$ for the sign | C3, with §5.3 as its "independent physical information" |

**Expectations, to be tested:**
- **C2b with exact parameters** equals the exact $p_z$ of §2 on both sides of the crossover. Its
  errors come only from the parameter estimates and from where $u_c$ falls.
- **C3e** needs $u_c$ only for the sign. But it is sensitive near grazing incidence:
  $\partial p_z/\partial p_x=-p_x/p_z$ grows without bound as $p_z\to 0$. Small errors in $v_1$, or
  in the picker's $p_x$ grid, move $\hat p_z$ most on direct-wave pairs.
- **C1** fits only where the direct part of the branch has little relief (M1).

**Rules that constrain the choice:**
- **C3 comes last.** AGENTS.md (rule 4) and the M3 block in STATUS.md allow C3 only if C1 and C2
  fail. M1 already shows that C2a fails on undulating direct-wave pairs. C2b is the C2 answer to
  that failure, so C3e is held back unless C2b also fails.
- **Simplest first.** The simplest option that passes is chosen (V5 §4.4).

**Alternatives, not proposed:**
- Fit $\hat p_z$ to the increments of reference times. This needs reference files for non-flat
  gathers (Q-002). The provided flat gather has $\Delta z=0$, so it cannot identify $\hat p_z$.
- Set $\hat p_z$ per survey in the configuration. This is manual, which V5 §11 discourages.

The choice is recorded as an R- decision in M3.
