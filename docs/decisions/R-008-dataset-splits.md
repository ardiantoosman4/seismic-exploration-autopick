# R-008: Dataset splits: every gather on hand is for development; one model, one split

| Type | Status | Date | Decided by |
|---|---|---|---|
| Research | Accepted | 2026-12-19 | Project owner, in chat ("Approve design", the [`dataset_check` design](../experiments/dataset_check/README.md#design-choices-for-the-owner), choice 2) |

## Context

V5 §11.4 separates development, validation and test models. Parameters are selected on the
first two and frozen, then the test models are evaluated once. M4 assigns every catalogued
gather to one split.

The gathers on hand come from two models:

- `flat_two_layer`, with the gather `flat_two_layer_minimum_phase`;
- `topo_dip_undulating`, with a Ricker gather and a minimum-phase gather.

Two gathers of one model differ only in their wavelet. Their first-arrival times are the same.

## Decision

1. **Every gather on hand is in the development split**, including the minimum-phase
   `topo_dip_undulating`.
2. **All gathers of one model share a split.** `data/catalog.yaml` gives each gather its `model`,
   and the catalogue's validation rejects a model whose gathers are in different splits.
3. **Validation and test gathers come from models of their own,** requested from
   forward-modelling-seismic before M9. As V5 §11.4 asks, they vary:
   - the velocity contrasts;
   - the topography (slope and ridge-and-valley among them, V5 §13.2);
   - the receiver spacing.
4. **Test gathers are not used before M9.** No experiment config may name one. A unit test checks
   this against the catalogue.

## Alternatives considered

| Option | Why not |
|---|---|
| Split the gathers on hand now (for example the flat gather for validation) | With two models, it would take away half of the development data and still not test generalization |
| Split by gather rather than by model | The Ricker and minimum-phase gathers of one model have the same first-arrival times, so one would leak into the other |

## Consequences

- M5 to M8 develop and report on development gathers only.
- Before M9, validation and test models must be requested and catalogued. Until then, M9's
  criterion "parameters are selected on development and validation gathers" cannot be met.
- STATUS.md records the request as an open dependency of M9.
