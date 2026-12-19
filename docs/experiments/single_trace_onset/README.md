# single_trace_onset

**Milestone:** M5 · **Status:** Designed · **Design approved by owner:** 2026-12-19, including
the seven design choices listed under *Method*

## Objective

Build and score the first picker: the single-trace onset of V5 §5, with trace QC and optional
filtering ([STATUS.md, M5](../../../STATUS.md#m5-single-trace-onset-detection)).

- Compute the Gaussian variance-change log-likelihood ratio $\Lambda_{\text{single},j}(t)$ on each
  trace, and pick each trace on its own, at the maximum of $\Lambda$.
- Flag dead traces, and check the flags against traces known to be dead.
- Compare the picks with the reference CSV files: V5 §14.1 accuracy and §14.2 coverage, per
  scenario and noise level.

M5 uses no spatial information: no neighbouring traces, moveout or DP. Those come in M6 to M8,
and M10's ablation "single-trace onset" will reuse this picker.

## Hypothesis

1. **Clean minimum-phase gathers.** The picks land a few milliseconds after `first_break_ms`.
   The wavelet starts at the arrival time but rises gradually, so the variance changes after it.
   Forward-modelling-seismic measured its 2 % threshold onset 3 to 12 ms after the arrival on
   these gathers: its D-016 for the flat gather, and its Phase 11 report for the minimum-phase
   `topo_dip_undulating`. The prediction is a positive median signed error of under
   10 ms.
2. **Ricker gather.** The picks lie tens of milliseconds before `first_break_ms`, near
   `waveform_onset_ms`, because the zero-phase wavelet starts before the arrival (R-007).
3. **Noise.** The error grows as the SNR falls. At low SNR, weak arrivals are missed and later,
   stronger phases are picked instead: on the head waves far from the shot, and on the arrivals
   along the surface of `topo_dip_undulating`, which are up to ten times weaker. Preferring the
   first arrival is M6's task, so M5 reports these misses, not fixes them.
4. **Trace QC** flags exactly the traces muted to zeros (code 2), and no other trace.

## Inputs

- **Gathers:** the development gathers of `data/catalog.yaml` ([R-008](../../decisions/R-008-dataset-splits.md)):

  | Gather | Scenario | Wavelet | Scored against |
  |---|---|---|---|
  | `flat_two_layer_minimum_phase` | flat | minimum phase | `first_break_ms` |
  | `topo_dip_undulating_minimum_phase` | undulating | minimum phase | `first_break_ms` |
  | `topo_dip_undulating` | undulating | Ricker | both columns, neither primary (R-007) |

- **Processed copies, requested from forward-modelling-seismic** (design choice 4). They are made
  from the two minimum-phase runs by its `export` command, without rerunning SPECFEM2D:
  - **noise:** zero-mean Gaussian, band-limited to 2–40 Hz, at SNR 20, 10, 5 and 0 dB, with a
    fixed seed. The level is relative to the median trace RMS of the gather;
  - **dead traces:** one copy per model, with channels muted to zeros and marked code 2. It has
    an isolated dead receiver, two adjacent ones, and five adjacent ones (V5 §13.5).

  That makes ten copies, catalogued in the development split with their model (R-008). Each
  takes the clean gather's reference file, renamed, as data/README.md describes. *Delivered on
  2026-12-19, after the design was approved.* Forward-modelling-seismic reports that the measured
  SNR equals the target on every trace, and that the muted channels are zero with code 2. Its
  SNR is relative to the gather's median trace RMS, so a trace's own SNR differs from the
  nominal level by its RMS relative to that median.
  - The SNR of each noisy copy is recorded in a new catalogue field (design choice 5).
  - On a muted copy, the join reports the dead traces as "dead traces with a time", as expected.
- **Picker parameters:** `configs/baseline.yaml`, the first version of the picker config
  (conventions.md).
- **Config:** `experiments/single_trace_onset/config.yaml`, which names the gathers by catalogue
  ID and the picker config.

## Method

### 1. Trace QC (`preprocessing/trace_qc.py`)

A trace is unusable, so not picked, when any of these holds:
- it is marked dead in its header (trace identification code 2);
- it has any non-finite sample;
- it is all zeros;
- it is flat: its standard deviation is at most $10^{-6}$ times the median standard deviation of
  the gather's traces.

The result is the mask $q_j$ (`valid`, notation.md). Each reason is reported per trace.

### 2. Preprocessing (`preprocessing/filtering.py`)

- **The baseline applies no filter.** The noise requested is band-limited to the signal's band,
  so a band-pass would remove little of it.
- **A band-pass variant is computed alongside, on every gather.** It is a causal Butterworth
  filter of order 4, 2–40 Hz, applied forward only, so no energy moves before the onset.
  - The filter delays the signal. The variant reports the picks as they are, together with the
    filter's group delay at 12 Hz. Nothing is corrected.
  - A zero-phase filter is not used, since it would put energy before the onset.

### 3. Onset likelihood and pick (`likelihood/single_trace.py`)

On trace $j$, with $N$ samples $d_1,\dots,d_N$ over the whole record, let the onset be at sample
$k$. Samples before $k$ are noise and samples from $k$ on are signal. Each segment is modelled as
zero-mean Gaussian, with its variance estimated by maximum likelihood:
$\hat\sigma_1^2(k)=\frac1{k}\sum_{i<k}d_i^2$, $\hat\sigma_2^2(k)=\frac1{N-k}\sum_{i\ge k}d_i^2$,
and $\hat\sigma_0^2=\frac1N\sum_i d_i^2$ under $H_0$. Then, as in V5 §5:

$$
\Lambda_{\text{single},j}(t_k)=\tfrac N2\log\hat\sigma_0^2-\tfrac k2\log\hat\sigma_1^2(k)
-\tfrac{N-k}2\log\hat\sigma_2^2(k),\qquad t_k=t_{\text{first}}+k\,\Delta t .
$$

- Each segment has at least $m$ samples. In the baseline $m$ is 20 ms, so no onset is picked
  within 20 ms of either end of the record.
- Each variance is floored at $10^{-12}\hat\sigma_0^2$. On the clean gathers the samples before
  the arrival are not exactly zero, so the floor only guards against an exact zero.
- $\Lambda$ is computed for every $k$ at once, from cumulative sums.
- **The single-trace pick** is the sample where $\Lambda$ is largest: $\hat t_j=\arg\max_k\Lambda(t_k)$.
  Its precision is one sample; there is no sub-sample interpolation.
- The window is the whole record, which starts before the shot (−80 or −100 ms). This lets the
  Ricker gather's early onsets be picked too.
- Every trace that passes QC is accepted, with no confidence threshold. Rejecting picks is M8's
  pick validation.

The code name of $\Lambda$ is `onset_llr` (notation.md). It is dimensionless.

### 4. Scoring (`evaluation/accuracy.py`, `coverage.py`)

Per gather and per preprocessing variant:
- **Coverage** (V5 §14.2): accepted traces divided by all traces.
- **QC against the known dead traces:** the traces flagged and the traces missed, by ID.
- **Accuracy** (V5 §14.1), over the accepted traces that have a reference time:
  - MAE, RMSE and the median absolute error;
  - the share within 1 sample, within 2 samples, and within a 5 ms tolerance (design choice 3);
  - the **signed** mean and median error, $\hat t_j-t_j^{\text{ref}}$, so that a systematic offset
    is reported as found (R-007).
- **Reference columns:**
  - on minimum-phase gathers, against `first_break_ms`;
  - on the Ricker gather, against `first_break_ms` and `waveform_onset_ms`, neither primary.
- **Breakdown:** the same metrics per path kind where the reference file has a `path` column
  (direct, direct along the surface, refracted), and per 300 m offset band.
- **Per-trace values:** each pick, its reference time and the reason for any QC flag are written
  into `metrics.json`.

### 5. The run

`experiments/single_trace_onset/run.py`:
1. Reads the catalogue and checks each named gather's hashes, as `dataset_check` does.
2. Applies QC, each preprocessing variant, $\Lambda$ and the pick.
3. Joins the picks to the reference with `join_reference` and scores them.
4. Writes per gather a figure (local only): the gather, the picks and the reference times
   against offset.

### Design choices for the owner

1. **The likelihood and pick** are as in step 3: zero-mean Gaussian segments over the whole
   record, a minimum segment of 20 ms, a variance floor of $10^{-12}$ of $\hat\sigma_0^2$, and a
   pick at the maximum of $\Lambda$.
2. **Filtering:** none in the baseline, plus a causal 2–40 Hz band-pass variant, both reported.
3. **Metrics:** those of V5 §14.1 with a 5 ms tolerance, the signed error required by R-007,
   coverage over all traces, and the breakdown per path kind and offset band.
4. **The ten processed copies from forward-modelling-seismic,** as listed under *Inputs*:
   band-limited noise at 20, 10, 5 and 0 dB, and one copy with dead traces, for each of the two
   minimum-phase models. On approval the request goes to that project's session, quoting the
   approval. Committing there remains the owner's to approve.
5. **A new catalogue field, `snr_db`,** the nominal SNR of a noisy copy. It is required when
   `degradations` lists `noise`, and absent otherwise.
6. **`preprocessing/envelope.py` moves from M5 to M7.** V5 uses envelopes only for stacking
   (§7.2), so M5 has no use for one.
7. **A new experiment name, `single_trace_onset`.** The planned per-scenario experiments, such as
   `flat_topography`, evaluate the full picker in M9.

## Success criteria

Fixed before the first run. M5's criteria require results to be reported, with no accuracy
threshold.

**Unit tests:**
- on an array with a known variance change, $\Lambda$ peaks at that change (M5 criterion 1);
- QC flags code-2, all-zero, flat and non-finite traces, on SEG-Y files written to `tmp_path`;
- the causal filter puts no energy before an impulse;
- the accuracy and coverage metrics on hand-computed cases.

**Validity of the run.** If any of these fails, the run is a bug to fix, not a result:
- every gather's hashes match the catalogue;
- on each muted copy, QC flags exactly the muted channels (M5 criterion 2);
- on the clean gathers, QC flags no trace.

**Reported** (M5 criterion 3): the accuracy and coverage per gather, so per scenario and noise
level, for both preprocessing variants.

## Expected outputs

- `metrics.json`:
  - per gather and variant: coverage, QC flags, the accuracy metrics and their breakdown, and the
    per-trace values;
  - a summary table by scenario and SNR.
- Figures, local only (S-003): per gather, the traces with the picks and the reference times.

## Results

None yet.
