# Experiments

Each experiment has one report folder here, `docs/experiments/<name>/`. Its code and config are in
`experiments/<name>/`. A report is written **before** the first run, with objective, hypothesis,
method and success criteria. Results are added afterwards, without editing the criteria.

## Planned experiments

The names follow V5 §16, plus the additions in S-002. Folders are created when their milestone
starts.

| Name | Milestone | Purpose | Status |
|---|---|---|---|
| `geometry_validation` | M1 | Check the geometry read from SEG-Y; compare horizontal, arc-length and signed moveout with closed-form increments | Not started |
| `crossover` | M3, M8–M9 | Vertical-slowness model selection across the direct-to-refracted crossover; picking behaviour at the crossover | Not started |
| `shingling` | M6, M9 | First-arrival preference against stronger later phases (V5 §6.5, §13.4) | Not started |
| `flat_topography` | M9 | Performance on flat terrain | Not started |
| `uniform_slope` | M9 | Performance on uniform slopes (signed moveout) | Not started |
| `undulating_topography` | M9 | Performance on undulating terrain and ridge-and-valley relief | Not started |
| `dead_receivers` | M8–M9 | Gap bridging and NULL output (V5 §13.5) | Not started |
| `parameter_sensitivity` | M9 | Parameter sweeps and frozen configuration (V5 §11) | Not started |
| `benchmarking` | M10 | STA/LTA, AIC, slant stack and ablations | Not started |
| `real_data` | M11 | Frozen configuration on field data | Not started |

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
