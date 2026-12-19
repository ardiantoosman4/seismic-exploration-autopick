# Data

The input data for sepick lives here. **Nothing in this folder is committed except this README and
the `.gitkeep` files**: SEG-Y files, reference times and processed products stay on your machine
([S-003](../docs/decisions/S-003-data-figure-evidence-policy.md)).

## Folders

| Folder | What goes here |
|---|---|
| `synthetic/` | Provided synthetic shot gathers, for example SEG-Y exported by forward-modelling-seismic |
| `real/` | Field shot gathers |
| `processed/` | Files that sepick writes from the inputs. Inputs are never edited in place. |

Inside `synthetic/` and `real/`, make **one folder per dataset** (one model or one survey). Inside
it, keep each SEG-Y file next to its companion files, which share its name:

```text
data/synthetic/flat_two_layer/
├── flat_two_layer.sgy               required: the shot gather
├── flat_two_layer.yaml              optional: the generator's record, kept for provenance
└── flat_two_layer.firstbreaks.csv   optional, added later: reference first-break times
```

A reference file has the same name as its SEG-Y file, with `.firstbreaks.csv` in place of `.sgy`.

From Milestone 4, a committed file `data/catalog.yaml` will list every gather by path, with its
scenario, its split (development, validation or test) and its SHA-256 hash. It holds metadata only.

### Example: use a gather from forward-modelling-seismic

Each run of that project writes `segy/<name>.sgy` and its record `segy/<name>.yaml` inside the run
folder. Copy both into a dataset folder here. The forward-modelling path below assumes the two
projects sit side by side; replace `<run folder>` with the run's folder name.

macOS (Terminal):

```bash
mkdir -p data/synthetic/flat_two_layer
cp ../forward-modelling-seismic/runs/<run folder>/segy/flat_two_layer.* data/synthetic/flat_two_layer/
```

Windows (PowerShell):

```powershell
New-Item -ItemType Directory -Force data\synthetic\flat_two_layer
Copy-Item ..\forward-modelling-seismic\runs\<run folder>\segy\flat_two_layer.* data\synthetic\flat_two_layer\
```

## Seismic input (required)

- **Format:** SEG-Y revision 0 or 1, readable by ObsPy. IEEE or IBM floating-point samples. The
  extension is `.sgy` or `.segy`.
- **Content:** one shot gather per file for now. Files holding several shots are planned, with
  traces grouped by field record number (Q-003 in STATUS.md).
- **Survey type:** 2D. Receivers lie along one profile; coordinates off the line are projected onto
  it.
- **Geometry** must be in the standard trace headers:

| Field | Trace header bytes | Notes |
|---|---|---|
| Field record number | 9–12 | The **shot ID**; the same on every trace of a shot |
| Trace number within the field record | 13–16 | The **receiver ID**: 1, 2, … in receiver order |
| Trace identification code | 29–30 | 1 = seismic data, 2 = dead trace |
| Receiver group elevation | 41–44 | Elevation of the receiver, positive up |
| Surface elevation at source | 45–48 | Positive up |
| Source depth below surface | 49–52 | Positive down; source elevation = surface elevation − depth |
| Scalar for elevations and depths | 69–70 | SEG-Y rule: positive multiplies, negative divides (−100 = centimetres) |
| Scalar for coordinates | 71–72 | Same rule |
| Source X, Y | 73–76, 77–80 | Projected coordinates in metres; Y may be 0 on 2D synthetic lines |
| Receiver group X, Y | 81–84, 85–88 | Same |
| Coordinate units | 89–90 | 1 = length (metres) |
| Delay recording time | 109–110 | ms. Time of the first sample after the shot; negative when recording starts before the shot |
| Number of samples, sample interval | 115–116, 117–118 | µs; also in the binary header (bytes 3221–3222 and 3217–3218) |

- **Dead traces:** mark them with trace identification code 2 if you know them. Trace QC also
  flags all-zero and flat traces.
- Gathers exported by forward-modelling-seismic already fill every field above.

## Reference first-break times

Reference times are optional, for accuracy evaluation, and supplied later. Accuracy is evaluated
by comparing sepick's picks with these times. Without them sepick still picks, but it can report
only coverage and runtime.

Provide one CSV file per SEG-Y file, named `<seismic file name>.firstbreaks.csv` and placed next to
the SEG-Y file. The recommended format is version 1:

```csv
# sepick reference first breaks, format 1
# time_origin: source origin time (t = 0 at the shot), not the first sample
# time_definition: kinematic first-arrival travel time
# source: eikonal solver <name and version>, grid spacing 1 m
shot_id,receiver_id,first_break_ms
1,1,152.413
1,2,148.027
1,3,
```

| Column | Type | Meaning |
|---|---|---|
| `shot_id` | integer | Field record number of the shot (trace header bytes 9–12) |
| `receiver_id` | integer | Trace number within the field record (bytes 13–16) |
| `first_break_ms` | decimal | First-arrival time in **milliseconds after the source origin time**. Leave the cell empty when the trace has no reference time (dead trace, or no arrival). |

Rules:

- **CSV layout:** comma-separated, UTF-8, one header row. Use a dot as the decimal separator,
  whatever the computer's regional settings; spreadsheet programs in some locales write `;` and
  `,` instead.
- **Comment lines** start with `#` and come before the header. They should say at least:
  - `time_origin`: what t = 0 is;
  - `time_definition`: which instant the times mark (see below);
  - `source`: how the times were produced, such as the solver and grid, an analytic formula, or
    manual picking.
- **One row per trace.** Each (`shot_id`, `receiver_id`) pair must exist in the SEG-Y file. A row
  for a trace that is not in the file is an error. A trace without a row has no reference time.
- **Times** are given to at least 0.001 ms (three decimals). They are relative to the source
  origin time, **not to the first sample**. The two differ whenever the delay recording time is
  non-zero; forward-modelling gathers, for example, start at −100 ms.
- **Optional columns** are allowed and ignored by the evaluation. For example, a signed `offset_m`
  helps a quick check by eye.

**Which instant?** Picks mark where the waveform visibly begins. Travel times from an eikonal
solver, a ray tracer or an analytic formula mark when the wavefront arrives:
- with a minimum-phase (causal) wavelet, the visible onset starts at that time;
- with a zero-phase wavelet such as a Ricker, energy starts noticeably earlier.

State the kind of time in `time_definition`. The evaluation accounts for it (Q-004 in STATUS.md),
rather than tuning the picker to absorb the difference.

**Why this format.** The file is plain CSV keyed by the same IDs as the SEG-Y headers. These are
the same key columns sepick uses for its picks (V5 §15), so picks and references join row by row,
and NULL is an empty cell in both
([conventions.md](../docs/architecture/conventions.md#picks-output-v5-15)).
