#!/usr/bin/env python3
"""Measure the local plaintext kernel on the existing public synthetic fixtures."""

import argparse
import ctypes as c
import json
from pathlib import Path
import platform
import statistics
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import measure_projection_reference as ref
from tools import projection_public_contract as contract

REPETITIONS = 512


def load_kernel(path):
    # This bench loads only an explicitly selected trusted local build.
    library = c.CDLL(str(path.resolve(strict=True)))
    arguments = [c.c_size_t, c.c_size_t, c.POINTER(c.c_int8), c.POINTER(c.c_int8),
                 c.POINTER(c.c_int32)]
    library.projection_run.argtypes = arguments
    library.projection_run.restype = c.c_int
    library.projection_time_batch.argtypes = [*arguments, c.POINTER(c.c_uint64)]
    library.projection_time_batch.restype = c.c_int
    return library


def build_buffers(depth, width, x, matrix):
    contract.bound(depth, width)
    x = contract.exact_vector(x, depth, -ref.MAX_INPUT, ref.MAX_INPUT, "input vector")
    if len(matrix) != depth:
        raise ValueError("matrix height differs")
    rows = (contract.exact_vector(row, width, -ref.MAX_INPUT, ref.MAX_INPUT, "weight row")
            for row in matrix)
    return (depth, width, (c.c_int8 * depth)(*x),
            (c.c_int8 * (depth * width))(*(v for row in rows for v in row)),
            (c.c_int32 * width)())


def measure(kernel, depth, width):
    batch_times = []
    for x, matrix in ref.fixtures(depth, width):
        expected = ref.integer_oracle(x, matrix)
        args = build_buffers(depth, width, x, matrix)
        if kernel.projection_run(*args) != 0 or list(args[-1]) != expected:
            raise ValueError("native output differs from the integer oracle")
        elapsed = c.c_uint64()
        if kernel.projection_time_batch(*args, c.byref(elapsed)) != 0 or list(args[-1]) != expected:
            raise ValueError("timed native output differs from the integer oracle")
        batch_times.append(elapsed.value)
    return {
        "depth": depth,
        "width": width,
        "fixtures": len(batch_times),
        "repetitions_per_fixture": REPETITIONS,
        "input_weight_output_buffer_bytes": depth + depth * width + 4 * width,
        "max_integer_error": 0,
        "steady_loop_per_projection_median_ns": round(statistics.median(batch_times) / REPETITIONS, 1),
        "steady_loop_per_projection_min_ns": round(min(batch_times) / REPETITIONS, 1),
        "steady_loop_per_projection_max_ns": round(max(batch_times) / REPETITIONS, 1),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trusted_local_library", type=Path)
    args = parser.parse_args()
    if sys.platform != "linux":
        parser.exit(2, "This measurement requires Linux.\n")
    import resource
    try:
        kernel = load_kernel(args.trusted_local_library)
        shapes = [measure(kernel, *shape) for shape in ref.SHAPES]
    except (OSError, AttributeError, ValueError):
        parser.exit(2, "Native projection check failed.\n")
    print(json.dumps({
        "scope": "synthetic_local_plaintext_only",
        "generator": "xorshift32-13-17-5-v1",
        "platform": platform.platform(),
        "python_harness_process_peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "privacy_verified": False,
        "shapes": shapes,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
