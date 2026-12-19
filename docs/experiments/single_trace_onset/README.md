# single_trace_onset

**Milestone:** M5, completed (approved by the owner 2026-12-19) · **Status:** [Deviation 1](#deviation-1-a-one-sided-likelihood) adopted
([R-009](../../decisions/R-009-one-sided-onset-likelihood.md)), rerun reported; [amendment 1](#amendment-1-filterpicker)
([R-010](../../decisions/R-010-filterpicker-comparison.md)) reported; [amendment 2](#amendment-2-tuned-filterpicker) ([R-011](../../decisions/R-011-filterpicker-tuning.md)) reported · **Design approved by owner:** 2026-12-19,
including the seven design choices listed under *Method*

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

*Amended by [deviation 1](#deviation-1-a-one-sided-likelihood)
([R-009](../../decisions/R-009-one-sided-onset-likelihood.md)):* $\Lambda$ is 0 where
$\hat\sigma_2^2(k)\le\hat\sigma_1^2(k)$, and a trace whose $\Lambda$ is nowhere positive has no
onset.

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

*Superseded by the [results of deviation 1](#results-of-deviation-1). This run used the two-sided
likelihood, from commit `20c6507`.*

**Evidence:** run [`20261219-135024-baseline`](evidence/20261219-135024-baseline/), from commit `20c6507` with a clean working
tree (macOS). Every number below is in its `metrics.json`. The run covers all 13 catalogued
gathers: the three clean ones and the ten processed copies, which `dataset_check` run
`20261219-135023-baseline` checked from the same commit.

**Validity of the run**

| Check | Result | Passed |
|---|---|---|
| Both hashes of every gather equal the catalogue's | 13 of 13 | yes |
| QC flags exactly the known dead traces | 8 of 8 on each dead-trace copy, and none on any other gather | yes |

The band-pass variant's group delay at 12 Hz is 17.13 ms.

**Accuracy against `first_break_ms`.** For each gather: MAE and the median signed error in ms,
then the share within 2 samples and within 5 ms. Coverage is 1.000 on every gather, except
0.960 (193 of 201 traces) on the two dead-trace copies.

| Gather | SNR (dB) | No filter: MAE, median signed | No filter: within 2 samples, 5 ms | Band-pass: MAE, median signed | Band-pass: within 2 samples, 5 ms |
|---|---|---|---|---|---|
| `flat_two_layer_minimum_phase` | clean | 35.12, −11.38 | 0.00, 0.30 | 26.50, +4.33 | 0.07, 0.64 |
| `flat_two_layer_minimum_phase_dead` | clean | 36.25, −11.39 | 0.00, 0.30 | 27.42, +4.33 | 0.07, 0.63 |
| `flat_two_layer_minimum_phase_snr20` | 20 | 292.31, +180.60 | 0.00, 0.00 | 300.22, +190.33 | 0.00, 0.00 |
| `flat_two_layer_minimum_phase_snr10` | 10 | 261.25, +175.61 | 0.00, 0.00 | 271.85, +197.27 | 0.00, 0.00 |
| `flat_two_layer_minimum_phase_snr5` | 5 | 262.18, +196.94 | 0.00, 0.00 | 276.63, +208.60 | 0.00, 0.00 |
| `flat_two_layer_minimum_phase_snr0` | 0 | 292.30, +273.28 | 0.00, 0.00 | 299.28, +243.33 | 0.00, 0.00 |
| `topo_dip_undulating_minimum_phase` | clean | 25.50, −13.96 | 0.15, 0.24 | 16.23, +3.54 | 0.16, 0.43 |
| `topo_dip_undulating_minimum_phase_dead` | clean | 26.42, −14.31 | 0.13, 0.21 | 16.60, +3.35 | 0.17, 0.45 |
| `topo_dip_undulating_minimum_phase_snr20` | 20 | 284.64, +202.67 | 0.00, 0.00 | 265.62, +195.24 | 0.00, 0.00 |
| `topo_dip_undulating_minimum_phase_snr10` | 10 | 282.32, +207.67 | 0.00, 0.00 | 299.47, +222.70 | 0.00, 0.00 |
| `topo_dip_undulating_minimum_phase_snr5` | 5 | 271.98, +206.21 | 0.00, 0.00 | 283.43, +218.24 | 0.00, 0.00 |
| `topo_dip_undulating_minimum_phase_snr0` | 0 | 277.31, +199.93 | 0.00, 0.00 | 271.67, +193.12 | 0.00, 0.00 |

**The Ricker gather `topo_dip_undulating`** (both columns, neither primary). Median signed error
without a filter: −101.22 ms against `first_break_ms` and −31.72 ms against `waveform_onset_ms`;
with the band-pass, −91.07 and −21.80 ms. No pick is within 5 ms of either column.

**Median signed error by offset band** (ms, no filter):

| Gather | 0–300 m | 300–600 m | 600–900 m | 900–1200 m | 1200–1500 m | 1500–1800 m |
|---|---|---|---|---|---|---|
| `flat_two_layer_minimum_phase` | −18.6 | −13.1 | −11.7 | −11.2 | −4.7 | −4.7 |
| `flat_two_layer_minimum_phase_snr20` | +826.8 | +202.3 | +132.6 | +88.1 | +141.3 | +204.3 |
| `topo_dip_undulating_minimum_phase` | −22.3 | −19.5 | −11.1 | −7.3 | −6.0 | −7.6 |
| `topo_dip_undulating_minimum_phase_snr20` | +733.8 | +270.1 | +213.1 | +148.8 | +87.7 | +126.9 |

**By path kind**, on the clean minimum-phase `topo_dip_undulating`: median signed error, then the
share within 5 ms.

| Path | Traces | No filter | Band-pass |
|---|---|---|---|
| Straight direct | 90 | −21.3 ms, 0.00 | −1.5 ms, 0.54 |
| Direct along the surface | 102 | −5.3 ms, 0.47 | +6.7 ms, 0.28 |
| Refracted | 9 | −6.5 ms, 0.00 | +3.0 ms, 1.00 |

**Against the hypotheses**

1. **Refuted.** On the clean minimum-phase gathers without a filter, the picks come *before*
   `first_break_ms`, not after it. The median signed error is −11.38 ms (flat) and −13.96 ms
   (undulating), and it is most negative near the shot.
   - Inspecting a few traces outside the run shows faint energy before the kinematic time, orders
     of magnitude below the arrival. $\Lambda$ depends only on ratios of variances, so on
     noise-free traces it picks where that faint energy starts.
   - Near the shot, a few clean traces fail outright. Within 45 m of it, 9 traces (flat) and 7
     (undulating) are picked more than 50 ms late without a filter, up to 553.6 and 559.8 ms late.
     This is the same variance-decrease split as under noise (hypothesis 3). It is why the RMSE
     (115.60 and 81.59 ms) is far larger than the MAE. These counts come from the per-trace values
     in `metrics.json`.
   - With the band-pass the median is +4.33 and +3.54 ms, the size the hypothesis predicted. But
     the filter delays the signal by about its group delay, 17.13 ms at 12 Hz, so this does not
     support the hypothesis's mechanism.
2. **Partly confirmed.** On the Ricker gather the picks lie about 100 ms before
   `first_break_ms`, as predicted in sign. They are not near `waveform_onset_ms`, though: about
   30 ms before it (median −31.72 ms without a filter).
3. **Partly confirmed.** Weak arrivals are missed under noise, but the error does not grow as the
   SNR falls. It is already at its worst at 20 dB. Without a filter, the median pick is 176 to
   273 ms late at every noise level, and no pick is within 5 ms.
   - **Near the shot.** The band nearest the shot is the worst (+826.8 and +733.8 ms at 20 dB),
     although the first arrival is strongest there.
     - The likely cause is in the likelihood as designed, not in the data: the two-segment model
       also fits a variance *decrease*. On a noisy near trace, inspected outside the run, the
       best single split is where the strong early energy dies away into a long quiet tail.
     - V5 §5 defines $H_1$ as noise before $t$ and signal after it, which is a variance increase.
   - **Farther out,** in the same inspection, the picks land on later, stronger phases, as the
     hypothesis expected.
     - The nominal SNR is relative to the gather's median trace RMS over the whole record.
     - The first arrivals far from the shot are much weaker than that median, so their own SNR
       is far below the nominal level.
4. **Confirmed.** QC flags exactly the muted channels, and no trace of any other gather.

### Deviation 1: a one-sided likelihood

*Adopted on 2026-12-19
([R-009](../../decisions/R-009-one-sided-onset-likelihood.md)).* The owner first chose to review M5
without it ("Review M5 as is"). Then the owner asked for the near-shot misses to be corrected
("correct it, why near the shot so many miss pick").

**Why the picks fail near the shot.** $\Lambda$ weights each segment's log-variance by its
length.
- Near the shot the arrival comes within about 30 ms of the shot, and the record starts 80 or
  100 ms before it. So the quiet segment before the arrival has only about 100 samples.
- After the trace's strong energy, the direct wave and the first reflection, a quiet tail of about
  1000 samples runs to the end of the record.
- The split where that energy dies away therefore outscores the split at the arrival. That split
  is the near-shot picks at about 550 to 580 ms in the results above.

- **The change.** Restrict $\Lambda$ to an increase in variance, as V5 §5's $H_1$ states. Where
  $\hat\sigma_2^2(k)\le\hat\sigma_1^2(k)$, the maximum likelihood under $H_1$ is that of $H_0$, so
  $\Lambda(t_k)=0$. Elsewhere the formula is unchanged.
- **No onset.** A trace whose $\Lambda$ is nowhere positive has no onset, and its pick is not
  accepted. This follows from the change: $H_1$ is then never more likely than $H_0$.
- **What it addresses.** The near-shot failures, on clean and noisy gathers. It does not make
  the picker prefer a weak first arrival over a stronger later phase, which is M6's task.
- **The rerun.** All 13 gathers are rerun with the same config, under the label `deviation1`. Run
  `20261219-135024-baseline` stays as the record of the two-sided form.

## Results of deviation 1

**Evidence:** run [`20261219-140034-deviation1`](evidence/20261219-140034-deviation1/), from commit `8684fb2` with a clean working
tree (macOS). It uses the same config as the first run except the label, on the same 13 gathers.
Every number below is in its `metrics.json`; the counts of misses come from its per-trace values.

**Validity of the run:** both checks pass again. All 13 gathers' hashes match. QC flags exactly
the 8 muted traces on each dead-trace copy, and nothing elsewhere. Every trace that passes QC has
a positive $\Lambda$ somewhere, so coverage is 1.000 on every gather, and 0.960 on the two
dead-trace copies.

**The near-shot misses are gone.**
- Within 45 m of the shot, no trace of any minimum-phase gather is picked more than 50 ms from
  `first_break_ms`, with or without the filter.
- In the first run there were 9 such traces on every flat gather and 7 on every undulating one
  (fewer with the band-pass on the clean ones).
- On the clean gathers the RMSE falls from 115.60 to 12.75 ms (flat) and from 81.59 to 15.49 ms
  (undulating), without a filter.

**Accuracy against `first_break_ms`.** For each gather: MAE and the median signed error in ms,
then the share within 2 samples and within 5 ms.

| Gather | SNR (dB) | No filter: MAE, median signed | No filter: within 2 samples, 5 ms | Band-pass: MAE, median signed | Band-pass: within 2 samples, 5 ms |
|---|---|---|---|---|---|
| `flat_two_layer_minimum_phase` | clean | 11.48, −11.70 | 0.00, 0.30 | 4.60, +4.33 | 0.07, 0.66 |
| `flat_two_layer_minimum_phase_dead` | clean | 11.63, −11.70 | 0.00, 0.30 | 4.61, +4.33 | 0.07, 0.65 |
| `flat_two_layer_minimum_phase_snr20` | 20 | 130.52, +139.33 | 0.01, 0.08 | 140.71, +150.33 | 0.00, 0.00 |
| `flat_two_layer_minimum_phase_snr10` | 10 | 155.56, +153.33 | 0.01, 0.04 | 166.46, +163.33 | 0.00, 0.00 |
| `flat_two_layer_minimum_phase_snr5` | 5 | 173.21, +157.62 | 0.01, 0.03 | 185.98, +169.29 | 0.00, 0.00 |
| `flat_two_layer_minimum_phase_snr0` | 0 | 193.74, +157.29 | 0.01, 0.03 | 209.30, +168.63 | 0.00, 0.00 |
| `topo_dip_undulating_minimum_phase` | clean | 12.92, −14.45 | 0.15, 0.24 | 5.43, +3.25 | 0.17, 0.45 |
| `topo_dip_undulating_minimum_phase_dead` | clean | 13.32, −14.79 | 0.13, 0.21 | 5.35, +3.02 | 0.18, 0.46 |
| `topo_dip_undulating_minimum_phase_snr20` | 20 | 142.84, +151.85 | 0.00, 0.04 | 144.10, +153.62 | 0.00, 0.00 |
| `topo_dip_undulating_minimum_phase_snr10` | 10 | 171.09, +181.85 | 0.01, 0.01 | 184.19, +195.12 | 0.00, 0.00 |
| `topo_dip_undulating_minimum_phase_snr5` | 5 | 181.56, +186.81 | 0.00, 0.01 | 186.69, +194.48 | 0.00, 0.01 |
| `topo_dip_undulating_minimum_phase_snr0` | 0 | 175.94, +161.12 | 0.00, 0.01 | 188.99, +153.56 | 0.00, 0.01 |

**The Ricker gather `topo_dip_undulating`** is unchanged. Its median signed error without a
filter is −102.44 ms against `first_break_ms` and −31.83 ms against `waveform_onset_ms`. With the
band-pass it is −92.31 and −22.46 ms. No pick is within 5 ms of either column.

**By offset band, without a filter:** median signed error in ms, then the share within 5 ms.

| Gather | 0–300 m | 300–600 m | 600–900 m | 900–1200 m | 1200–1500 m | 1500–1800 m |
|---|---|---|---|---|---|---|
| `flat_two_layer_minimum_phase` | −18.7, 0.00 | −13.1, 0.00 | −11.7, 0.00 | −11.2, 0.00 | −4.7, 1.00 | −4.7, 1.00 |
| `flat_two_layer_minimum_phase_snr20` | +8.5, 0.32 | +202.3, 0.00 | +132.6, 0.00 | +88.1, 0.00 | +141.3, 0.00 | +204.3, 0.00 |
| `flat_two_layer_minimum_phase_snr0` | +12.7, 0.14 | +203.4, 0.00 | +149.0, 0.00 | +119.0, 0.00 | +347.8, 0.00 | +383.3, 0.00 |
| `topo_dip_undulating_minimum_phase` | −22.6, 0.00 | −19.5, 0.00 | −11.1, 0.35 | −7.3, 0.50 | −6.0, 0.35 | −7.6, 0.00 |
| `topo_dip_undulating_minimum_phase_snr20` | +10.2, 0.21 | +267.7, 0.00 | +213.1, 0.00 | +148.8, 0.00 | +87.7, 0.00 | +126.9, 0.00 |
| `topo_dip_undulating_minimum_phase_snr0` | +17.4, 0.03 | +238.6, 0.00 | +188.4, 0.03 | +141.0, 0.00 | +127.7, 0.00 | −414.6, 0.00 |

**By path kind**, on the minimum-phase `topo_dip_undulating`: median signed error, then the
share within 5 ms.

| Path | Traces | Clean, no filter | Clean, band-pass | 20 dB, no filter | 20 dB, band-pass |
|---|---|---|---|---|---|
| Straight direct | 90 | −21.4 ms, 0.00 | −3.3 ms, 0.58 | +54.5 ms, 0.09 | +44.9 ms, 0.00 |
| Direct along the surface | 102 | −5.3 ms, 0.47 | +6.7 ms, 0.28 | +195.4 ms, 0.00 | +206.3 ms, 0.00 |
| Refracted | 9 | −6.5 ms, 0.00 | +3.0 ms, 1.00 | +46.3 ms, 0.00 | +57.0 ms, 0.00 |

**Against the hypotheses**

1. **Refuted, as in the first run.** On the clean minimum-phase gathers without a filter, the
   picks still come before `first_break_ms`: −11.70 ms (flat) and −14.45 ms (undulating) median.
   With the band-pass the median is +4.33 and +3.25 ms, which includes the filter's delay
   (17.13 ms at 12 Hz).
2. **Partly confirmed, as in the first run.** On the Ricker gather the picks lie about 100 ms
   before `first_break_ms`, and about 32 ms before `waveform_onset_ms`.
3. **Confirmed.** The MAE now grows as the SNR falls: on the flat gather from 130.52 ms at 20 dB
   to 193.74 ms at 0 dB, and on the undulating gather from 142.84 ms at 20 dB to 181.56 ms at
   5 dB (175.94 ms at 0 dB).
   - Near the shot (0–300 m), where the first arrival is strongest, the median error is now
     +8.5 to +17.4 ms at 20 and 0 dB.
   - Beyond 300 m the picks are still 88 to 383 ms late: weak arrivals are missed and later,
     stronger phases are picked, as the hypothesis expected. Preferring the first arrival is
     M6's task.
   - The one exception is the farthest band of the undulating gather at 0 dB, where the picks
     come 414.6 ms early, in the noise before the arrival.
   - On the undulating gather at 20 dB, the arrivals along the surface are missed most
     (+195.4 ms), as the hypothesis expected.
4. **Confirmed.** QC flags exactly the muted channels, and no trace of any other gather.

## Amendment 1: FilterPicker

*Decided by the owner on 2026-12-19 ([R-010](../../decisions/R-010-filterpicker-comparison.md),
[S-006](../../decisions/S-006-filterpicker-dependency.md)).* The owner asked for FilterPicker
(Lomax, Satriano and Vassallo 2012). It is scored beside $\Lambda$, not in place of it, because
M6 to M8 build on $\Lambda$.

**Method.**
- `benchmarks/filter_picker.py` runs the PyPI package `filterpicker` 1.1.0 on each trace that
  passes QC, after each preprocessing variant. The pick is FilterPicker's first pick.
- A trace with no pick is not accepted, so coverage can fall below 1.
- FilterPicker's uncertainty output is discarded (R-001).
- Everything else follows the design: the gathers, the reference columns, the metrics and the
  checks.
- The config adds the `filter_picker` block, and its label is `amendment1`.

**Settings** (sample interval 1 ms), chosen by the owner and not tuned:

| Setting | Value | Why |
|---|---|---|
| `filter_window_s` | 0.256 s | Bands down to 7.8 Hz, covering the 12 Hz wavelet |
| `longterm_window_s` | 0.05 s | Triggers within it are discarded, and the records start only 80 to 100 ms before the shot |
| `t_up_s` | 0.02 s | The package default in samples |
| `threshold_1`, `threshold_2` | 10, 10 | The package defaults |

**What to expect.** A look at three gathers before the run, outside it, suggests that:
- on the clean gathers, FilterPicker triggers long before the arrival. Its characteristic
  function does not depend on scale, and the faint energy before the arrival is enough to
  trigger it;
- on the noisy copies, its characteristic function rarely stays above S2 for `t_up_s`. With a
  50 ms long-term window, its running mean adapts within a period of the 12 Hz wavelet.

The run reports what happens on all 13 gathers.

**Success criteria.** None beyond those of the design: the validity checks must pass, and the
results are reported.

### Results of amendment 1

*FilterPicker's results are superseded by the [results of amendment 2](#results-of-amendment-2),
which use tuned settings.*

**Evidence:** run [`20261219-141057-amendment1`](evidence/20261219-141057-amendment1/), from commit
`44188d4` with a clean working tree (macOS). Every number below is in its `metrics.json`. The
apparent velocities are fitted to its per-trace picks.

**Validity of the run:**
- Both checks pass.
- $\Lambda$'s picks are identical, trace by trace, to those of run `20261219-140034-deviation1`.
  So the [results of deviation 1](#results-of-deviation-1) stand for $\Lambda$.

**FilterPicker against `first_break_ms`**, without a filter. Coverage is the share of all 201
traces with a pick. The band-pass variant gives nearly the same numbers on the clean gathers.

| Gather | SNR (dB) | Coverage | MAE (ms) | Median signed (ms) | Within 5 ms |
|---|---|---|---|---|---|
| `flat_two_layer_minimum_phase` | clean | 1.000 | 308.02 | −347.04 | 0.00 |
| `flat_two_layer_minimum_phase_dead` | clean | 0.960 | 305.14 | −344.71 | 0.00 |
| `flat_two_layer_minimum_phase_snr20` | 20 | 0.005 (1 trace) | 8.67 | −8.67 | 0.00 |
| `flat_two_layer_minimum_phase_snr10`, `_snr5`, `_snr0` | 10, 5, 0 | 0.000 | — | — | — |
| `topo_dip_undulating_minimum_phase` | clean | 1.000 | 333.84 | −354.79 | 0.00 |
| `topo_dip_undulating_minimum_phase_dead` | clean | 0.960 | 331.43 | −347.43 | 0.00 |
| `topo_dip_undulating_minimum_phase_snr20` | 20 | 0.010 (2 traces) | 4.05 | −4.05 | 1.00 |
| `topo_dip_undulating_minimum_phase_snr10`, `_snr5`, `_snr0` | 10, 5, 0 | 0.000 | — | — | — |

On the Ricker gather `topo_dip_undulating`, coverage is 0.945. The median signed error is
−458.80 ms against `first_break_ms` and −387.95 ms against `waveform_onset_ms`, and no pick is
within 5 ms.

**Findings**

1. **On the clean gathers, every FilterPicker pick comes before the arrival,** by a median of
   347 ms (flat) and 355 ms (undulating).
   - Its characteristic function does not depend on scale, so it triggers on the faint energy
     ahead of the arrival.
   - That energy forms a linear event. Fitted against offset from 400 m on, the picks have an
     apparent velocity of 2370 m/s and an intercept of −148 ms on the flat gather. On the
     undulating gather they give 2272 and 2774 m/s, with intercepts of −202 and −156 ms, on the
     two sides of the shot.
   - An event that would reach the shot before the shot fires is not physical. Its cause is not
     known here: it is a question for forward-modelling-seismic. $\Lambda$'s early picks on
     the clean gathers (11 to 14 ms) may come from the same energy.
2. **On the noisy copies, FilterPicker almost never picks:** 1 or 2 traces of 201 at 20 dB, and
   none at 10 dB or below.
   - A pick needs the characteristic function's mean over `t_up_s` to exceed S2 = 10.
   - With the 50 ms long-term window, the running mean and deviation adapt within a period of
     the 12 Hz wavelet, so that mean stays below 10.
   - The few picks it does make at 20 dB are within 9 ms of `first_break_ms`.
3. **With these settings $\Lambda$ does better on every gather.** This is not a fair verdict on
   FilterPicker:
   - its settings are not tuned;
   - the records leave less than 100 ms before the earliest arrivals for its long-term window.

## Amendment 2: tuned FilterPicker

*Decided by the owner on 2026-12-19 ([R-011](../../decisions/R-011-filterpicker-tuning.md)).*
- FilterPicker's settings are replaced by the best setting of
  [`filter_picker_tuning`](../filter_picker_tuning/README.md#results): filter window 0.256 s,
  long-term window 0.07 s, `t_up_s` 0.04 s, $S_1=5$, $S_2=3$.
- Everything else is as in amendment 1. The config's label is `amendment2`.
- The settings were chosen on the reported gathers, apart from the two dead-trace copies and the
  Ricker gather. FilterPicker's numbers are therefore optimistic, while $\Lambda$ is not tuned.

### Results of amendment 2

**Evidence:** run [`20261219-143830-amendment2`](evidence/20261219-143830-amendment2/), from commit
`89df0e4` with a clean working tree (macOS). Every number below is in its `metrics.json`.

**Validity of the run:**
- Both checks pass.
- $\Lambda$'s picks are again identical, trace by trace, to those of run
  `20261219-140034-deviation1`.

**Both pickers against `first_break_ms`, without a filter.** For each picker: the share of picked
traces within 5 ms, the MAE (ms) and the median signed error (ms). Coverage is 1.000 except where
stated.

| Gather | SNR (dB) | $\Lambda$: within 5 ms, MAE, median signed | FilterPicker: within 5 ms, MAE, median signed |
|---|---|---|---|
| `flat_two_layer_minimum_phase` | clean | 0.303, 11.48, −11.70 | 0.000, 303.87, −347.04 |
| `flat_two_layer_minimum_phase_snr20` | 20 | 0.080, 130.52, +139.33 | 0.100, 199.02, +20.50 |
| `flat_two_layer_minimum_phase_snr10` | 10 | 0.045, 155.56, +153.33 | 0.060, 230.46, +42.33 |
| `flat_two_layer_minimum_phase_snr5` | 5 | 0.035, 173.21, +157.62 | 0.040, 246.93, +109.64 |
| `flat_two_layer_minimum_phase_snr0` | 0 | 0.035, 193.74, +157.29 | 0.025, 282.01, +129.30 (coverage 0.990) |
| `topo_dip_undulating_minimum_phase` | clean | 0.239, 12.92, −14.45 | 0.000, 330.50, −354.79 |
| `topo_dip_undulating_minimum_phase_snr20` | 20 | 0.040, 142.84, +151.85 | 0.070, 166.99, +26.23 |
| `topo_dip_undulating_minimum_phase_snr10` | 10 | 0.015, 171.09, +181.85 | 0.045, 218.28, +85.78 |
| `topo_dip_undulating_minimum_phase_snr5` | 5 | 0.010, 181.56, +186.81 | 0.035, 241.98, +124.81 (coverage 0.995) |
| `topo_dip_undulating_minimum_phase_snr0` | 0 | 0.010, 175.94, +161.12 | 0.026, 256.94, +143.49 (coverage 0.970) |

- **The dead-trace copies** match their clean gathers, with coverage 0.960 for both pickers.
- **The Ricker gather:** FilterPicker's median signed error is −449.79 ms against
  `first_break_ms` and −379.27 ms against `waveform_onset_ms`.
- **With the band-pass,** $\Lambda$'s results are those of deviation 1. FilterPicker has fewer
  picks within 5 ms on every noisy gather, and none on the clean ones.

**Findings**

1. **On the clean gathers $\Lambda$ is far better,** and tuning does not change FilterPicker
   there. Every FilterPicker pick is still about 350 ms early, on the faint event ahead of the
   arrival (amendment 1).
2. **On the noisy gathers, tuned FilterPicker puts slightly more picks within 5 ms** than
   $\Lambda$, on 7 of the 8: up to 0.100 against 0.080 at 20 dB on the flat gather, and 0.045
   against 0.015 at 10 dB on the undulating one.
   - Its median pick is also closer to the arrival: +20.50 to +143.49 ms, against +139.33 to
     +186.81 ms for $\Lambda$.
   - But its picks scatter more, and its MAE is larger on every noisy gather: 166.99 to
     282.01 ms, against 130.52 to 193.74 ms.
3. **Neither single-trace picker is usable under noise.** At 20 dB, at most 1 trace in 10 is
   within 5 ms.
   - FilterPicker's small gain was tuned on these same gathers, while $\Lambda$ is not tuned
     (R-011).
   - $\Lambda$ stays V5's onset evidence (R-010).
   - Picking weak first arrivals under noise is the task of M6's first-arrival preference and
     M7's spatial evidence.

## Conclusions and decisions

- **[R-009](../../decisions/R-009-one-sided-onset-likelihood.md):** $\Lambda$ allows only a rise
  in variance, as V5 §5's $H_1$ states. This removed every near-shot miss on the minimum-phase
  gathers. The [results of deviation 1](#results-of-deviation-1) are M5's record.
- **On the clean minimum-phase gathers, $\Lambda$ picks 11.70 and 14.45 ms early** without a
  filter (median). The band-pass variant brings the median to +4.33 and +3.25 ms, but through
  the filter's delay, so the bias is not understood. It may come from the faint event ahead of
  the arrival, a question for forward-modelling-seismic.
- **Under noise, a single-trace picker misses weak first arrivals** beyond about 300 m from the
  shot, and picks later, stronger phases. This is M6's task (first-arrival preference) and M7's
  (spatial evidence).
- **[R-010](../../decisions/R-010-filterpicker-comparison.md) and
  [R-011](../../decisions/R-011-filterpicker-tuning.md):** FilterPicker, even tuned on these
  gathers, does not do better than $\Lambda$ in a way that matters. $\Lambda$ stays V5's onset
  evidence, and FilterPicker stays a comparison picker for M10.
- **The owner approved M5** in chat on 2026-12-19 ("Approve M5").

