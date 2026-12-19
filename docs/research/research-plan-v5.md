# Research Plan, Version 5 (source of record)

> **About this copy.** This is Research Plan V5 as the project owner provided it on 2026-12-19. It
> is kept as the scientific source of record, and its wording is unchanged. Three things differ
> from the original:
> - the formatting was converted to Markdown;
> - the third-party illustrations were left out;
> - mathematical symbols lost when the text was copied were restored from context. They are
>   listed below.
>
> **Superseded or deferred parts.** Where a later decision conflicts with this text, the decision
> wins:
> - [R-002](../decisions/R-002-no-eikonal-no-synthetic-generation.md): this repository runs no
>   eikonal simulation and generates no synthetic waveforms; it processes provided SEG-Y gathers.
>   This affects §4.3, the $\hat p_z$ strategy in §11.2, §13.1–§13.3, the eikonal row and
>   `simulation/` in §16, Milestones 2–4 in §17, "Synthetic validation" in §19, §20.1 and §21.
>   The current milestone definitions are in [STATUS.md](../../STATUS.md).
> - [R-003](../decisions/R-003-unet-benchmark-deferred.md): the U-Net benchmark (§12, §16, §17
>   Milestone 10) is implemented later.
> - [S-002](../decisions/S-002-architecture.md): the repository layout in §16 is adapted.
>
> **Restored symbols.** These were lost in the copied text and restored from context. Please check
> them against the original.
>
> | Where | Restored |
> |---|---|
> | Introduction ("Version 4 assumed a fixed … per branch") | $\hat p_z$ |
> | §2, "Where" list | $t_j$, $p_{x,j}$ |
> | §4.2 ("one fixed … per branch") | $\hat p_z$ |
> | §4.3 ("Is … approximately constant") | $p_z$ |
> | §4.4, Model C2 "Where" list | $p_{z,d}$, $p_{z,r}$, $u_c$ |
> | §6.1, "Where" list | $b_j$, $s_j$, $L_{\max}$ |
> | §6.2 | $\kappa$, $K$ |
> | §6.3 | $C_j(t,p_x)$ |
> | §7 | $j$, $m$; $\hat p_z(u)=\hat p_z$; $x_{jm}(t,p_x)$ |
> | §9 ("If receiver … is dead") | $j$ |
> | §9.4, "Where" list | $\tau_{t,0}$, $q_t$ |
> | §10.1, "Let" list | $N$, $T$, $M$, $W_t$, $W_p$ |
> | §11.1 and §11.2 tables, cells marked † | Parameter symbols. **Least certain:** the original cells were empty |
> | §11.3 | $\theta_0$ |
> | §13.3 | $p_x^{true}$, $p_z^{true}$; "fixed-$\hat p_z$" |
> | §17, Milestone 3 | $p_x$, $p_z$ |
> | §19, "Inner DP state" | $s_j=(t_j,p_{x,j})$ |
> | §20.1 | $\hat p_z$ |
>
> Some symbols are used with two meanings in this text ($s_j$, $q$, $T$, $\hat t_j$). How the code
> tells them apart is in [notation.md](notation.md).

---

## Revised Full Research Plan: Version 5

### Elevation-Aware Automatic First-Break Picking Using Spatially Constrained Kinematic Inference

Uncertainty estimation excluded · First-break picking only · Five technical revisions incorporated

The feedback identifies five important weaknesses that should be addressed before implementation.
I agree with all five, with one additional refinement: we should not try to solve every weakness by
adding more parameters to the dynamic programming model.

The revised research should follow three principles:

- Let the eikonal experiment determine the appropriate topographic kinematics. Do not assume that
  one constant vertical slowness describes both direct and refracted arrivals.
- Define first-arrival preference explicitly. The algorithm must have a mathematical mechanism to
  favor an earlier genuine onset over a stronger later phase.
- Keep the inference model computationally manageable. Dead traces, parameter sensitivity, and
  benchmark fairness should be addressed without unnecessarily increasing the state space.

The most significant change is in the treatment of vertical slowness. Version 4 assumed a fixed
$\hat p_z$ per branch. Version 5 treats this as a hypothesis to test, not an established property of
the propagation model.

## 1. Research overview

### 1.1 Proposed title

Elevation-Aware Automatic First-Break Picking Using Spatial Waveform Coherence and Kinematic
Constraints for Seismic Refraction Data

### 1.2 Research problem

Automatic first-break picking is challenging because the earliest seismic arrival is not
necessarily the strongest or most coherent event in a shot gather.

Important challenges include:

- Low signal-to-noise ratios.
- Weak first arrivals.
- Overlapping seismic phases (shingling).
- Direct-to-refracted-wave crossover.
- Dead or malfunctioning receivers.
- Irregular receiver spacing.
- Undulating surface topography.
- Variable near-surface velocity.

This research proposes a spatially constrained first-break picker combining:

- Individual-trace onset evidence.
- Spatial waveform coherence through local slant stacking.
- Elevation-aware travel-time kinematics.
- Dynamic programming for optimal first-arrival trajectory selection.

The research does not estimate arrival-time uncertainty. Its objective is to determine the earliest
physically defensible arrival time at each receiver.

### 1.3 Central research hypothesis

> Combining individual-trace onset evidence, spatially coherent waveform evidence, and physically
> validated elevation-aware kinematic constraints can improve automatic first-break picking accuracy
> compared with conventional trace-by-trace and horizontal-only spatial picking methods.

### 1.4 Research objectives

- Develop a statistical individual-trace onset detector.
- Develop an elevation-aware local slant-stack method.
- Investigate the validity of signed topographic moveout across direct and refracted arrivals.
- Develop a dynamic programming algorithm for first-arrival trajectory selection.
- Develop a mathematical mechanism to favor earlier genuine arrivals over stronger later phases.
- Implement explicit gap-bridging for dead receivers.
- Evaluate sensitivity to algorithm parameters.
- Compare against established conventional and deep-learning methods.
- Validate the proposed picker using real seismic refraction data.

## 2. Overall methodology

The architecture remains relatively simple.

1. **Seismic input:** Shot gathers, source and receiver coordinates, sampling interval
2. **Geometry and preprocessing:** Receiver ordering, signed displacement, trace QC
3. **Waveform evidence:** Individual-trace onset + elevation-aware slant stack
4. **First-arrival kinematics:** Horizontal slowness + validated vertical moveout model
5. **Minimum-cost dynamic programming:** Viterbi trajectory selection with gap bridging
6. **First-break output:** First-arrival time or NULL

The fundamental inference state remains:

$$
\boxed{s_j=(t_j,p_{x,j})}
$$

Where:

- $t_j$: candidate first-break time.
- $p_{x,j}$: horizontal apparent slowness.

We will initially avoid introducing vertical slowness as an additional DP state.

## 3. Input data and acquisition geometry

The input remains a SEG-Y shot gather containing:

| Information | Required data |
|---|---|
| Seismic traces | Amplitude versus time |
| Sampling interval | Time sampling |
| Shot coordinates | X, Y, Z |
| Receiver coordinates | X, Y, Z |
| Trace validity | Dead/missing trace information |
| Acquisition geometry | Receiver ordering and profile direction |

For a 2D survey:

$$
\mathbf r_j=(u_j,z_j)
$$

Define horizontal and vertical displacement:

$$
\Delta u_j=u_j-u_{j-1}
$$

$$
\Delta z_j=z_j-z_{j-1}
$$

The vertical coordinate is positive upward.

Process left and right branches separately, using increasing horizontal distance outward from the
shot.

For the initial research, crossline effects and full 3D propagation are excluded.

## 4. Signed topographic kinematic model

### 4.1 Physical foundation

Travel time is a scalar field:

$$
T=T(u,z)
$$

Its local differential is:

$$
dT=\frac{\partial T}{\partial u}du+\frac{\partial T}{\partial z}dz
$$

Define:

$$
p_x=\frac{\partial T}{\partial u},\qquad p_z=\frac{\partial T}{\partial z}
$$

Therefore:

$$
\boxed{\Delta T\approx p_x\Delta u+p_z\Delta z}
$$

This formulation is physically preferable to surface arc length because it preserves the sign of
the elevation contribution.

However, the feedback identifies an important limitation: the local vertical travel-time gradient
can change along the propagation path.

### 4.2 New issue: direct and refracted arrivals

Consider a typical seismic refraction survey.

Near the source, the first arrival may be a direct wave.

At greater offsets, the first arrival may become a critically refracted wave.

These propagation regimes can have different travel-time gradients.

For example:

- Direct arrivals can have relatively small vertical gradient components for near-horizontal
  propagation.
- Refracted arrivals can have a larger vertical gradient component as rays emerge toward the
  surface.
- Complex topography and heterogeneous near-surface velocity can change the magnitude and sign of
  the local gradient.

Consequently, one fixed $\hat p_z$ per branch may fit the refracted portion while degrading the
direct-wave portion.

This is a potentially serious problem because the proposed algorithm must handle the complete
first-arrival trajectory, including the direct-to-refracted crossover.

### 4.3 New Milestone: investigate the actual eikonal gradient

Before choosing the final kinematic model, calculate the travel-time gradient from the eikonal
solution.

Given:

$$
T=T(u,z)
$$

Calculate:

$$
p_x^{true}(u,z)=\frac{\partial T}{\partial u}
$$

$$
p_z^{true}(u,z)=\frac{\partial T}{\partial z}
$$

Numerically:

$$
p_z^{true}(u,z)\approx\frac{T(u,z+\Delta z)-T(u,z-\Delta z)}{2\Delta z}
$$

Likewise:

$$
p_x^{true}(u,z)\approx\frac{T(u+\Delta u,z)-T(u-\Delta u,z)}{2\Delta u}
$$

Interpolate these gradients at the actual receiver coordinates.

**Required diagnostic plots**

Produce four plots for every synthetic topographic scenario:

- True travel time versus horizontal offset.
- True horizontal slowness versus horizontal offset.
- True vertical slowness versus horizontal offset.
- First-arrival travel-time gradient around the direct-to-refracted crossover.

The third and fourth plots are especially important.

We want to determine:

- Is $p_z$ approximately constant over the refracted portion?
- How different is it in the direct-wave portion?
- Does it change sign?
- Does the transition occur smoothly or abruptly?
- How does topographic relief affect its behavior?

> **Important numerical qualification:** The eikonal field must be sampled at the actual receiver
> positions, and the gradient must be evaluated in the propagation domain. The surface elevation
> itself should not be confused with the vertical coordinate at which the gradient is evaluated.
> Near a crossover or a nonsmooth first-arrival wavefront, finite-difference gradients may also
> require careful interpretation.

### 4.4 Revised kinematic model candidates

We will compare three versions of the proposed signed formulation.

**Model C1: Constant vertical slowness**

$$
\boxed{\Delta T=\bar p_x\Delta u+\hat p_z\Delta z}
$$

This is the simplest version.

Use it only if the eikonal experiment demonstrates that the approximation is sufficiently accurate
over the relevant arrival branch.

**Model C2: Offset-dependent vertical slowness**

$$
\boxed{\Delta T=\bar p_x\Delta u+\hat p_z(u_j)\Delta z}
$$

Here, vertical slowness varies with offset.

For the initial implementation, use a small number of regimes or a smooth low-complexity function
rather than an independent parameter at every receiver.

For example:

$$
\hat p_z(u)=
\begin{cases}
p_{z,d}, & u<u_c\\
p_{z,r}, & u\geq u_c
\end{cases}
$$

Where:

- $p_{z,d}$: direct-wave vertical slowness.
- $p_{z,r}$: refracted-wave vertical slowness.
- $u_c$: transition offset.

This is a diagnostic model, not an assumption that all real crossover transitions occur at one
sharp offset.

**Model C3: Locally varying vertical gradient**

$$
\boxed{\Delta T\approx\bar p_x\Delta u+\bar p_{z,j}\Delta z}
$$

Where:

$$
\bar p_{z,j}=\frac{p_{z,j-1}+p_{z,j}}{2}
$$

This is more flexible, but requires additional regularization or independent physical information.

It should only be introduced if C1 and C2 fail in the synthetic experiments.

**Decision rule**

| Eikonal result | Research decision |
|---|---|
| Nearly constant | Use C1 |
| Distinct direct/refracted regimes | Investigate C2 |
| Strong continuous variation | Investigate C3 |
| Highly irregular gradient | Reassess the local linear formulation |

The objective is not to select the most complicated model.

It is to identify the simplest model that accurately represents the relevant travel-time gradients.

## 5. Individual-trace onset likelihood

For each trace, compare:

$$
H_0:\text{Noise throughout the window}
$$

$$
H_1:\text{Noise before }t,\text{ signal after }t
$$

Define:

$$
\Lambda_{\text{single},j}(t)=\log\frac{P(d_j\mid H_1,t)}{P(d_j\mid H_0)}
$$

Start with a Gaussian variance-change likelihood.

This provides candidate onset evidence without requiring the largest amplitude to be the selected
first break.

Evaluate robust alternatives later if impulsive noise makes the Gaussian assumption unsuitable.

## 6. Mathematical definition of first-arrival preference

*New technical requirement*

This is one of the most important additions to Version 5.

The original formulation included:

$$
\Phi_{\text{pre},j}(t)
$$

but did not define it mathematically.

That is insufficient for implementation.

The algorithm must explicitly distinguish between:

- An early weak but genuine arrival.
- Random pre-arrival noise.
- A strong later seismic phase.

Simply maximizing onset likelihood can select the strongest later phase.

I propose a two-part solution.

### 6.1 Normalize and saturate onset evidence

First, normalize the onset score:

$$
L_j(t)=\operatorname{clip}\left(\frac{\Lambda_{\text{single},j}(t)-b_j}{s_j},-L_{\max},L_{\max}\right)
$$

Where:

- $b_j$: baseline onset score.
- $s_j$: robust score scale.
- $L_{\max}$: maximum permitted evidence magnitude.

This prevents an exceptionally strong later arrival from dominating the complete objective simply
because of its amplitude.

The stack evidence should undergo comparable normalization.

For numerical implementation, a robust scale can be estimated using the median absolute deviation
of scores in a pre-arrival noise window.

### 6.2 Define sustained earlier-onset evidence

A single noise spike should not automatically count as a first arrival.

Define a thresholded onset score:

$$
g_j(t)=\max(0,L_j(t)-\kappa)
$$

Where $\kappa$ is an onset evidence threshold.

Now define a persistence score over a short time window:

$$
G_j(t)=\frac{1}{K}\sum_{r=0}^{K-1}g_j(t-r)
$$

Here, $K$ is the number of samples in the persistence window.

This rewards sustained onset evidence rather than isolated noise spikes.

### 6.3 Define the late-pick penalty

The proposed penalty is:

$$
\boxed{\Phi_{\text{pre},j}(t)=\lambda_{\text{pre}}\sum_{\tau<t}\min(G_j(\tau),G_{\max})}
$$

This is a cumulative penalty for selecting a candidate after earlier sustained onset evidence has
already appeared.

The total unary cost becomes:

$$
\boxed{U_j(t,p_x)=-\lambda_s L_j(t)-\lambda_c C_j(t,p_x)+\Phi_{\text{pre},j}(t)}
$$

Where $C_j(t,p_x)$ is the normalized spatial coherence score.

**Why this helps**

Consider a trace containing:

*Illustrative shingling example*

| Event | Time | Character |
|---|---|---|
| First arrival | 100 ms | Weak but sustained onset evidence. |
| Later phase | 112 ms | Much stronger amplitude and energy. |

**Desired result:** The candidate at 112 ms receives a penalty because credible onset evidence
already exists around 100 ms.

### 6.4 Important safeguards

This penalty must not be allowed to force the algorithm onto random noise.

I recommend four safeguards:

- Use a persistence requirement, not a single-sample threshold.
- Normalize evidence relative to local noise.
- Require spatial or kinematic support when the individual-trace evidence is weak.
- Calibrate the onset threshold using synthetic validation data.

Also, apply the cumulative penalty over a physically plausible candidate window rather than
indefinitely across the entire trace.

### 6.5 Important limitation

This penalty is a proposed mechanism, not a proven solution.

A noise burst that persists for several samples can still trigger it.

Therefore, the shingling experiment must explicitly test:

- Increasing later-phase amplitude.
- Decreasing first-arrival amplitude.
- Increasing pre-arrival noise.
- Short impulsive noise bursts.
- Coherent noise across neighboring receivers.

If the cumulative penalty proves too sensitive, compare it against an alternative
earliest-credible-onset gate.

Do not assume the penalty improves accuracy until these experiments demonstrate it.

## 7. Elevation-aware local slant stack

The spatial evidence must use the same geometric model as the kinematic transition.

For target receiver $j$ and neighboring receiver $m$:

$$
\Delta u_{jm}=u_m-u_j
$$

$$
\Delta z_{jm}=z_m-z_j
$$

The predicted relative moveout is:

$$
\boxed{\Delta t_{jm}=p_x\Delta u_{jm}+\hat p_z(u)\Delta z_{jm}}
$$

For the constant model, $\hat p_z(u)=\hat p_z$.

For the offset-dependent model, use the corresponding local or segment-specific value.

The local stack is:

$$
S_j(t,p_x)=\frac{\sum_{m\in\mathcal N(j)}w_{jm}d_m(t+\Delta t_{jm})}{\sum_{m\in\mathcal N(j)}w_{jm}}
$$

The implementation must verify the time-shift sign using a synthetic event with known moveout.

### 7.1 Leave-one-out stacking

Exclude the target trace:

$$
m\neq j
$$

This prevents self-reinforcement.

### 7.2 Raw and envelope stacking

Compare:

- Raw-waveform stacking.
- Envelope stacking.

Raw stacking should preserve phase coherence.

Envelope stacking may be more tolerant of phase differences and timing jitter.

### 7.3 Spatial coherence score

The stack should not simply maximize amplitude.

Use a normalized coherence measure, for example:

$$
C_j(t,p_x)=\frac{\left|\sum_m w_{jm}x_{jm}(t,p_x)\right|^2}{\left(\sum_m w_{jm}\right)\left(\sum_m w_{jm}|x_{jm}(t,p_x)|^2\right)+\epsilon}
$$

Where $x_{jm}(t,p_x)$ represents the aligned waveform samples.

This type of normalized coherence score helps prevent a large-amplitude trace from dominating the
spatial evidence.

It must still be tested against correlated noise and coherent later phases.

The final combined unary cost is:

$$
\boxed{U_j(t,p_x)=-\lambda_sL_j(t)-\lambda_cC_j(t,p_x)+\Phi_{\text{pre},j}(t)}
$$

## 8. Kinematic transition cost

For adjacent receivers:

$$
\hat t_j=t_{j-1}+\frac{p_{x,j-1}+p_{x,j}}{2}\Delta u_j+\bar p_{z,j}\Delta z_j
$$

Define:

$$
e_{t,j}=t_j-\hat t_j
$$

$$
e_{p,j}=p_{x,j}-p_{x,j-1}
$$

Use normalized residuals:

$$
r_{t,j}=\frac{e_{t,j}}{\tau_t}
$$

$$
r_{p,j}=\frac{e_{p,j}}{\tau_p}
$$

The transition energy becomes:

$$
\boxed{\Psi(s_{j-1},s_j)=\rho_{\delta_t}(r_{t,j})+\lambda_p\rho_{\delta_p}(r_{p,j})}
$$

The Huber function is retained because it allows occasional larger deviations without imposing an
infinitely strong smoothness constraint.

### 8.1 Direct-to-refracted crossover

The apparent slowness should not be forced to remain constant.

A first-arrival trajectory may change slope when the dominant propagation mechanism changes.

Therefore:

- Keep the horizontal slowness as a DP state.
- Use a robust continuity penalty.
- Allow larger changes when supported by waveform evidence.
- Test crossover behavior explicitly.

The DP should not force a smooth trajectory at the expense of selecting the wrong first arrival.

## 9. Dead receivers and explicit gap bridging

*New algorithm requirement*

The feedback correctly identifies a problem in the previous architecture.

If receiver $j$ is dead, the ordinary recursion:

$$
j-1\rightarrow j\rightarrow j+1
$$

cannot rely on its waveform evidence.

We need an explicit mechanism for bridging missing observations.

### 9.1 Separate geometry from observation validity

The receiver geometry must remain intact even when a trace is dead.

Maintain a QC mask:

$$
q_j=
\begin{cases}
1 & \text{Valid trace}\\
0 & \text{Dead or unusable trace}
\end{cases}
$$

Do not delete dead receiver coordinates from the acquisition geometry.

### 9.2 Neutral unary cost

For a dead receiver:

$$
\boxed{U_j(s_j)=0\quad\text{if }q_j=0}
$$

This assumes that valid unary costs have been normalized to a consistent baseline.

A neutral unary cost means that the receiver contributes no waveform preference. Its possible
arrival time is determined by the kinematic connections to neighboring observations.

It does not mean the trace has been successfully picked.

### 9.3 Gap-bridging transition

There are two implementation options.

**Option A: Retain all receivers**

Keep dead receivers in the DP lattice with neutral unary costs.

This allows the algorithm to interpolate a trajectory through the missing receiver.

**Option B: Skip invalid receivers**

Connect the previous valid receiver directly to the next valid receiver:

$$
j-1\rightarrow j+1
$$

Then use:

$$
\Delta u=u_{j+1}-u_{j-1}
$$

$$
\Delta z=z_{j+1}-z_{j-1}
$$

The transition must use the actual displacement, not the nominal receiver spacing.

For the first implementation, I recommend Option A because it preserves the original geometry and
gives a straightforward mapping between DP states and receiver IDs.

Option B can be an optimization later.

### 9.4 Gap-dependent timing tolerance

The timing tolerance must account for the distance between valid observations.

A useful initial model is:

$$
\boxed{\tau_t(\Delta u)=\sqrt{\tau_{t,0}^{\,2}+q_t\Delta u}}
$$

Where:

- $\tau_{t,0}$: baseline timing tolerance.
- $q_t$: timing-model discrepancy per unit horizontal distance.

This is a variance-like scaling model, not an uncertainty estimate for the final pick.

It allows a larger timing residual across longer receiver gaps.

However, it should be calibrated using synthetic missing-receiver experiments.

Do not assume that every type of model error grows exactly with the square root of distance.

The slowness continuity penalty should also be relaxed over gaps, for example:

$$
\tau_p(n_{\text{gap}})=\tau_{p,0}\sqrt{n_{\text{gap}}+1}
$$

This is an initial practical scaling rule to test, not a universal physical law.

### 9.5 Final output handling

Even if the DP reconstructs a plausible trajectory through a dead receiver:

$$
\boxed{\text{Output}_j=\text{NULL}\quad\text{if }q_j=0}
$$

This distinction is important:

- The DP can use a receiver position to bridge the trajectory.
- The system must not report an observed first break for a dead trace.

Also define a maximum bridge length. If too many consecutive receivers are missing, the trajectory
may become insufficiently constrained. Those gaps should be flagged rather than automatically
interpolated.

## 10. Dynamic programming and first-break selection

The state remains:

$$
s_j=(t_j,p_{x,j})
$$

The total energy is:

$$
E(\mathbf s)=\sum_j U_j(s_j)+\sum_{j=2}^{N}\Psi(s_{j-1},s_j)
$$

Find:

$$
\boxed{\mathbf s^*=\arg\min_{\mathbf s}E(\mathbf s)}
$$

Use Viterbi recursion:

$$
V_1(s_1)=U_1(s_1)
$$

$$
\boxed{V_j(s_j)=U_j(s_j)+\min_{s_{j-1}}\left[V_{j-1}(s_{j-1})+\Psi(s_{j-1},s_j)\right]}
$$

Store the minimizing predecessor and backtrack.

The resulting sequence is:

$$
(t_1^*,t_2^*,\ldots,t_N^*)
$$

This is the minimum-cost trajectory, not necessarily the globally earliest possible sequence of
times.

That distinction matters: the algorithm must select the earliest physically supported phase, not
simply minimize all travel times regardless of waveform evidence.

### 10.1 Computational complexity

Let:

- $N$: number of receivers.
- $T$: number of candidate time samples.
- $M$: number of horizontal slowness states.
- $W_t$: number of allowed predecessor time states.
- $W_p$: number of allowed predecessor slowness states.

The approximate banded transition complexity is:

$$
O(NTMW_tW_p)
$$

This is suitable for implementation using NumPy and Numba, provided candidate windows and
transition bands are reasonably restricted.

## 11. Hyperparameter management and sensitivity analysis

*New experimental requirement*

The feedback identifies a genuine publication risk: too many freely adjustable parameters can make
the method appear dependent on manual tuning.

The solution is to separate parameters into three categories.

### 11.1 Parameter classification

| Category | Parameters | Treatment |
|---|---|---|
| Signal processing | Filter band, envelope window | Fixed by acquisition/data characteristics |
| Detection | $\kappa$, $K$, $\lambda_{\text{pre}}$ † | Calibrated on synthetic validation |
| Kinematics | $\tau_t$, $\tau_p$, $\hat p_z$ † | Physically constrained and validated |
| Geometry | Stack aperture, neighborhood weights | Defined from receiver spacing |
| QC | Dead-trace criteria, maximum gap | Defined by trace quality and acquisition |

† Restored; the original cells were empty after copying.

Not every parameter should be independently optimized.

For example:

- Stack weights can use a predefined distance-based kernel.
- Huber cutoffs can initially be fixed.
- The slant-stack aperture can be expressed in meters rather than a fixed number of traces.
- Timing tolerance can be expressed in relation to sampling interval and receiver spacing.

This reduces arbitrary tuning.

### 11.2 Recommended parameter strategy

I would initially use:

| Parameter | Initial strategy |
|---|---|
| $\lambda_s$ † | Normalize single-trace evidence |
| $\lambda_c$ † | Normalize coherence evidence |
| $\lambda_{\text{pre}}$ † | Calibrate on shingling experiments |
| $\kappa$ † | Noise-relative onset threshold |
| $K$ † | Short persistence window |
| $\tau_t$ † | Sampling and gap-dependent tolerance |
| $\tau_p$ † | Apparent-slowness continuity scale |
| $\lambda_p$ † | Fixed during initial experiments |
| $\delta_t$, $\delta_p$ † | Fixed Huber thresholds initially |
| $\hat p_z$ † | Selected through eikonal validation |
| Stack aperture | Fixed physical distance |

† Restored; the original cells were empty after copying.

The important principle is to avoid tuning every parameter independently for every gather.

### 11.3 Sensitivity experiment

Add a sensitivity sweep to the synthetic validation stage.

For each important parameter, test:

$$
0.5\theta_0,\quad 0.75\theta_0,\quad \theta_0,\quad 1.25\theta_0,\quad 1.5\theta_0
$$

Where $\theta_0$ is the selected baseline value.

Evaluate:

- MAE.
- RMSE.
- Percentage within one sample.
- Percentage of late-phase picks.
- Picking coverage.
- Runtime.

For interactions between parameters, use a small factorial or Latin hypercube experiment rather
than an exhaustive Cartesian search.

### 11.4 Generalization experiment

This is particularly important.

Use:

- Training/development synthetic models for selecting parameters.
- Separate validation models for parameter selection.
- Independent test models for final evaluation.

The test set should include different velocity contrasts, topographic profiles, and receiver
configurations.

Once parameters are selected, freeze them.

The final real-data evaluation should use the same configuration without per-gather manual
adjustment, apart from explicitly documented acquisition-dependent preprocessing.

The desired result is a picker that works with a stable global configuration.

## 12. Benchmark comparisons

The benchmark set remains:

| Method | Role |
|---|---|
| STA/LTA | Conventional energy-ratio detection |
| AIC | Statistical onset detection |
| Slant-stack-only | Spatial coherence baseline |
| 2D U-Net | Deep-learning baseline |

Also compare:

- Single-trace onset detection.
- Horizontal-only slant stacking.
- Signed elevation-aware slant stacking.
- Full kinematic DP.

### 12.1 U-Net benchmark fairness

The feedback correctly identifies the synthetic-to-real domain shift problem.

A U-Net trained exclusively on synthetic waveforms may not generalize to real field data because of
differences in:

- Source wavelets.
- Noise spectrum.
- Receiver coupling.
- Instrument response.
- Acquisition geometry.
- Geological complexity.

Therefore, revise the benchmarking protocol.

**Synthetic evaluation: primary U-Net comparison**

- Train on synthetic training gathers.
- Tune on synthetic validation gathers.
- Evaluate on independent synthetic test gathers.
- Use identical ground-truth first-arrival definitions.

**Real-data evaluation: conditional comparison**

- Compare the proposed method against STA/LTA and AIC.
- Include U-Net only if real-data training or fine-tuning is available.
- Keep a separate real-data test set with manually verified picks.

If real training labels are available, split by survey or acquisition area rather than randomly
splitting individual traces.

This avoids leakage between neighboring traces from the same acquisition.

If sufficient labels are unavailable, explicitly limit the U-Net comparison to synthetic
experiments.

Do not present a synthetic-trained U-Net's poor field performance as evidence that the proposed
method is superior.

## 13. Synthetic experiment design

The synthetic study now has four main purposes:

- Validate the topographic kinematic approximation.
- Validate first-arrival detection under shingling.
- Validate dynamic programming across missing receivers and crossovers.
- Demonstrate stable performance under parameter variation.

### 13.1 Eikonal simulation

Use:

- scikit-fmm.
- PyKonal.

Construct a 2D velocity model with irregular topography.

Generate travel-time fields and interpolate travel times at actual source and receiver positions.

Use the resulting travel-time field to generate synthetic first-arrival waveforms.

### 13.2 Topographic models

- **A. Flat terrain:** Baseline behavior.
- **B. Uniform slope:** Signed moveout.
- **C. Undulating terrain:** Variable elevation gradients.
- **D. Ridge and valley:** Strong relief.

Vary:

- Near-surface velocity.
- Refractor velocity.
- Velocity contrast.
- Weathered-layer thickness.
- Refractor dip.
- Source position.
- Receiver spacing.

### 13.3 Direct-to-refracted crossover experiment

This becomes a dedicated experiment.

For every model:

- Generate the eikonal travel-time field.
- Identify the first-arrival trajectory.
- Determine where direct and refracted arrivals dominate.
- Calculate $p_x^{true}$ and $p_z^{true}$.
- Compare C1, C2, and C3.
- Evaluate whether the kinematic transition follows the actual first-arrival curve.

Produce plots of:

- True and predicted travel times.
- True and predicted horizontal gradients.
- True and predicted vertical gradients.
- Kinematic residual versus offset.

This experiment determines whether the fixed-$\hat p_z$ approximation is acceptable.

### 13.4 Shingling experiment

Construct traces containing a weak first arrival followed by a stronger later event.

Vary the amplitude ratio:

$$
R_A=\frac{A_{\text{later}}}{A_{\text{first}}}
$$

Test multiple ratios, including cases where the later phase is substantially stronger.

Measure the percentage of picks that correctly identify the first arrival.

Also evaluate the effect of the proposed cumulative first-arrival penalty.

### 13.5 Dead-receiver experiment

Introduce:

- One isolated dead receiver.
- Two consecutive dead receivers.
- Several consecutive dead receivers.
- Randomly distributed dead receivers.

Evaluate:

- Accuracy at valid receivers surrounding the gaps.
- Number of incorrect picks after a gap.
- Whether the DP maintains a plausible trajectory.
- Whether dead traces are correctly exported as NULL.

### 13.6 Additional experiments

| Experiment | Main purpose |
|---|---|
| Increasing random noise | Detection robustness |
| Weak first arrivals | Onset evidence |
| Strong later phases | First-arrival preference |
| Refractor crossover | Slowness transition |
| Variable spacing | Geometry robustness |
| Static jitter | Stack robustness |
| Undulating relief | Elevation awareness |
| Strong relief | Model validity limits |
| Parameter sweep | Hyperparameter robustness |

## 14. Evaluation metrics

Uncertainty-related metrics remain excluded.

### 14.1 First-break accuracy

$$
MAE=\frac{1}{N}\sum_j|\hat t_j-t_j^{true}|
$$

$$
RMSE=\sqrt{\frac{1}{N}\sum_j(\hat t_j-t_j^{true})^2}
$$

Also report:

- Median absolute error.
- Percentage within one sample.
- Percentage within two samples.
- Percentage within a predefined time tolerance.

### 14.2 Picking coverage

$$
Coverage=\frac{N_{\text{accepted}}}{N_{\text{total}}}
$$

Report coverage alongside accuracy.

### 14.3 First-arrival identification rate

This is especially important:

$$
\boxed{FAR=\frac{N_{\text{correct first-arrival picks}}}{N_{\text{accepted picks}}}}
$$

Here, FAR means first-arrival identification rate, not false alarm rate.

Also report the proportion of accepted picks that select a later phase.

This directly measures the algorithm's ability to solve the shingling problem.

### 14.4 Topographic performance

Evaluate:

- MAE versus local slope.
- MAE versus total elevation variation.
- MAE versus receiver spacing.
- MAE versus direct/refracted transition.
- Picking coverage versus relief.

### 14.5 Runtime

Measure:

- Single-trace likelihood calculation.
- Slant-stack computation.
- Dynamic programming.
- Total runtime per gather.
- Memory consumption.

## 15. Downstream tomography

The final output remains:

| Field | Description |
|---|---|
| Shot ID | Source identifier |
| Receiver ID | Receiver identifier |
| Shot coordinates | X, Y, Z |
| Receiver coordinates | X, Y, Z |
| First-break time | Selected arrival time |
| Validity | Accepted or NULL |

Preserve the actual shot and receiver elevations.

Do not apply automatic elevation statics.

The travel-time inversion must use the actual acquisition geometry.

Uncertainty-based weighting is excluded from this research version.

## 16. Implementation architecture

The technology stack remains Python.

| Component | Technology |
|---|---|
| SEG-Y input | ObsPy |
| Numerical computation | NumPy |
| Signal processing | SciPy |
| Eikonal simulation | scikit-fmm / PyKonal |
| Dynamic programming | NumPy + Numba |
| Deep-learning benchmark | PyTorch |
| Visualization | Matplotlib |
| Experiment management | YAML + Python |

### Revised project structure

```text
first-arrival-research/
│
├── data/
│   ├── synthetic/
│   ├── real/
│   └── processed/
│
├── src/
│   ├── io/
│   │   ├── segy_reader.py
│   │   └── geometry.py
│   │
│   ├── simulation/
│   │   ├── velocity_model.py
│   │   ├── topography.py
│   │   ├── eikonal_solver.py
│   │   ├── travel_time_gradient.py
│   │   └── waveform_generator.py
│   │
│   ├── preprocessing/
│   │   ├── filtering.py
│   │   ├── trace_qc.py
│   │   └── envelope.py
│   │
│   ├── likelihood/
│   │   ├── single_trace.py
│   │   ├── onset_persistence.py
│   │   ├── signed_slant_stack.py
│   │   └── onset_combination.py
│   │
│   ├── kinematics/
│   │   ├── horizontal_moveout.py
│   │   ├── arc_length_moveout.py
│   │   ├── signed_moveout.py
│   │   └── vertical_slowness.py
│   │
│   ├── inference/
│   │   ├── state_space.py
│   │   ├── transitions.py
│   │   ├── gap_bridging.py
│   │   ├── viterbi.py
│   │   └── backtracking.py
│   │
│   ├── picking/
│   │   ├── first_break.py
│   │   └── pick_validation.py
│   │
│   └── evaluation/
│       ├── accuracy.py
│       ├── coverage.py
│       ├── shingling.py
│       ├── topography.py
│       ├── sensitivity.py
│       └── runtime.py
│
├── benchmarks/
│   ├── sta_lta.py
│   ├── aic.py
│   ├── slant_stack.py
│   └── unet/
│
├── experiments/
│   ├── geometry_validation/
│   ├── flat_topography/
│   ├── uniform_slope/
│   ├── undulating_topography/
│   ├── crossover/
│   ├── shingling/
│   ├── dead_receivers/
│   └── parameter_sensitivity/
│
├── configs/
│   └── baseline.yaml
│
└── notebooks/
    ├── 01_geometry_validation.ipynb
    ├── 02_eikonal_gradients.ipynb
    ├── 03_waveform_generation.ipynb
    ├── 04_signed_slant_stack.ipynb
    ├── 05_viterbi_picking.ipynb
    └── 06_evaluation.ipynb
```

## 17. Revised implementation roadmap

I would now divide the work into three phases.

### Phase 1: Establish the physics

*Highest priority*

- **Milestone 1: Geometry validation.** Implement horizontal, arc-length, and signed moveout.
  Deliverable: Analytical comparison of travel-time increments.
- **Milestone 2: Eikonal simulation.** Build flat, sloping, undulating, and ridge/valley velocity
  models. Deliverable: Ground-truth travel-time fields.
- **Milestone 3: Eikonal gradient analysis.** Calculate $p_x$ and $p_z$ along receiver positions.
  Compare direct and refracted portions. Deliverable: Evidence supporting C1, C2, or C3.

### Phase 2: Develop the picker

- **Milestone 4: Synthetic waveform generation.** Generate first arrivals, later phases, and noise.
  Deliverable: Synthetic shot gathers.
- **Milestone 5: Single-trace onset detection.** Implement and validate onset likelihood.
  Deliverable: Individual-trace onset scores.
- **Milestone 6: First-arrival preference.** Implement normalized evidence, persistence, and
  cumulative late-pick penalty. Deliverable: Shingling test results.
- **Milestone 7: Elevation-aware slant stack.** Implement signed geometric alignment and normalized
  coherence. Deliverable: Spatial onset evidence.
- **Milestone 8: Kinematic DP and gap bridging.** Implement Viterbi, crossover handling, and
  dead-receiver bridging. Deliverable: Complete first-break picker.

### Phase 3: Establish research validity

- **Milestone 9: Synthetic performance and sensitivity.** Test noise, shingling, crossovers,
  missing receivers, and parameter stability. Deliverable: Frozen algorithm configuration.
- **Milestone 10: Benchmarking.** Compare STA/LTA, AIC, slant stacking, and appropriately trained
  U-Net. Deliverable: Quantitative benchmark results.
- **Milestone 11: Real seismic validation.** Compare against manually verified first breaks.
  Deliverable: Field-data performance assessment.
- **Milestone 12: Scientific analysis and publication.** Analyze limitations, ablations, runtime,
  and generalization. Deliverable: Research manuscript.

## 18. Expected scientific contributions

The research now has three primary contributions.

### Contribution 1: Elevation-aware spatial waveform coherence

A local slant-stack formulation that uses signed horizontal and vertical displacement to align
neighboring seismic traces.

### Contribution 2: Physically constrained first-arrival trajectory

A kinematic formulation validated against eikonal travel-time gradients, with particular attention
to direct and refracted arrivals.

### Contribution 3: Spatially constrained automatic first-break determination

A minimum-cost dynamic programming framework that combines:

- Individual-trace onset evidence.
- Spatial coherence.
- First-arrival preference.
- Horizontal apparent-slowness continuity.
- Gap-aware kinematic constraints.

The output is a first-break time or NULL for every receiver.

## 19. Final research scope: Version 5

| Component | Decision |
|---|---|
| Input | SEG-Y shot gathers |
| Geometry | Actual source and receiver coordinates |
| Elevation | Explicitly included |
| Horizontal displacement | Signed-profile convention |
| Vertical displacement | Signed |
| Surface arc length | Benchmark only |
| Single-trace onset | Included |
| Slant stack | Elevation-aware |
| First-arrival penalty | Explicit cumulative persistence-based penalty |
| Inner DP state | $s_j=(t_j,p_{x,j})$ |
| Vertical slowness | Validated through eikonal experiments |
| Vertical model | C1, C2, or C3 depending on results |
| Transition | Signed topographic kinematics |
| Transition cost | Huber residuals |
| Inference | Viterbi / minimum-cost DP |
| Dead receivers | Neutral unary cost + gap bridging |
| First-break selection | Optimal trajectory |
| Uncertainty estimation | Excluded |
| Posterior calibration | Excluded |
| Elevation statics | Excluded |
| Synthetic validation | 2D eikonal |
| Parameter sensitivity | Included |
| Benchmarks | STA/LTA, AIC, slant stack, U-Net |
| Final output | First-break time or NULL |

## 20. My final recommendations

There are four things I would prioritize before implementing the complete picker.

**1. Make the eikonal gradient experiment the first scientific decision.**

Do not immediately implement fixed $\hat p_z$.

Plot the actual vertical travel-time gradient against offset for direct and refracted arrivals.

This will tell us whether C1 is sufficient or whether we need C2.

**2. Treat the first-arrival penalty as an experimental hypothesis.**

The cumulative persistence-based penalty is a reasonable starting formulation, but it can still
mistake sustained noise for an arrival.

Test it independently before integrating it into the complete DP.

**3. Keep the first implementation small.**

Do not implement C1, C2, C3, all stacking methods, and all benchmarks simultaneously.

Start with:

- Flat velocity model.
- Flat surface.
- One shot.
- 20–50 receivers.
- Known first-arrival times.
- One direct arrival and one refracted arrival.

Then introduce complexity incrementally.

**4. Freeze parameters before real-data evaluation.**

A successful research result should demonstrate that the method does not require extensive manual
parameter adjustment for every shot gather.

## 21. The immediate next experiment

I would make this your first actual coding task.

### Experiment 01: Eikonal travel-time gradient validation

*Start here*

**Objective**

Determine whether vertical slowness can reasonably be approximated as constant across a
direct-to-refracted first-arrival trajectory.

**Input**

- 2D two-layer velocity model.
- Flat surface initially.
- One source.
- 50 receivers.
- Known source and receiver elevations.

**Calculations**

- Solve the eikonal equation.
- Extract travel times at receiver locations.
- Calculate horizontal travel-time gradients.
- Calculate vertical travel-time gradients.
- Identify the direct-to-refracted crossover.
- Fit C1 and C2.
- Compare predicted versus actual travel-time increments.

**Required plots**

1. Travel time vs offset
2. Horizontal slowness
3. Vertical slowness
4. Kinematic residual

**Success criterion**

Determine the simplest kinematic formulation that predicts eikonal travel-time increments accurately
across both direct and refracted arrivals.

My overall assessment: Version 5 is a stronger research proposal than Version 4 because it no longer
treats constant vertical slowness as an established physical assumption. It also gives the
first-arrival preference a concrete mathematical formulation and addresses missing observations
explicitly.

One important boundary remains: the eikonal gradient experiment validates the kinematic
approximation, not the complete first-break picker. We will still need independent waveform
experiments to demonstrate that the algorithm selects the true earliest arrival rather than a
stronger later phase.

I would not add further algorithmic complexity until these experiments establish where the current
formulation succeeds and fails.
