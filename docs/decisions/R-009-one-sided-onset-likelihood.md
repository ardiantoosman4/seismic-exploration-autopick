# R-009: The single-trace onset likelihood allows only a rise in variance

| Type | Status | Date | Decided by |
|---|---|---|---|
| Research | Accepted | 2026-12-19 | Project owner, in chat ("correct it, why near the shot so many miss pick"), after the proposal of [deviation 1](../experiments/single_trace_onset/README.md#deviation-1-a-one-sided-likelihood) (Q-008) |

## Context

V5 §5 compares $H_0$, noise throughout the window, with $H_1$, noise before $t$ and signal
after it. The approved `single_trace_onset` design estimated the two segments' variances without
a constraint, so its $\Lambda$ scored a fall in variance as highly as a rise.

The first run, [`20261219-135024-baseline`](../experiments/single_trace_onset/README.md#results),
failed near the shot:

- **Clean gathers.** Within 45 m of the shot, 9 traces (flat) and 7 (undulating) were picked
  more than 50 ms late, up to 553.6 and 559.8 ms.
- **Noisy gathers.** In the 0–300 m band the median signed error at 20 dB was +826.8 ms (flat)
  and +733.8 ms (undulating).

**Why near the shot.** $\Lambda$ weights each segment's log-variance by its number of samples.
- Near the shot the first arrival comes within about 30 ms of the shot, and the record starts
  80 or 100 ms before the shot. The quiet segment before the arrival is therefore only about 100
  samples long.
- The trace's strong energy, the direct wave and the first reflection, is followed by a quiet
  tail of about 1000 samples to the end of the record.
- So the split where the strong energy dies away, with 1000 quiet samples after it, outscores
  the split at the arrival, with about 100 quiet samples before it.

Farther from the shot, the quiet segment before the arrival is longer and the trace's energy is
spread over later phases, so the rise at the arrival wins on clean traces.

## Decision

1. **$\Lambda$ allows only a rise in variance:**

   $$
   \Lambda_{\text{single},j}(t_k)=
   \begin{cases}
   \tfrac N2\log\hat\sigma_0^2-\tfrac k2\log\hat\sigma_1^2(k)-\tfrac{N-k}2\log\hat\sigma_2^2(k), & \hat\sigma_2^2(k)>\hat\sigma_1^2(k),\\
   0, & \text{otherwise.}
   \end{cases}
   $$

   This is the generalized likelihood ratio under $H_1$ with the constraint
   $\sigma_2\ge\sigma_1$. Where the estimates show no rise, the constrained maximum is at
   $\sigma_1=\sigma_2=\sigma_0$, which is $H_0$.
2. **A trace whose $\Lambda$ is nowhere positive has no onset,** and its pick is not accepted.
   $H_1$ is then never more likely than $H_0$.
3. **Everything else in the design is unchanged:**
   - the minimum segment and the variance floor;
   - the whole record as the window;
   - no confidence threshold;
   - both preprocessing variants.
4. **`single_trace_onset` is rerun on all 13 gathers.** Run `20261219-135024-baseline` stays as
   the record of the two-sided form, from commit `20c6507`.

## Alternatives considered

| Option | Why not |
|---|---|
| Keep the two-sided form for M5 and decide in M6 | The owner asked for the near-shot misses to be corrected |
| Start the window later, or shorten it | It does not remove the long quiet tail. It would also cut off the Ricker gather's early onsets |
| A late-pick penalty or another first-arrival preference | That is V5 §6, M6's task |
| A minimum variance ratio for a pick | It is a confidence threshold, which the design leaves to M8's pick validation |

## Evidence

- **The failure:** run [`20261219-135024-baseline`](../experiments/single_trace_onset/evidence/20261219-135024-baseline/),
  [results](../experiments/single_trace_onset/README.md#results).
- **The tests:** in `tests/test_single_trace.py`,
  - `test_a_fall_in_variance_scores_zero`;
  - `test_strong_early_energy_and_a_quiet_tail_pick_the_onset`;
  - `test_a_trace_that_only_gets_quieter_has_no_onset`.
- **The rerun:** run [`20261219-140034-deviation1`](../experiments/single_trace_onset/evidence/20261219-140034-deviation1/),
  from commit `8684fb2`, and its
  [results](../experiments/single_trace_onset/README.md#results-of-deviation-1). Within 45 m of
  the shot, no minimum-phase trace is now picked more than 50 ms from `first_break_ms`. On the
  clean gathers the RMSE falls from 115.60 to 12.75 ms (flat) and from 81.59 to 15.49 ms
  (undulating), without a filter.

## Consequences

- The rerun replaces the first run as M5's record. Q-008 is resolved.
- It does not make the picker prefer a weak first arrival over a later, stronger phase. On noisy
  gathers, far from the shot, that remains M6's task.
- M6 and later milestones build on the one-sided $\Lambda$. Reproducing run
  `20261219-135024-baseline` needs commit `20c6507`.
