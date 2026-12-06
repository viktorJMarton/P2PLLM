"""Run only the synthetic fixed public-W codec against the plaintext oracle."""
import argparse
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import measure_projection_reference as ref
from tools import projection_public_contract as contract


def measured_suite():
    from fractions import Fraction
    import resource

    report = []
    for depth, width in ref.SHAPES:
        started = time.perf_counter_ns()
        cases = 0
        for x, w in ref.fixtures(depth, width):
            expected = ref.integer_oracle(x, w)
            xq, wq = contract.encode_public_inputs(x, w, depth, width)
            one = ref.modular_projection(xq, wq)
            # Deterministic masks are public synthetic values, not crypto RNG.
            first_share = [(i * 65_537 + 23) % ref.MODULUS for i in range(depth)]
            second_share = [(v - a) % ref.MODULUS for v, a in zip(xq, first_share, strict=True)]
            part_a = ref.modular_projection(first_share, wq)
            part_b = ref.modular_projection(second_share, wq)
            summed = [(a + b) % ref.MODULUS for a, b in zip(part_a, part_b, strict=True)]
            if summed != [v % ref.MODULUS for v in one]:
                raise ValueError("two local contributions differ from a single projection")
            actual, real = contract.decode_owner_output(summed, depth, width)
            if actual != tuple(expected) or real != tuple(Fraction(y, 128 * 128) for y in expected):
                raise ValueError("signed accumulator or exact dequantization differs")
            cases += 1
        report.append({"depth": depth, "width": width, "fixture_cases": cases,
                       "exact_match": True, "split_contribution_match": True, "elapsed_ns": time.perf_counter_ns() - started})
    return {"schema_version": 1, "scope": "public_synthetic_owner_codec_only",
            "backend_executed": False, "network_used": False, "user_data_used": False,
            "deterministic_local_simulation": True, "cryptographic_security_claim": False,
            "outputs_saved": False, "dequantization_denominator": contract.OUTPUT_SCALE,
            "arithmetic_only_modulus": ref.MODULUS, "shapes": report,
            "max_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args()
    with args.receipt.open("x", encoding="utf-8") as destination:
        json.dump(measured_suite(), destination, indent=2)
        destination.write("\n")


if __name__ == "__main__":
    main()
