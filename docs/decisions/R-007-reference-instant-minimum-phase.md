# R-007: Picks are scored against the kinematic arrival time, on minimum-phase gathers (Q-004)

| Type | Status | Date | Decided by |
|---|---|---|---|
| Research | Accepted | 2026-12-19 | Project owner, in chat ("Minimum-phase rerun") |

## Context

Q-004 asked which instant a reference time marks, and how the evaluation accounts for it. The
forward-modelling reference files ([format](../../data/README.md#reference-first-break-times))
carry two times per trace:

- `first_break_ms`, the kinematic time: when the first wavefront arrives. It comes from closed
  forms on flat models and from the travel-time solver on non-flat ones;
- `waveform_onset_ms`, the visible onset: where the generator's provisional threshold rule finds
  the wavelet begins, on the noise-free trace.

How far apart the two lie depends on the source wavelet
([data/README.md](../../data/README.md#which-instant-a-reference-time-marks)):

- **Minimum-phase wavelet** (causal: no energy before the arrival time). The visible onset starts
  at the kinematic time. The generator's 2 % threshold trails it by a few milliseconds, which
  forward-modelling-seismic measured in its D-016.
- **Ricker wavelet** (zero phase). Energy starts well before the kinematic time. On
  `topo_dip_undulating` (Ricker, 12 Hz) the onsets lead the solver's first breaks by about
  70 ms (forward-modelling-seismic, Q-009, Phase 11 finding).

A picker marks where the waveform visibly begins. Scored against the kinematic time on a Ricker
gather, even a perfect picker would show an error of tens of milliseconds. Scored against the
threshold onset, it would be measured against one provisional rule.

## Decision

1. **The reference instant is the kinematic arrival time, `first_break_ms`.**
2. **Accuracy (V5 §14.1) is scored on gathers made with a minimum-phase wavelet**, where the
   visible onset starts at that time.
3. **A minimum-phase version of `topo_dip_undulating` is requested** from forward-modelling-seismic:
   the same model with only the wavelet changed, as `flat_two_layer_minimum_phase` was made
   from `flat_two_layer`. Its reference file is written in format 2.
4. **Zero-phase (Ricker) gathers stay usable.** On them both columns are reported, labelled, and
   neither is the primary accuracy measure.
5. **The picker is not tuned to absorb a wavelet lag.** Any systematic offset is reported as
   found.

## Alternatives considered

| Option | Why not |
|---|---|
| Score against `waveform_onset_ms` on Ricker gathers | It is one provisional threshold rule, whose lag depends on the threshold, the offset and the phase |
| Report both columns on every gather, with no primary | Leaves the accuracy criterion of M5 and later without a defined reference |

## Consequences

- M4's catalogue records each gather's wavelet, and with it whether the gather is scored for
  accuracy.
- Until the minimum-phase `topo_dip_undulating` exists, the only gather scored for accuracy is
  the flat `flat_two_layer_minimum_phase`.
- The crossover experiment (M3) is unaffected: it uses reference times and slownesses, not
  waveforms.
- Q-004 moves to the decision–evidence map in STATUS.md.
