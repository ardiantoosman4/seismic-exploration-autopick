# Notation, units and sign conventions

This is the single home for symbols, units, sign conventions, the time origin and the names used
in code. The definitions follow [Research Plan V5](research-plan-v5.md); the conventions follow
decision [S-004](../decisions/S-004-conventions.md).

## Units, signs and time

- **Units.** Code uses SI units: m, s, m/s, s/m. Files store times in milliseconds.
- **Coordinates** are projected coordinates in metres, as stored in the SEG-Y headers.
- **Elevation** $z$ is positive upward, in metres.
- **Profile coordinate.** Each receiver and the source get a coordinate along the 2D line, in
  metres. Field coordinates (X, Y) are projected onto the line that best fits the receivers
  (least squares). The coordinate increases in the direction of increasing receiver order and is
  0 at the receiver with the lowest ID. Signed offsets in plots and reports use this coordinate.
- **Branches.** Receivers on each side of the shot form a branch, and each branch is processed
  outward from the shot (V5 §3). Within a branch, V5's $u_j$ is the **horizontal distance from the
  shot**, so $\Delta u_j=u_j-u_{j-1}>0$ and $p_x\geq 0$ on both branches. One slowness grid serves
  both branches. A receiver at zero horizontal offset belongs to neither branch for now (Q-006 in
  [STATUS.md](../../STATUS.md)).
- **Vertical displacement** $\Delta z_j=z_j-z_{j-1}$ is taken in processing order. It is positive
  when receiver $j$ is higher than the receiver before it.
- **Vertical slowness** $p_z=\partial T/\partial z$. It is positive when travel time grows with
  elevation, as it does for refracted arrivals that emerge upward.
- **Time** is measured from the source origin time ($t=0$ at the shot), never from the first sample
  of a trace. The SEG-Y delay recording time gives the time of the first sample, which is negative
  when recording starts before the shot.

## Symbols

| Symbol | Meaning | Unit | Code name | V5 |
|---|---|---|---|---|
| $u_j$ | Horizontal distance of receiver $j$ from the shot, within its branch | m | `u` | §3 |
| $z_j$ | Receiver elevation | m | `z` | §3 |
| $\Delta u_j$, $\Delta z_j$ | Displacement from the previous receiver in the branch | m | `du`, `dz` | §3 |
| $\Delta u_{jm}$, $\Delta z_{jm}$ | Displacement from target receiver $j$ to neighbour $m$ | m | `du_jm`, `dz_jm` | §7 |
| $T(u,z)$ | First-arrival travel time | s | `travel_time` | §4.1 |
| $p_x$, $p_z$ | Horizontal and vertical travel-time gradients (slownesses) | s/m | `px`, `pz` | §4.1 |
| $\bar p_x$ | Mean of $p_x$ at two adjacent receivers | s/m | `px_mean` | §4.4, §8 |
| $\hat p_z$, $\hat p_z(u)$ | Vertical slowness used by the moveout model (C1: constant; C2: by offset) | s/m | `pz_model` | §4.4 |
| $p_{z,d}$, $p_{z,r}$ | C2 regime values: direct and refracted | s/m | `pz_direct`, `pz_refracted` | §4.4 |
| $u_c$ | C2 transition (crossover) distance | m | `u_crossover` | §4.4 |
| $\bar p_{z,j}$ | C3 mean of local vertical slownesses | s/m | `pz_mean` | §4.4, §8 |
| $v_1$, $v_2$ | Near-surface and refractor velocity (used in [kinematics.md](kinematics.md), not in V5) | m/s | `v1`, `v2` | — |
| $d_j(t)$ | Trace samples of receiver $j$ | data units | `trace` | §5 |
| $\Lambda_{\text{single},j}(t)$ | Single-trace onset log-likelihood ratio | — | `onset_llr` | §5 |
| $L_j(t)$ | Normalized, clipped onset score | — | `onset_score` | §6.1 |
| $b_j$ | Baseline onset score | — | `score_baseline` | §6.1 |
| $s_j$ (in §6.1) | Robust score scale | — | `score_scale` | §6.1 |
| $L_{\max}$ | Maximum evidence magnitude | — | `score_max` | §6.1 |
| $g_j(t)$, $\kappa$ | Thresholded onset score and its threshold | — | `onset_excess`, `onset_threshold` | §6.2 |
| $G_j(t)$, $K$ | Persistence score and window length | —, samples | `persistence`, `persistence_samples` | §6.2 |
| $\Phi_{\text{pre},j}(t)$, $\lambda_{\text{pre}}$, $G_{\max}$ | Late-pick penalty, its weight and cap | — | `late_pick_penalty`, `weight_pre`, `persistence_max` | §6.3 |
| $S_j(t,p_x)$ | Local slant stack | data units | `stack` | §7 |
| $C_j(t,p_x)$ | Normalized spatial coherence, in $[0,1]$ | — | `coherence` | §7.3 |
| $\mathcal N(j)$, $w_{jm}$ | Stack neighbourhood and weights ($m\neq j$) | —, — | `neighbours`, `weights` | §7 |
| $x_{jm}(t,p_x)$, $\epsilon$ | Aligned waveform samples; stabilizer | —, — | `aligned`, `eps` | §7.3 |
| $U_j(t,p_x)$, $\lambda_s$, $\lambda_c$ | Unary cost and its weights | — | `unary_cost`, `weight_single`, `weight_coherence` | §6.3, §7.3 |
| $s_j=(t_j,p_{x,j})$ | DP state | (s, s/m) | `state` | §2, §10 |
| $\hat t_j$ (in §8) | Time predicted by the transition model | s | `predicted_time` | §8 |
| $e_{t,j}$, $e_{p,j}$ | Time and slowness transition residuals | s, s/m | `time_residual`, `slowness_residual` | §8 |
| $\tau_t$, $\tau_p$ | Residual scales | s, s/m | `time_scale`, `slowness_scale` | §8 |
| $\rho_\delta$, $\delta_t$, $\delta_p$ | Huber function and thresholds | — | `huber`, `huber_time`, `huber_slowness` | §8 |
| $\lambda_p$ | Slowness-continuity weight | — | `weight_slowness` | §8 |
| $\Psi(s_{j-1},s_j)$ | Transition cost | — | `transition_cost` | §8 |
| $q_j$ | QC mask: 1 valid, 0 dead or unusable | — | `valid` (bool) | §9.1 |
| $\tau_{t,0}$, $q_t$ | Baseline timing tolerance; discrepancy per unit distance | s, s²/m | `time_scale_0`, `gap_timing_rate` | §9.4 |
| $\tau_{p,0}$, $n_{\text{gap}}$ | Baseline slowness tolerance; number of dead receivers in a gap | s/m, — | `slowness_scale_0`, `n_gap` | §9.4 |
| $E$, $V_j$ | Total energy; Viterbi value function | — | `energy`, `value` | §10 |
| $N$, $T$ (in §10.1), $M$ | Number of receivers, candidate times, slowness states | — | `n_receivers`, `n_times`, `n_slowness` | §10.1 |
| $W_t$, $W_p$ | Transition band widths (predecessor states) | — | `band_time`, `band_slowness` | §10.1 |
| $\theta_0$ | Baseline value of a parameter in sensitivity sweeps | — | — | §11.3 |
| $\hat t_j$ (in §14), $t_j^{true}$ | Picked time; reference time | s | `pick_time`, `reference_time` | §14.1 |
| $R_A$ | Later-phase to first-arrival amplitude ratio | — | `amplitude_ratio` | §13.4 |
| FAR | First-arrival identification rate (not false-alarm rate) | — | `first_arrival_rate` | §14.3 |

The Huber function is not written out in V5. The standard definition is used:

$$
\rho_\delta(r)=
\begin{cases}
\tfrac12 r^2, & |r|\le\delta\\
\delta\left(|r|-\tfrac12\delta\right), & |r|>\delta
\end{cases}
$$

## Symbols with two meanings in V5

V5's text is left unchanged. The code keeps the two meanings apart with these names:

| Symbol | Meaning 1 → code name | Meaning 2 → code name |
|---|---|---|
| $s_j$ | DP state (§2, §10) → `state` | Robust score scale (§6.1) → `score_scale` |
| $q$ | QC mask $q_j$ (§9.1) → `valid` | Gap timing rate $q_t$ (§9.4) → `gap_timing_rate` |
| $T$ | Travel-time field (§4) → `travel_time` | Number of candidate times (§10.1) → `n_times` |
| $\hat t_j$ | Predicted transition time (§8) → `predicted_time` | Picked time (§14.1) → `pick_time` |
