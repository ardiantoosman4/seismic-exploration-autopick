# Known limitations

A running list. Each entry says where it comes from. Remove an entry only when evidence shows it no
longer applies, and record that in a decision.

| Limitation | Source | Consequence |
|---|---|---|
| 2D only: crossline effects and full 3D propagation are excluded. | V5 §3, R-001 | Crooked or 3D acquisition is projected onto a profile; off-line geometry errors remain. |
| No arrival-time uncertainty or reliability estimate. | V5 §1.2, §19, R-001 | Picks are times or NULL, with no confidence attached. |
| No eikonal solver in this repository. | R-002 | The vertical-slowness model rests on closed-form cases (homogeneous top layer, horizontal refractor) and on provided data with reference times, not on travel-time fields for arbitrary topography. |
| No synthetic waveform generation. | R-002 | Controlled sweeps (for example the amplitude ratio $R_A$ of V5 §13.4) are possible only if the provided gathers cover them; otherwise the gap is reported. |
| Accuracy metrics depend on externally supplied reference times. | R-002, [data/README.md](../../data/README.md#reference-first-break-times) | Without reference files, only coverage and runtime can be reported. Accuracy is only as good as the reference times. |
| Reference times and picks may mark different instants. | Q-004, [data/README.md](../../data/README.md#which-instant-a-reference-time-marks) | A systematic offset between picks and reference times, which depends on the wavelet, must be accounted for, not tuned away. |
| Closed-form travel times are not exact where a ray would leave the top layer. On undulating surfaces this excludes about a third of the receiver pairs, mostly direct-wave pairs beyond troughs. | M1, [geometry_validation](../experiments/geometry_validation/README.md#pairs-excluded) | Direct-wave moveout on undulating ground is assessed only on receivers in line of sight of the source, until a reference that follows the surface exists (Q-002). |
| The refracted moveout depends on $v_1$ through $p_{z,r}=\sqrt{1/v_1^2-1/v_2^2}$: a relative error $\epsilon$ in $v_1$ changes $p_{z,r}$ by about $\epsilon/(1-v_1^2/v_2^2)$. With $v_1$ 5 % low, every model fit only 97 of 108 refracted branches within 0.25 ms; the misses are all on steep relief (surface C2, and D at 25 m spacing). | M3, [crossover](../experiments/crossover/README.md#where-c2b-misses), [R-004](../decisions/R-004-crossover-amendment-c3b.md) | On steep relief, refracted moveout stays within 0.25 ms only if $v_1$ is known to better than 5 %. Robustness to parameter errors is judged on direct pairs, where the models differ (R-004). |
| Forward-modelling gathers and their reference times are labelled unvalidated in their source project. The reference times are closed-form, so they exist for flat-layered models only and exclude mesh and solver error (its D-016). | forward-modelling-seismic STATUS, D-016 | Results on those gathers are conditional until that project's validation is complete. Accuracy on non-flat models waits for its Phase 11 solver. |
