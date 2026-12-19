# R-010: FilterPicker is scored beside the onset likelihood in M5

| Type | Status | Date | Decided by |
|---|---|---|---|
| Research | Accepted | 2026-12-19 | Project owner, in chat: "could you change it with filterpicker alomax algorithm", then "Beside Λ, compared" and "Scaled to gathers" |

## Context

The owner asked for FilterPicker (Lomax, Satriano and Vassallo 2012) to be tried in place of the
single-trace onset likelihood $\Lambda$ of V5 §5. V5 §12 does not list FilterPicker among the
benchmarks: STA/LTA, AIC, slant stack and U-Net.

The two pickers give different kinds of output:
- **FilterPicker** gives a list of picks per trace. It triggers when a normalized envelope
  characteristic function crosses thresholds S1 and S2.
- **$\Lambda$** is a per-sample curve. V5 §6 to §8 build the picker on it: normalized evidence,
  persistence, the late-pick penalty, and the unary cost of the dynamic programming.

## Decision

1. **FilterPicker is added beside $\Lambda$, not in place of it.**
   - It is amendment 1 of `single_trace_onset`, scored on the same 13 gathers with the same
     metrics and both preprocessing variants.
   - $\Lambda$ stays V5's onset evidence for M6 to M8.
2. **Each trace's pick is FilterPicker's first pick.** A trace with no pick is not accepted, so
   FilterPicker's coverage can be below 1.
3. **FilterPicker's uncertainty output is discarded,** since arrival-time uncertainty is out of
   scope (R-001).
4. **The code is `benchmarks/filter_picker.py`,** created ahead of M10 for this comparison. It
   wraps the PyPI package `filterpicker` (S-006).
5. **The settings, at a 1 ms sample interval:**

   | Setting | Value | Why |
   |---|---|---|
   | `filter_window_s` | 0.256 s | Bands down to 7.8 Hz, covering the 12 Hz wavelet |
   | `longterm_window_s` | 0.05 s | FilterPicker discards triggers within it, and the records start only 80 to 100 ms before the shot |
   | `t_up_s` | 0.02 s | The package default in samples |
   | `threshold_1`, `threshold_2` | 10, 10 | The package defaults |

   They are not tuned. A sweep on development gathers was offered and not chosen for this run.

## Alternatives considered

| Option | Why not |
|---|---|
| Replace $\Lambda$ with FilterPicker | It would amend V5 §5 and §6. M6's evidence, persistence and late-pick penalty would need redesigning around FilterPicker's characteristic function |
| Wait for M10's benchmarks | The owner asked for it now |
| Tune the settings first, by a sweep on development gathers | Offered; the owner chose fixed settings for the first run |

## Evidence

- Owner decision in chat, 2026-12-19.
- The results: run [`20261219-141057-amendment1`](../experiments/single_trace_onset/evidence/20261219-141057-amendment1/)
  (commit `44188d4`), [results of amendment 1](../experiments/single_trace_onset/README.md#results-of-amendment-1).
  - With these settings FilterPicker picks every clean trace before the arrival, with a median
    error of −347 and −355 ms.
  - It picks almost no noisy trace.

## Consequences

- M5 reports two single-trace pickers. Its acceptance criteria are still about $\Lambda$.
- `benchmarks/` exists before M10. Its import rules apply already: the picker core never imports
  it.
- If FilterPicker does better than $\Lambda$, using its characteristic function as onset
  evidence would need a new proposal in the M6 design.
