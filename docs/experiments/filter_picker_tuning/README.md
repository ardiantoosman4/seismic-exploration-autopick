# filter_picker_tuning

**Milestone:** M5 · **Status:** Reported · **Design decided by owner:** 2026-12-19 ("Tune
FilterPicker", then "Hits over all traces"); [R-011](../../decisions/R-011-filterpicker-tuning.md)

## Objective

Choose FilterPicker's settings on the development gathers, for a fairer comparison with
$\Lambda$ in `single_trace_onset` ([R-010](../../decisions/R-010-filterpicker-comparison.md)).
With the untuned settings of
[amendment 1](../single_trace_onset/README.md#results-of-amendment-1), FilterPicker picked every
clean trace far too early and almost no noisy trace.

## Expectations

- **Before any run.** A probe outside any run (3 noisy gathers, 117 settings) reached at most
  about 10 % of traces within 5 ms at 20 dB, and 3 to 4 % at 5 and 10 dB.
- **The clean gathers.** No setting is expected to help there. FilterPicker's characteristic
  function does not depend on scale, so it triggers on the faint event ahead of the arrival
  whatever its thresholds.

## Inputs

The ten minimum-phase gathers without dead traces, all in the development split (R-008):
- the clean `flat_two_layer_minimum_phase` and `topo_dip_undulating_minimum_phase`;
- their copies at 20, 10, 5 and 0 dB.

The dead-trace copies repeat the clean gathers, so they are left out. So is the Ricker gather,
which has no primary reference column (R-007).

## Method

1. **The grid.** It holds 320 settings: every combination with $S_2\le S_1$.

   | Setting | Values |
   |---|---|
   | `filter_window_s` | 0.256 s |
   | `longterm_window_s` | 0.02, 0.03, 0.05, 0.07 s |
   | `t_up_s` | 0.01, 0.02, 0.04, 0.08 s |
   | `threshold_1` ($S_1$) | 2, 3, 5, 7, 10 |
   | `threshold_2` ($S_2$) | 1, 2, 3, 5, 7, 10 |

   The long-term window stays under 80 ms. FilterPicker discards triggers within it, and the
   flat gather's record starts 80 ms before the shot.
2. **Each setting on each gather.**
   - FilterPicker runs as in amendment 1: no filter, and the first pick of each trace that
     passes the trace QC of `configs/baseline.yaml`.
   - Each run is scored by its **hits**: the share of all traces with a reference time that are
     picked within 5 ms of `first_break_ms`. A trace without a pick counts as a miss, so
     coverage and accuracy count together (`evaluation/accuracy.py`, `hit_share`).
   - Coverage, MAE and the median signed error are recorded too.
3. **The best setting** has the highest mean hits over the ten gathers. Ties go to the lower mean
   MAE.
4. **The run** checks every hash against the catalogue, and processes the gathers in parallel.
   `single_trace_onset` then reruns with the best setting as amendment 2.

**Caveat.** The settings are chosen and reported on the same development gathers, while
$\Lambda$ is not tuned at all. The comparison therefore favours FilterPicker. A fair comparison
needs validation gathers (Q-007), before M10's benchmarks.

## Success criteria

- `tests/test_filter_picker.py`, `tests/test_accuracy.py::test_hit_share_counts_unpicked_traces_as_misses`
  and `tests/test_experiment.py::test_filter_picker_tuning_grid` pass.
- The run is valid if every hash matches the catalogue.
- The best setting and the full ranking are reported. There is no threshold.

## Expected outputs

`metrics.json`:
- the 320 settings;
- each setting's scores per gather;
- the ranking by mean hits;
- the best setting, with its scores per gather.

No figures.

## Results

**Evidence:** run [`20261219-141845-baseline`](evidence/20261219-141845-baseline/), from commit
`c327ad7` with a clean working tree (macOS). Every number below is in its `metrics.json`.

The run checked all 20 hashes (10 SEG-Y files, 10 reference files), and all match.

**The best setting** (setting 287 of 320):

| `filter_window_s` | `longterm_window_s` | `t_up_s` | $S_1$ | $S_2$ |
|---|---|---|---|---|
| 0.256 s | 0.07 s | 0.04 s | 5 | 3 |

- Its mean hits are 0.0398, with mean coverage 0.996 and mean MAE 247.70 ms.
- Amendment 1's setting ranks 293rd, with mean hits 0.0010 and mean coverage 0.201.
- 22 settings have no hits at all.

**The best setting on each gather:** hits, coverage, MAE (ms) and median signed error (ms).

| Gather | Hits | Coverage | MAE | Median signed |
|---|---|---|---|---|
| `flat_two_layer_minimum_phase` | 0.000 | 1.000 | 303.87 | −347.04 |
| `flat_two_layer_minimum_phase_snr20` | 0.100 | 1.000 | 199.02 | +20.50 |
| `flat_two_layer_minimum_phase_snr10` | 0.060 | 1.000 | 230.46 | +42.33 |
| `flat_two_layer_minimum_phase_snr5` | 0.040 | 1.000 | 246.93 | +109.64 |
| `flat_two_layer_minimum_phase_snr0` | 0.025 | 0.990 | 282.01 | +129.30 |
| `topo_dip_undulating_minimum_phase` | 0.000 | 1.000 | 330.50 | −354.79 |
| `topo_dip_undulating_minimum_phase_snr20` | 0.070 | 1.000 | 166.99 | +26.23 |
| `topo_dip_undulating_minimum_phase_snr10` | 0.045 | 1.000 | 218.28 | +85.78 |
| `topo_dip_undulating_minimum_phase_snr5` | 0.035 | 0.995 | 241.98 | +124.81 |
| `topo_dip_undulating_minimum_phase_snr0` | 0.025 | 0.970 | 256.94 | +143.49 |

**The best setting for each long-term window:**

| `longterm_window_s` | Mean hits | Mean coverage | Mean MAE (ms) | `t_up_s`, $S_1$, $S_2$ |
|---|---|---|---|---|
| 0.02 s | 0.0383 | 0.989 | 280.2 | 0.04 s, 3, 3 |
| 0.03 s | 0.0368 | 0.998 | 281.3 | 0.04 s, 3, 3 |
| 0.05 s | 0.0368 | 1.000 | 294.1 | 0.04 s, 3, 3 |
| 0.07 s | 0.0398 | 0.996 | 247.7 | 0.04 s, 5, 3 |

## Conclusions and decisions

- **Tuning lowers the thresholds, from 10 and 10 to 5 and 3.** FilterPicker then picks almost
  every noisy trace, instead of almost none.
- **The gain is small.** Even the best setting picks only 2.5 to 10 % of the noisy traces within
  5 ms, and none of the clean ones.
  - As expected, no setting fixes the clean gathers: the picks stay about 350 ms early.
  - The ranking is flat at the top. The four long-term windows give mean hits between 0.037
    and 0.040.
- **`single_trace_onset` reruns with the best setting** as
  [amendment 2](../single_trace_onset/README.md#amendment-2-tuned-filterpicker) (R-011).

## Deviations from the design

None.
