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


## Stage A contract and two local contributions, 2026-12-06

Run `goal-public-projection-contract-20261206` on parent
`aa046c57e04e5e28749c8fbc1f4fd816f04646c3`. The two planned public
synthetic shapes use exact bounded integers, canonical residues, strict
shape/range validation, centered decode and one exact owner-side
division by 16,384. The modulus choice is an arithmetic sanity check,
not a protocol or security parameter. Silent coercion or truncation is
not allowed. Even a wrong result within the workload bound would
require actual authenticated computation to reject.

`python tools/check_public_projection_contract.py NEW_RECEIPT.json`
exited 0 on Linux x86_64/CPython 3.12.16. All 70 fixed fixtures agree with
the unchanged independently oriented oracle. The sum of two
deterministically split, public, local contributions agrees exactly with
a single modular projection and the exact fixed-point result. The host
executed both sides in one process; masks are publicly known and are
not cryptographic randomness. No tensor, residue, model or participant
data was saved. The [receipt](public-projection-contract-20261206.json)
records 35 cases per shape and observed process peak RSS of 20,456 KiB.
Times include fixture generation and all controls; use neither for a
private backend or a cross-device latency estimate. Four targeted tests
also exercise boundary values and reject malformed shape/range inputs.

No real parties, secure setup, integrity check, privacy profile,
network, Android or independent approval. The candidate gate is still
immutable build and parameter pins plus reviewed real preprocessing
and owner-only cryptographic output. No approved profile changed.

## Stage B preparation: immutable compiler-only projection

[Compile-only candidate](mascot-compile-probe-20261206.md) records the pinned
MP-SPDZ source and the 64×128 public-W program's designated output, check and
conditional print order. No native execution, private result or profile was
verified. Stage B remains unpassed.

### Stage A native resident-buffer comparison (2026-12-08)

The [native cleartext comparison](native-projection-reference-20261208.md)
checks the same 70 fixtures and separately measures resident-buffer
arithmetic. It is not complete local-task time or protected-compute evidence.
