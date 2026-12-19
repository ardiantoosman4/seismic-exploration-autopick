# R-011: FilterPicker's settings are tuned on development gathers by hits

| Type | Status | Date | Decided by |
|---|---|---|---|
| Research | Accepted | 2026-12-19 | Project owner, in chat ("Tune FilterPicker", then "Hits over all traces") |

## Context

With the untuned settings of R-010, FilterPicker:
- picked every clean trace 347 to 355 ms early (median);
- picked at most 2 of 201 traces on the noisy copies (run `20261219-141057-amendment1`).

Ranking settings by MAE alone would favour a setting that picks almost nothing, since the MAE
over one picked trace can be small.

## Decision

1. **`filter_picker_tuning` sweeps 320 settings** on the ten minimum-phase development gathers
   without dead traces, without a filter. The grid is in its
   [design](../experiments/filter_picker_tuning/README.md#method).
2. **The criterion is hits:** the share of all traces with a reference time that are picked
   within 5 ms of `first_break_ms`, averaged over the gathers. Ties go to the lower mean MAE.
3. **The best setting replaces amendment 1's settings** in `single_trace_onset`, which reruns as
   amendment 2.
4. **The settings are chosen and reported on the same development gathers.** The comparison with
   the untuned $\Lambda$ therefore favours FilterPicker, and the reports say so.

## Alternatives considered

| Option | Why not |
|---|---|
| The lowest mean MAE | It favours settings that pick almost nothing |
| The lowest MAE among settings with coverage of at least 0.9 | Offered; the owner chose hits |
| Tune on some gathers and report on others | With two models on hand, there are no validation gathers yet (Q-007) |

## Evidence

- Owner decision in chat, 2026-12-19.
- Run [`20261219-141845-baseline`](../experiments/filter_picker_tuning/evidence/20261219-141845-baseline/)
  (commit `c327ad7`), [results](../experiments/filter_picker_tuning/README.md#results).
  - The best setting is long-term window 0.07 s, `t_up_s` 0.04 s, $S_1=5$, $S_2=3$.
  - Its mean hits are 0.0398, against 0.0010 for amendment 1's setting.
- Run [`20261219-143830-amendment2`](../experiments/single_trace_onset/evidence/20261219-143830-amendment2/)
  (commit `89df0e4`), [results of amendment 2](../experiments/single_trace_onset/README.md#results-of-amendment-2).
  - Tuned FilterPicker puts slightly more picks within 5 ms than $\Lambda$ on 7 of the 8 noisy
    gathers, but has a larger MAE on all of them.
  - It is still about 350 ms early on the clean gathers.

## Consequences

- FilterPicker's results in `single_trace_onset` come from settings chosen on the gathers they are
  reported on.
- The fair comparison, on validation gathers, waits for Q-007 and M10.
