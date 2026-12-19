# R-005: crossover amendment: non-flat provided gathers, scored with the reference slowness

| Type | Status | Date | Decided by |
|---|---|---|---|
| Research | Accepted | 2026-12-19 | Project owner |

## Context

M3's data criterion asks for the residual between predicted and reference increments on provided
gathers, per branch. The only such gather was flat, where every model predicts the same
increments (Q-002). forward-modelling-seismic now writes reference first breaks for non-flat
models, from its independent travel-time solver (its Phase 11). The first is
`topo_dip_undulating`, with an undulating surface (±25 m over 1500 m) and a dipping refractor.

The `crossover` design takes $p_x$ on a provided gather as the central difference of the
reference times. V5 defines $p_x=\partial T/\partial u$ at fixed $z$ (§4.1). Along a surface
that is not flat, the slope of the times is $p_x+p_z\,\mathrm dz/\mathrm du$. So the predicted
increment $\bar p_x\Delta u_j+\hat p_z\Delta z_j$ counts the topography twice. A check run on
`topo_dip_undulating` showed it. Its numbers are not evidence, so none are quoted here:
- C2a, which sets $\hat p_z=0$ on direct pairs, fit best, far below the threshold. With
  $\hat p_z=0$ the prediction only re-adds the reference times.
- $\hat v_1$ came out low, as the slope of the times along a slope exceeds $p_x$.
- On the right branch, where every first arrival is direct, the estimate found a crossover.

## Decision

1. **Amendment 2 of `crossover`:** provided gathers become a list. The flat gather stays, with
   its file unchanged. `topo_dip_undulating` is added.
2. **$p_x$ on a provided gather comes from the reference file**, from optional columns with the
   gradient of the first-arrival time at each receiver: $\partial T/\partial x$ and
   $\partial T/\partial z$ ($z$ the elevation, positive up). forward-modelling-seismic computes
   them with its solver. On a branch, $p_x=\pm\partial T/\partial x$, with the sign that makes it
   $\partial T/\partial u$ ($u$ grows away from the shot). The central difference of the times
   is allowed only on a branch whose receivers all share one elevation, where it is $p_x$.
   Elsewhere sepick refuses the branch and says which columns the file needs.
3. **Regimes on a provided gather come from the reference file's path column** when it has one:
   - direct pairs: both receivers' first arrivals are direct, split into straight and along the
     surface;
   - refracted pairs: both are refracted;
   - crossover pairs: one is direct, the other refracted.

   A pair with any other path kind (a transmitted path, or no label) is in no regime.

   Without the column, the regime follows the estimated $u_c$, as before. The models still use
   parameters estimated from $p_x$ (kinematics.md §5.2). Their crossover estimate is reported
   against the reference paths.
4. **Added diagnostic:** each model's pair value $\hat p_{z,j}$ against the reference
   $\bar p_{z,j}$, the mean of the reference $p_z$ at the two receivers.
5. **Added validity check:** with the reference $\bar p_x$ and $\bar p_{z,j}$, the signed
   formulation fits the straight direct and the refracted pairs of each provided branch. A
   failure means the columns or their reading are wrong, not that a model failed.
6. **The selection rule is unchanged** (R-004): it is applied to the analytic scenarios. The
   provided-gather results are reported and go into the R- record that selects the model. If
   the model the rule selects misses there, the owner sees it before that record.

## Alternatives considered

- **Derive $p_x$ in sepick** from the slope of the times and $p_x^2+p_z^2=1/v_1^2$ in the top
  layer, with the model's $v_1$. Rejected:
  - it uses the physics of candidate C3e, so the evaluation would no longer be independent of
    one of the candidates;
  - the sign of $p_z$ is ambiguous where the arrival runs along the surface.
- **Keep the central difference.** Rejected: on non-flat gathers it rewards $\hat p_z=0$, as
  the check run showed.

## Evidence

- forward-modelling-seismic commit `631c8d4` (its Phase 11, D-017, D-018). Its reference file for
  `topo_dip_undulating` gives an error estimate of at most 0.0005 ms between adjacent
  receivers.
- The check run described above. It is not promoted, and its numbers are not used anywhere.
- The owner's decisions in chat, 2026-12-19: "Build Phase 11"; for $p_x$, "From the solver";
  the amendment design, "Approve design".

## Consequences

- forward-modelling-seismic adds the slowness and path columns to its reference files (its own
  decision record). sepick's [reference format](../../data/README.md#reference-first-break-times)
  lists them as optional columns that the evaluation reads.
- The amendment is written into the
  [crossover report](../experiments/crossover/README.md#amendment-2-non-flat-provided-gathers)
  before its run. The flat gather's results must equal those of run
  `20261219-114858-amendment1`. The analytic part is unchanged.
- The forward-modelling outputs are labelled UNVALIDATED until its Stage 2. This test uses only
  the gather's geometry and the solver's reference times, not the simulated waveforms.
- The R- record that selects the model is the next one, R-006.

## Later change

**2026-12-19, owner ("Score it and rerun"):** a provided branch whose reference paths show no
refracted arrival is scored with $\hat v_1$ alone, and C1 is not applicable there. Without this,
the all-direct right branch of `topo_dip_undulating` was skipped. Recorded as
[deviation 1](../experiments/crossover/README.md#deviation-1-from-amendment-2) of the amendment.
