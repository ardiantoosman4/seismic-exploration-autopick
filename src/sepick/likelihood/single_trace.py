r"""Single-trace onset log-likelihood ratio (V5 §5; M5).

On a trace with samples d_0 ... d_{N-1} (the whole record), an onset at sample k splits it into
noise (samples before k) and signal (samples from k on). Each segment is zero-mean Gaussian, with
its variance estimated by maximum likelihood:

    sigma1^2(k) = (1/k) sum_{i<k} d_i^2,    sigma2^2(k) = (1/(N-k)) sum_{i>=k} d_i^2,
    sigma0^2 = (1/N) sum_i d_i^2            (H_0: noise throughout).

The log-likelihood ratio of V5 §5 with these estimates (the 2*pi and constant terms cancel):

    Lambda_single(t_k) = (N/2) log sigma0^2 - (k/2) log sigma1^2(k) - ((N-k)/2) log sigma2^2(k),
    t_k = t_first + k dt,

where sigma2^2(k) > sigma1^2(k), and Lambda_single(t_k) = 0 elsewhere (R-009). V5 §5's H_1 has
noise before t and signal after it, so the variance can only rise at the onset. Where the
estimates show no rise, the maximum likelihood under that constraint is that of H_0
(sigma1^2 = sigma2^2 = sigma0^2), and Lambda is 0. Without the constraint, a trace with strong
early energy and a long quiet tail has its largest Lambda where the energy dies away.

Lambda is dimensionless (code name ``onset_llr``, notation.md). It is defined where both segments
have at least ``min_segment`` samples, and NaN elsewhere. Each variance is floored at
``variance_floor_relative`` times sigma0^2, which guards against the logarithm of zero. A trace
whose sigma0^2 is zero has no onset: Lambda is NaN throughout.

The single-trace pick is the sample of largest Lambda (single_trace_onset design, Method, step 3).
A trace where Lambda is nowhere positive has no onset: H_1 is never more likely than H_0.
"""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray


def onset_llr(
    data: NDArray[np.floating], min_segment: int, variance_floor_relative: float
) -> NDArray[np.float64]:
    """Lambda_single(t_k) for every sample k of each trace.

    ``data`` has shape (n_samples,) or (n_traces, n_samples); the result has the same shape.
    ``min_segment`` is in samples (>= 1); ``variance_floor_relative`` is dimensionless (> 0).
    """
    if min_segment < 1:
        raise ValueError(f"min_segment is {min_segment} samples; it must be at least 1.")
    if not variance_floor_relative > 0:
        raise ValueError(f"variance_floor_relative is {variance_floor_relative}; it must be > 0.")
    d2 = np.atleast_2d(np.asarray(data, dtype=np.float64)) ** 2
    n_traces, n = d2.shape
    zeros = np.zeros((n_traces, 1))
    head = np.concatenate([zeros, np.cumsum(d2, axis=1)], axis=1)[:, :n]  # sum over i < k
    tail = np.cumsum(d2[:, ::-1], axis=1)[:, ::-1]  # sum over i >= k, without cancellation
    k = np.arange(n, dtype=np.float64)
    var0 = head[:, -1:] + d2[:, -1:]
    var0 = var0 / n
    floor = variance_floor_relative * var0
    with np.errstate(divide="ignore", invalid="ignore"):
        var1 = np.maximum(head / k, floor)
        var2 = np.maximum(tail / (n - k), floor)
        llr = 0.5 * (n * np.log(var0) - k * np.log(var1) - (n - k) * np.log(var2))
    llr = np.where(var2 > var1, llr, 0.0)  # H_1 allows only a rise in variance (R-009)
    defined = (k >= min_segment) & (n - k >= min_segment)
    llr = np.where(defined & (var0 > 0), llr, np.nan)
    return llr.reshape(np.shape(data))


def best_onset(llr: NDArray[np.floating]) -> NDArray[np.int64]:
    """Sample index of the largest Lambda per trace (last axis).

    -1 where no Lambda is positive (none defined, or no rise in variance anywhere).
    """
    llr = np.atleast_2d(np.asarray(llr, dtype=np.float64))
    defined = (llr > 0).any(axis=1)
    index = np.full(llr.shape[0], -1, dtype=np.int64)
    if defined.any():
        index[defined] = np.nanargmax(llr[defined], axis=1)
    return index
