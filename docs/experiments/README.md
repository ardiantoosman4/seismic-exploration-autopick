# Experiments

Each experiment has one report folder here, `docs/experiments/<name>/`. Its code and config are in
`experiments/<name>/`. A report is written **before** the first run, with objective, hypothesis,
method and success criteria. Results are added afterwards, without editing the criteria.

## Planned experiments

The names follow V5 §16, plus the additions in S-002. A folder is created when its milestone
starts. Which milestone runs which experiment, and its progress, are recorded in
[STATUS.md](../../STATUS.md).

| Name | Purpose |
|---|---|
| `dataset_check` | Check every catalogued gather against its files: hashes, reading, the join of its reference times (M4; added by its approved design) |
| `single_trace_onset` | The single-trace onset picker of V5 §5 with trace QC, scored against the reference files per scenario and noise level (M5; added by its approved design) |
| `filter_picker_tuning` | FilterPicker's settings, chosen on development gathers by hits within 5 ms (M5; [R-011](../decisions/R-011-filterpicker-tuning.md)) |
| `geometry_validation` | Check the geometry read from SEG-Y; compare horizontal, arc-length and signed moveout with closed-form increments |
| `crossover` | Vertical-slowness model selection across the direct-to-refracted crossover; picking behaviour at the crossover |
| `shingling` | First-arrival preference against stronger later phases (V5 §6.5, §13.4) |
| `flat_topography` | Performance on flat terrain |
| `uniform_slope` | Performance on uniform slopes (signed moveout) |
| `undulating_topography` | Performance on undulating terrain and ridge-and-valley relief |
| `dead_receivers` | Gap bridging and NULL output (V5 §13.5) |
| `parameter_sensitivity` | Parameter sweeps and frozen configuration (V5 §11) |
| `benchmarking` | STA/LTA, AIC, slant stack and ablations |
| `real_data` | Frozen configuration on field data |

## Report template

Copy this to `docs/experiments/<name>/README.md`:

```markdown
# <name>

**Milestone:** Mn · **Status:** Designed / Running / Reported · **Design approved by owner:** YYYY-MM-DD

## Objective
## Hypothesis
## Inputs
Gathers (catalogue IDs and splits), reference files, config file.
## Method
## Success criteria
Fixed before the first run. Numeric thresholds, with units.
## Expected outputs
Metrics, and figures (figures stay in the local run folder).
## Results
Each result links to promoted evidence in `evidence/<run-folder-name>/`.
## Conclusions and decisions
Links to R- and S- records.
## Deviations from the design
What changed after the first results, and why.
```
