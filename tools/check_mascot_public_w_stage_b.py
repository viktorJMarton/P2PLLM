#!/usr/bin/env python3
"""Verify one frozen synthetic public-W field input bundle; never starts parties."""

import argparse
import hashlib
from itertools import islice
import json
from pathlib import Path
import stat
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import mascot_compile_probe as program
from tools import measure_projection_reference as ref
from tools import projection_public_contract as contract

NAME = "p2p_public_w_compile_probe"
PRIME = (1 << 127) - 1
STATISTICAL = 40
COMPILER_ARGS = ["-F", "32", "-P", str(PRIME), "-a", NAME + ".asm", NAME]
PINS = {
    f"Programs/Source/{NAME}.mpc": "e6827f82a991cbd4115c94ede094ffab40a9c23a0a136fbffed224986c68995f",
    f"Programs/Schedules/{NAME}.sch": "7bb12c94583aed5b9f741b974965b1d77b7b2bbe63b9099caa1739f1fb0a500a",
    f"Programs/Bytecode/{NAME}-0.bc": "ddec733ef224e552a0e9461c1e950e44bca432e371a367547710a32e80acf8f7",
    f"{NAME}.asm-{NAME}-0": "75015789597bce508758fc51058df82f49e071395cfdc81414506f098a12a24b",
}
PIN_INPUT = "a5b91d61381e38c58c2abd00a1c2c13a944ec2d62495b24d306f28fce22da23c"
PIN_OUTPUT = "a6e8b41d29e521e286634a74beed2da60e790c83dca2a012c3e970ada111f372"
MAX_BYTES = 2 * 1024**2


def hash_json(value):
    return hashlib.sha256(json.dumps(value, separators=(",", ":")).encode("ascii")).hexdigest()


def fixture():
    x, w = next(islice(ref.fixtures(program.DEPTH, program.WIDTH), 5, None))
    if w != program.matrix() or hash_json(x) != PIN_INPUT:
        raise ValueError("fixed synthetic inputs differ")
    contract.encode_public_inputs(x, w, program.DEPTH, program.WIDTH, PRIME)
    expected = ref.integer_oracle(x, w)
    if hash_json(expected) != PIN_OUTPUT:
        raise ValueError("fixed integer oracle differs")
    limit = contract.bound(program.DEPTH, program.WIDTH, PRIME)
    if max(map(abs, expected)) > limit:
        raise ValueError("fixed output exceeds signed workload bound")
    return x, expected


def validate_schedule(data):
    lines = data.decode("ascii").splitlines()
    expected = ["1", "1", NAME + "-0:8415", "1 0", "0",
                "compile.py " + " ".join(COMPILER_ARGS),
                f"p:{PRIME}", "opts: ", f"sec:{STATISTICAL}", "lg2:0", "no expections"]
    if lines != expected:
        raise ValueError("fixed tape, compiler invocation or parameters differ")


def read_pinned(root, rel, expected):
    path = root / rel
    if path.resolve(strict=True) != path:
        raise ValueError("redirected compiler output")
    if not stat.S_ISREG(path.stat().st_mode):
        raise ValueError("unexpected compiler output file type")
    with path.open("rb") as stream:
        value = stream.read(MAX_BYTES + 1)
    if not 0 < len(value) <= MAX_BYTES or hashlib.sha256(value).hexdigest() != expected:
        raise ValueError("compiler artifact differs from its fixed pin")
    return value


def verify(root):
    root = root.resolve(strict=True)
    data = {rel: read_pinned(root, rel, pin) for rel, pin in PINS.items()}
    if data[f"Programs/Source/{NAME}.mpc"].decode("ascii") != program.source():
        raise ValueError("generated public-W source differs")
    validate_schedule(data[f"Programs/Schedules/{NAME}.sch"])
    report = program.inspect_assembly(data[f"{NAME}.asm-{NAME}-0"].decode("ascii").splitlines())
    x, expected = fixture()
    return {"field_prime": str(PRIME), "compiler_statistical_parameter": STATISTICAL,
            "synthetic_fixture_input_sha256": hash_json(x), "expected_signed_output_sha256": hash_json(expected),
            "signed_accumulator_bound": contract.bound(program.DEPTH, program.WIDTH, PRIME),
            "all_four_artifacts_verified": True, "scope": "compile_and_fixture_only",
            "loopback_isolation_verified": False, "runtime_executed": False, "privacy_verified": False,
            **report}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("compiled_checkout", type=Path)
    try:
        result = verify(parser.parse_args().compiled_checkout)
    except (OSError, ValueError):
        print("MP-SPDZ fixed public-W bundle rejected", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
