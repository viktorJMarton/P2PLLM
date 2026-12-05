# WORK-0003 evidence

No implementation, model benchmark or security evidence yet. Add reproducible commands/results when executed.

## Stage A plaintext reference, 2026-12-05

Run `goal-projection-reference-20261205`, baseline `6cef6fbb6a9610d7e43b269ac45d44b7c5e42c7c`.
`python tools/measure_projection_reference.py` compares a column-oriented
arbitrary-width integer oracle with row-oriented modular arithmetic on five
structured fixtures and 30 pinned seeds for each shape. Measured on Linux
x86_64/Python 3.12.16; exit 0. No user data, weights, keys or shares were used.

| Depth × width | Cases | Maximum integer discrepancy | Median integer oracle | Median modular emulation |
| --- | ---: | ---: | ---: | ---: |
| 64 × 128 | 35 | 0 | 0.832 ms | 0.889 ms |
| 256 × 512 | 35 | 0 | 12.980 ms | 15.519 ms |

Linux process high-water RSS (including interpreter and fixture generation):
15,744 KiB; total 2.565 s using `time.perf_counter` and
`resource.getrusage(RUSAGE_SELF).ru_maxrss`. Medians exclude fixture
generation. This is a Python numerical reference, not an optimized runtime
comparison, model benchmark, private protocol, or two-device measurement.
Stage B requires an independently reviewed, pinned backend and real setup
and preprocessing; no registry entry changed.
