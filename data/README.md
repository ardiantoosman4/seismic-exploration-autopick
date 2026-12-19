# Data

The input data for sepick lives here. Git tracks only three kinds of file in this folder:
- this README;
- the `.gitkeep` files;
- the metadata-only `data/catalog.yaml`.

SEG-Y files, reference times and processed products stay on your machine
([S-003](../docs/decisions/S-003-data-figure-evidence-policy.md)).

## Folders

| Folder | What goes here |
|---|---|
| `synthetic/` | Provided synthetic shot gathers, for example from forward-modelling-seismic |
| `real/` | Field shot gathers |
| `processed/` | Files that sepick writes from the inputs. Inputs are never edited in place. |

Inside `synthetic/` and `real/`, make **one folder per dataset** (one model or one survey). Inside
it, keep each SEG-Y file next to its companion files, which share its name:

```text
data/synthetic/flat_two_layer/
├── flat_two_layer.sgy               required: the shot gather
├── flat_two_layer.yaml              optional: the generator's record, kept for provenance
└── flat_two_layer.firstbreaks.csv   optional: reference first-break times
```

A reference file has the same name as its SEG-Y file, with `.firstbreaks.csv` in place of `.sgy`.

### The catalogue

`data/catalog.yaml` registers every gather, and git tracks it. For each SEG-Y file it records:
- the paths of the SEG-Y file and its reference file, with the SHA-256 hash of each;
- the gather's model, split, surface scenario, degradations, wavelet and provenance.

The fields are defined in the
[dataset_check design](../docs/experiments/dataset_check/README.md#1-the-catalogue). Every gather
on hand is in the development split, and all gathers of one model share a split
([R-008](../docs/decisions/R-008-dataset-splits.md)).

**To register a gather:**
1. Copy its files into a dataset folder, as below.
2. Add an entry to `data/catalog.yaml`, with the hash of each file.

   macOS (Terminal):

   ```bash
   shasum -a 256 data/synthetic/<dataset>/<gather>.sgy data/synthetic/<dataset>/<gather>.firstbreaks.csv
   ```

   Windows (PowerShell; not checked yet):

   ```powershell
   Get-FileHash data\synthetic\<dataset>\<gather>.sgy, data\synthetic\<dataset>\<gather>.firstbreaks.csv -Algorithm SHA256
   ```

   PowerShell prints the hash in capitals; write it in lower case in the catalogue.
3. Check the catalogue against the files with `uv run python experiments/dataset_check/run.py`.
   The run fails if a hash differs, a gather cannot be read, or a reference row names a trace
   that is not in the gather.

### Example: use a gather from forward-modelling-seismic

That project writes each gather as `<name>.sgy` with its record `<name>.yaml`. It also writes
reference first-break times as `<name>.firstbreaks.csv` in the
[format below](#reference-first-break-times): closed-form for flat-layered models (its D-016),
and from its travel-time solver for every other model (its Phase 11, D-018). Its own
specification is in its PLAN.md §8.3. Copy the files of one gather into a dataset folder here.

The commands below assume that:
- the two projects sit side by side;
- the gather's files are in the run's `segy/` folder. If the reference file is written somewhere
  else, copy it into the same dataset folder.

Replace `<run folder>` with the run's folder name.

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

**Processed copies.** That project can also export processed copies, `<name>_<label>.sgy`, with
noise or muted traces. Processing leaves the arrival times unchanged. To evaluate a processed copy,
copy the clean gather's reference file and rename it `<name>_<label>.firstbreaks.csv`.

## Seismic input (required)

- **Format:** SEG-Y revision 0 or 1, readable by ObsPy. Samples are IEEE or IBM floating point.
  The extension is `.sgy` or `.segy`.
- **Content:** one shot gather per file. Files holding several shots are an open question (Q-003
  in STATUS.md).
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
| Number of samples; sample interval | 115–116; 117–118 | The interval is in µs. Both are also in the binary header (bytes 3221–3222; 3217–3218) |

- **Dead traces:** mark them with trace identification code 2 if you know them. Trace QC also
  flags all-zero and flat traces.
- Gathers exported by forward-modelling-seismic already fill every field above.

## Reference first-break times

Reference times are optional. They are used to evaluate accuracy, by comparing sepick's picks with
them. Without them, sepick still picks, but it can report only coverage and runtime.

Provide one CSV file per SEG-Y file, named and placed as described above. This is format version
1, the format forward-modelling-seismic writes (values illustrative). Its version 2 adds the
[optional slowness and path columns](#optional-slowness-and-path-columns); sepick reads both
versions the same way.

```csv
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
- **One row per trace.** Each (`shot_id`, `receiver_id`) pair must exist in the SEG-Y file. A row
  for a trace that is not in the file is an error. A trace without a row has no reference time.
- **Times** are given to at least 0.001 ms (three decimals). They are relative to the source
  origin time, **not to the first sample**. The two differ whenever the delay recording time is
  non-zero; forward-modelling gathers, for example, start before the shot.
- **Optional columns** are allowed. The evaluation reads the three below, and ignores any other.
  For example, a signed `offset_m` helps a quick check by eye, and forward-modelling-seismic adds
  `waveform_onset_ms`, the visible onset on its simulated trace.
- **Provenance:** record what the times are and how they were produced:
  - `time_definition`: which instant they mark (see below);
  - `source`: for example the solver and its grid, an analytic formula, or manual picking.

  Put this in the dataset's record (such as the generator's `.yaml`) or in optional comment lines
  before the header row:

  ```csv
  # sepick reference first breaks, format 1
  # time_definition: kinematic first-arrival travel time
  # source: eikonal solver <name and version>, grid spacing 1 m
  shot_id,receiver_id,first_break_ms
  ```

### Optional slowness and path columns

A gather whose receivers are not all at one elevation needs the first two. The `crossover`
experiment ([R-005](../docs/decisions/R-005-crossover-amendment-non-flat-reference.md)) refuses
such a gather without them. forward-modelling-seismic is adding all three, from its travel-time
solver, as its format version 2 (proposed there, not yet written). Its PLAN.md §8.3 will be its
own specification.

| Column | Type | Meaning |
|---|---|---|
| `px_ms_per_m` | decimal | $\partial T/\partial x$ at the receiver, in ms per metre: the gradient of the first-arrival time along the profile coordinate $x$ of the trace headers, at fixed elevation |
| `pelev_ms_per_m` | decimal | $\partial T/\partial z$ at the receiver, in ms per metre, with $z$ the elevation (positive up), as in the trace headers |
| `path` | text | What kind of path arrives first (below) |

- An empty cell means no value, as for the times.
- **Path labels**, and how the evaluation counts them:
  - `direct`: a straight path in the source's layer;
  - `direct along the surface`: a path in the source's layer that runs along the surface, around
    a trough;
  - `refracted through layer '<name>'`: a path that enters a layer below the source's;
  - `transmitted through layer '<name>'`: a path that enters only layers above the source's.
    It counts as neither direct nor refracted, so its pairs are in no regime.

  A layer name that contains a comma is quoted, as CSV requires.
- The two slownesses are the travel-time gradient of the first arrival, not the slope of the times
  along the surface. Along a surface that is not flat, the slope also contains $p_z$ times the
  surface slope.
- sepick turns $\partial T/\partial x$ into $p_x=\partial T/\partial u$ for each branch: the same
  sign on the right of the shot, the opposite on the left
  ([notation.md](../docs/research/notation.md)).

### Which instant a reference time marks

Picks mark where the waveform visibly begins. Travel times from an eikonal solver, a ray tracer or
an analytic formula mark when the wavefront arrives:
- with a minimum-phase (causal) wavelet, the visible onset starts at that time;
- with a zero-phase wavelet such as a Ricker, energy starts noticeably earlier.

The evaluation scores picks against the kinematic time, `first_break_ms`, on gathers made with a
minimum-phase wavelet. On zero-phase gathers it reports both `first_break_ms` and
`waveform_onset_ms`, and neither is the primary measure. The picker is not tuned to absorb the
difference ([R-007](../docs/decisions/R-007-reference-instant-minimum-phase.md)).

**Why this format.** The file is plain CSV keyed by the same IDs as the SEG-Y headers. These are
the same key columns sepick uses for its picks (V5 §15), so picks and references join row by row,
and NULL is an empty cell in both
([conventions.md](../docs/architecture/conventions.md#picks-output-v5-15)).
