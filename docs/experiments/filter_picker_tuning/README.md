# filter_picker_tuning

**Milestone:** M5 · **Status:** Designed · **Design decided by owner:** 2026-12-19 ("Tune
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

None yet.

## Conclusions and decisions

None yet.

## Deviations from the design

None.
