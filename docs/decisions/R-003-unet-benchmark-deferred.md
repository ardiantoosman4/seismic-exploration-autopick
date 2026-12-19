# R-003: U-Net benchmark implemented later

| Type | Status | Date | Decided by |
|---|---|---|---|
| Research | Accepted | 2026-12-19 | Project owner |

## Context

V5 §12 includes a 2D U-Net as the deep-learning baseline: compared primarily on synthetic data,
and on real data only if real labels exist.

## Decision

The U-Net benchmark is implemented later. Milestone 10 starts with:
- STA/LTA, AIC and slant-stack-only;
- the V5 §12 ablations: single-trace onset, horizontal-only stack, signed stack, full DP;
- arc-length moveout as a benchmark.

## Alternatives considered

Implement the U-Net within Milestone 10 as planned in V5. Deferred by the owner.

## Evidence

Owner decision, 2026-12-19.

## Consequences

- **V5 sections affected:** the U-Net rows in §12, §16 (deep-learning row, `benchmarks/unet/`)
  and §19 (Benchmarks); §12.1; §17 Milestone 10.
- PyTorch is not a dependency until the U-Net is scheduled.
- The V5 §12.1 fairness rules apply unchanged when the U-Net is built.
- A new decision record schedules the work.
