# dataset_check

**Milestone:** M4 · **Status:** Reported · **Design approved by owner:** 2026-12-19, including
the four design choices listed under *Method*

## Objective

Register every provided gather in `data/catalog.yaml`, so that each later experiment states
exactly which data it used, and check each catalogued gather against its files
([STATUS.md, M4](../../../STATUS.md#m4-dataset-preparation)):

- every gather reads through `io/segy_reader.py`, and its files have the recorded SHA-256 hashes;
- every reference file is joined to its gather's traces by `shot_id` and `receiver_id`, and
  mismatches are reported;
- every gather has a split (V5 §11.4), a surface scenario (V5 §13.2), its degradations and its
  wavelet ([R-007](../../decisions/R-007-reference-instant-minimum-phase.md)).

This is bookkeeping, not science: it has expectations, not hypotheses.

## Expectations

1. Both gathers on hand read, with 201 live traces each and no dead traces. The generator's
   records call both exports `clean`.
2. Each reference file has one row per trace, with a time on every trace, and no row outside its
   gather.

## Inputs

- **Gathers on hand** (local, not in git):

  | ID | Model | Scenario | Wavelet | Degradations |
  |---|---|---|---|---|
  | `flat_two_layer_minimum_phase` | `flat_two_layer` | A, flat | minimum phase | none |
  | `topo_dip_undulating` | `topo_dip_undulating` | C, undulating (the interfaces dip and undulate too) | Ricker | none |

- **Requested:** `topo_dip_undulating_minimum_phase` (model `topo_dip_undulating`, minimum phase),
  from forward-modelling-seismic (R-007). It is catalogued when it arrives. *Arrived on 2026-12-19,
  after the design was approved:* forward-modelling-seismic run
  `topo_dip_undulating_minimum_phase-20261219-132758`.
- **Config:** `experiments/dataset_check/config.yaml`, which names the catalogue file.

## Method

### 1. The catalogue

`data/catalog.yaml` holds metadata only, and is committed
([S-003](../../decisions/S-003-data-figure-evidence-policy.md)). One entry per SEG-Y file:

```yaml
version: 1
gathers:
  - id: topo_dip_undulating                 # the SEG-Y file's stem; unique
    model: topo_dip_undulating              # gathers of one model share a split (choice 2)
    origin: synthetic                       # synthetic or real
    segy: data/synthetic/topo_dip_undulating/topo_dip_undulating.sgy
    segy_sha256: <64 hex digits>
    reference: data/synthetic/topo_dip_undulating/topo_dip_undulating.firstbreaks.csv  # or null
    reference_sha256: <64 hex digits>       # null when reference is null
    split: development                      # development, validation or test
    scenario: undulating                    # flat, slope, undulating or ridge_valley (V5 §13.2)
    degradations: []                        # from: noise, dead_receivers, muted_traces
    wavelet: zero_phase                     # minimum_phase, zero_phase or unknown (field data)
    provenance: >-
      forward-modelling-seismic, examples/topo_dip_undulating.yaml (Ricker, 12 Hz); SEG-Y
      exported 2026-12-06; reference file format 2, written by its commit 800814c.
```

- Paths are relative to the repository root and use `/`, so they work on macOS and Windows.
- A Pydantic model in `sepick.experiment` validates the file. It rejects:
  - an unknown field or value;
  - a repeated `id`;
  - a hash that is not 64 hexadecimal digits;
  - two gathers of one `model` in different splits.
- **Which reference column is primary** follows from `wavelet` (R-007), so it is computed, not
  stored:
  - `minimum_phase`: `first_break_ms`;
  - otherwise: both columns are reported, and neither is primary.

### 2. The join and its mismatch report

A new function in `io/picks.py`, `join_reference(gather, reference)`, matches reference rows to
traces by (`shot_id`, `receiver_id`). It returns the reference time per trace in file order (NaN
where there is none) and a report that lists the IDs of:

| Mismatch | Meaning | Severity |
|---|---|---|
| Rows with no trace | A reference row for a trace that is not in the SEG-Y file | Error: the format forbids it ([data/README.md](../../../data/README.md#reference-first-break-times)) |
| Traces with no row | A trace that has no reference row | Reported |
| Live traces with an empty time | A row whose time cell is empty, on a trace not marked dead | Reported |
| Dead traces with a time | A trace marked dead (trace identification code 2) whose row has a time | Reported |

The existing `ReferenceTimes.lookup`, which the `crossover` experiment uses, is not changed.

### 3. The run

`experiments/dataset_check/run.py` reads the catalogue and, for each gather:

1. hashes the SEG-Y and reference files and compares the hashes with the catalogue;
2. reads the gather through `io/segy_reader.py`;
3. reads the reference file and joins it to the traces (step 2);
4. records: the number of traces, live traces and samples; the sample interval; the time of the
   first sample; the reference file's format version and comment lines; the mismatch report; the
   catalogue labels.

The manifest records the hashes of every input, as every run does.

### Design choices for the owner

1. **The catalogue's fields** are as above. Both the SEG-Y file and the reference file are
   hashed, since an accuracy result depends on both.
2. **Splits:**
   - every gather on hand, and the requested minimum-phase gather, goes to **development**;
   - gathers of one model always share a split, so that the Ricker and minimum-phase versions of
     `topo_dip_undulating` cannot leak one into the other;
   - validation and test gathers are requested from forward-modelling-seismic before M9. Per V5
     §11.4 they need models of their own, with different velocity contrasts, topographies (slope
     and ridge-and-valley among them) and receiver spacings.

   With three gathers from two models, a validation or test split now would take away half of
   the development data and still not test generalization. Recorded as
   [R-008](../../decisions/R-008-dataset-splits.md).
3. **A new experiment name, `dataset_check`**, added to the
   [planned experiments](../README.md#planned-experiments). It is rerun whenever the catalogue
   changes, and each promoted run supersedes the previous one.
4. **When the evidence run is made:** once the minimum-phase `topo_dip_undulating` is
   catalogued, if it arrives during M4. Otherwise with the two gathers on hand, rerun when it
   arrives.

## Success criteria

Fixed before the first run. Each maps to a criterion of M4.

| M4 criterion | Met when |
|---|---|
| Every catalogued gather reads through `io/segy_reader.py`, and its hash is recorded | Every gather reads, and both of its hashes equal the catalogue's |
| Reference files are joined to traces; mismatches are reported | Every reference file joins with no row outside its gather; the other mismatches are listed in `metrics.json` |
| Every gather has a split; test gathers are not used before M9 | The catalogue validates, and every gather has a split; no experiment config before M9 names a test gather (a unit test checks the configs) |
| Every gather has its scenario and degradations | The catalogue validates; the labels are reported per gather |

Unit tests (with SEG-Y files written to `tmp_path`):
- the join: rows with no trace, traces with no row, empty times, dead traces with a time;
- the catalogue: each rejection listed in step 1, and the primary reference column per wavelet.

## Expected outputs

`metrics.json`, per gather: the hash check, the gather's shape and timing, the reference format
and comments, the mismatch report, and the catalogue labels; plus the counts per split, scenario
and wavelet. No figures.

## Results

*Superseded by run `20261219-135023-baseline`; see [Rerun after the M5 copies](#rerun-after-the-m5-copies).*

**Evidence:** run [`20261219-133739-baseline`](evidence/20261219-133739-baseline/), from commit `51b7726` with a clean working
tree (macOS). Every number below is in its `metrics.json`. It covers the three gathers of
`data/catalog.yaml`, the minimum-phase `topo_dip_undulating` included (design choice 4).

**Checks**

| Check | Result |
|---|---|
| Both hashes of every gather equal the catalogue's | passed, 3 of 3 |
| Every gather reads through `io/segy_reader.py` | passed, 3 of 3 |
| No reference row names a trace outside its gather | passed, 3 of 3 |

**Per gather**

| Gather | Split | Scenario | Wavelet | Primary reference column | Traces (live) | Samples, interval, first sample | Reference format | Traces with a time |
|---|---|---|---|---|---|---|---|---|
| `flat_two_layer_minimum_phase` | development | flat | minimum phase | `first_break_ms` | 201 (201) | 1581, 1 ms, −80 ms | 1 | 201 |
| `topo_dip_undulating` | development | undulating | zero phase | none: both reported | 201 (201) | 1701, 1 ms, −100 ms | 2, with slowness and path | 201 |
| `topo_dip_undulating_minimum_phase` | development | undulating | minimum phase | `first_break_ms` | 201 (201) | 1701, 1 ms, −100 ms | 2, with slowness and path | 201 |

- **Mismatches:** none, of any kind, in any gather.
- **Degradations:** none. Every gather is a clean export without dead traces.
- **The two hashes of `flat_two_layer_minimum_phase` and `topo_dip_undulating`** equal those in
  the manifest of `crossover` run `20261219-131728-amendment2`. M3 used these same files.

**Against the expectations**

1. **Met.** Both gathers that were on hand when the design was approved read, with 201 live
   traces each and no dead traces. So does the minimum-phase gather that arrived later.
2. **Met.** Every reference file has one row per trace, a time on every trace, and no row
   outside its gather.

### Rerun after the M5 copies

**Evidence:** run [`20261219-135023-baseline`](evidence/20261219-135023-baseline/), from commit
`20c6507` with a clean tree. It supersedes run `20261219-133739-baseline` (design choice 3),
after M5 added ten processed copies to the catalogue.

- **All three checks pass** for all 13 gathers. All 13 are in the development split: 6 flat and 7
  undulating; 12 minimum phase and 1 zero phase.
- **The dead-trace copies have 193 live traces each.** Their join reports the 8 muted traces as
  "dead traces with a time", as expected: the clean reference file applies to every trace. Every
  other gather has 201 live traces and no mismatch.

## Conclusions and decisions

- **Every M4 criterion is met** for the three gathers on hand:
  - they are catalogued with their hashes;
  - their reference files join without a mismatch;
  - their splits and labels are recorded.

  The guard against test gathers is the unit test `test_no_experiment_names_a_test_gather_before_m9`
  (`tests/test_catalog.py`). The catalogue has no test gather yet ([R-008](../../decisions/R-008-dataset-splits.md)).
- **Accuracy can be scored on two of the gathers** (R-007): the two minimum-phase ones, one flat and
  one undulating.
- **Gaps that M4 records but does not close:**
  - no gather has noise or dead receivers. M5 reports errors "per noise level", and M8 and the
    dead-receiver experiment need dead traces. Forward-modelling-seismic can export such
    processed copies ([data/README.md](../../../data/README.md#example-use-a-gather-from-forward-modelling-seismic));
  - no validation or test models exist yet (Q-007);
  - no real gathers exist yet (Q-002).

## Deviations from the design

None.
