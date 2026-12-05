#!/usr/bin/env python3
"""Public synthetic WORK-0003 arithmetic reference. Not a privacy backend."""

import json
import statistics
import time

SHAPES = ((64, 128), (256, 512))
MODULUS = 2**31 - 1  # Arithmetic comparison only; not a security parameter.
MAX_INPUT = 127
SEEDS = range(1, 31)


def synthetic_values(seed):
    """xorshift32 (13,17,5), signed inputs; never use as a crypto RNG."""
    state = seed
    while True:
        state ^= (state << 13) & 0xFFFFFFFF
        state ^= state >> 17
        state ^= (state << 5) & 0xFFFFFFFF
        yield state % 255 - MAX_INPUT


def fixtures(depth, width):
    yield [0] * depth, [(127,) * width] * depth
    yield [127] * depth, [(127,) * width] * depth
    yield [-127] * depth, [(127,) * width] * depth
    yield ([127, -127] * (depth // 2), [(127, -127) * (width // 2)] * depth)
    yield [0] * (depth - 1) + [-127], [(0,) * width] * (depth - 1) + [
        (0,) * (width - 1) + (127,)
    ]
    for seed in SEEDS:
        values = synthetic_values(seed)
        yield [next(values) for _ in range(depth)], [
            tuple(next(values) for _ in range(width)) for _ in range(depth)
        ]


def integer_oracle(x, weights):
    return [sum(a * b for a, b in zip(x, column, strict=True))
            for column in zip(*weights, strict=True)]


def modular_projection(x, weights, modulus=MODULUS):
    """Row-oriented public arithmetic emulation, not secret sharing."""
    result = [0] * len(weights[0])
    for value, row in zip(x, weights, strict=True):
        for index, coefficient in enumerate(row):
            result[index] = (result[index] + value * coefficient) % modulus
    return [value if value <= modulus // 2 else value - modulus for value in result]


def measure(depth, width):
    bound = depth * MAX_INPUT**2
    if 2 * bound >= MODULUS:
        raise ValueError("accumulator cannot be signed-decoded without ambiguity")
    local_times, modular_times = [], []
    max_error = 0
    for x, weights in fixtures(depth, width):
        start = time.perf_counter_ns()
        expected = integer_oracle(x, weights)
        local_times.append(time.perf_counter_ns() - start)
        start = time.perf_counter_ns()
        actual = modular_projection(x, weights)
        modular_times.append(time.perf_counter_ns() - start)
        max_error = max(max_error, *(abs(a - b) for a, b in zip(actual, expected, strict=True)))
    return {
        "depth": depth,
        "width": width,
        "fixtures": len(local_times),
        "max_integer_error": max_error,
        "integer_oracle_median_ns": int(statistics.median(local_times)),
        "modular_emulation_median_ns": int(statistics.median(modular_times)),
    }


def main():
    report = {
        "mode": "synthetic-plaintext-reference",
        "generator": "xorshift32-13-17-5-v1",
        "shapes": [measure(*shape) for shape in SHAPES],
    }
    print(json.dumps(report, indent=2))
    return int(any(shape["max_integer_error"] for shape in report["shapes"]))


if __name__ == "__main__":
    raise SystemExit(main())
