# S-006: Dependency on the PyPI package `filterpicker`

| Type | Status | Date | Decided by |
|---|---|---|---|
| Software | Accepted | 2026-12-19 | Project owner, in chat ("PyPI package", for R-010) |

## Context

R-010 compares FilterPicker (Lomax et al. 2012) with the onset likelihood. The PyPI package
`filterpicker` 1.1.0 is Matteo Bagagli's NumPy implementation of it:

- licensed MIT;
- pure Python with NumPy, and a loop over samples;
- last released in May 2022;
- it lists `numpy`, `matplotlib` and `pytest` as runtime requirements.

## Decision

1. **`filterpicker>=1.1` is a runtime dependency** in `pyproject.toml`, and `uv.lock` pins
   1.1.0.
   - The installed module was checked against the source on GitHub (`mbagagli/filterpicker`,
     branch `master`), and the two are identical.
   - Through the package, `pytest` becomes a runtime dependency as well.
2. **Only `sepick.benchmarks.filter_picker` imports it.**
   - The wrapper validates the settings.
   - It skips traces that are all zeros or hold a non-finite sample.
   - It returns sample indices, and discards the uncertainty.

## Alternatives considered

| Option | Why not |
|---|---|
| A port of the algorithm into sepick | More work, and it would need its own validation. The owner chose the package |
| Vendoring the package's source | Its MIT license allows it, but a pinned dependency keeps the provenance clear |

## Evidence

- Owner decision in chat, 2026-12-19.
- `tests/test_filter_picker.py`.

## Consequences

- It runs at about 2 s per gather of 201 traces on the development machine.
- The package is unmaintained since 2022. If it stops installing on Python 3.11 or on Windows,
  vendoring or porting it needs a new decision.
- Windows: not checked yet.
