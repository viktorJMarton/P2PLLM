# Exact native plaintext comparator for the two synthetic projections

WORK-0003, iteration 93, run `goal-projection-native-reference-20261208`.
Parent `b6bd6402ac03d05b258d15102748c5c1e48846a4`. This is a local
comparator for [Stage A](experiment-plan.md), not a security backend or a
plaintext fallback for personal inputs.

The row-major C kernel consumes the already pinned 35 fixtures per shape
(64×128 and 256×512) from the Python reference. The harness validates the
dimensions and `[-127,127]` input range before narrowing to signed bytes.
Multiplicands are signed and accumulated without truncation in int32. The
fixed depth bounds for every partial sum are 1,032,256 and 4,129,024.
Every result element matches the independent Python integer oracle before
timing and at the end of each fixture's 512-call timed batch. No fixture
vectors or output values are printed or retained.

```sh
gcc -O3 -std=c11 -Wall -Wextra -Werror -fPIC -shared \
  tools/native_projection_reference.c -o LOCAL_BUILD.so
python3 tools/measure_native_projection_reference.py ./LOCAL_BUILD.so
python3 -m unittest discover -s tests -p test_measure_native_projection_reference.py
```

Only load the just-built, trusted local shared library, never peer code.
The clock encloses a resident-buffer call loop, including result
materialization and one volatile witness read per call. GCC's emitted
loop retained an actual call to the kernel. Fixture construction, range
checks, allocating/marshalling buffers, loading the library and oracle
comparison are outside that measured loop. The repeated matrix can be
cache-resident; this is not cold-start time, a standalone process,
theoretical FLOPS, or request latency.

## Observed

On Linux 6.18.64 x86-64, Intel Xeon Platinum 8573C, GCC 14.2.0, all three
fresh harness processes exited 0 with zero integer differences across
both 35-fixture sets. The [scalar receipt](native-projection-reference-20261208.json)
includes compiler, binary digest, times, buffer footprint and aggregate
process RSS for each run. Rounded descriptive medians:

| Run | 64×128 per projection | 256×512 per projection | Python harness peak RSS |
| --- | ---: | ---: | ---: |
| 1 | 1.152 µs | 17.348 µs | 20,432 KiB |
| 2 | 1.116 µs | 16.332 µs | 20,404 KiB |
| 3 | 1.151 µs | 16.974 µs | 20,392 KiB |

The input/weight/output buffers use 8,768 and 133,376 bytes respectively.
The RSS column includes the interpreter, oracle, and fixture construction;
it is not isolated native kernel memory. Two focused tests passed,
including compiled extremal signed output and timed-batch checks at both
shapes. These costs can be compared only with a similarly scoped
arithmetic slice. End-to-end offload utility requires actual matched local
and remote trials with transport, I/O, preprocessing, integrity, and
completion included. No live MASCOT, Android, privacy or qualified review
result follows.
