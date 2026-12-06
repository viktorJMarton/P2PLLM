"""Generate and inspect a compile-only public-W MPC candidate. Never runs parties."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import measure_projection_reference as ref
from tools import projection_public_contract as contract


DEPTH, WIDTH = 64, 128


def matrix():
    # One fixed dense public W from the exact Stage A seed-1 fixture. The
    # fixture's X is intentionally discarded; neither X nor Y is emitted.
    return next(row for i, (_, row) in enumerate(ref.fixtures(DEPTH, WIDTH)) if i == 5)


def source():
    weights = matrix()
    contract.encode_public_inputs([0] * DEPTH, weights, DEPTH, WIDTH)
    return (
        "# Generated synthetic public W only. Never run as an approved backend.\n"
        "from Compiler.types import cint, sint\n"
        "from Compiler.library import check_point, print_ln_to\n"
        "x = [sint.get_input_from(0) for _ in range(64)]\n"
        f"weights = {weights!r}\n"
        "accumulator = sint(0, size=128)\n"
        "for i, row in enumerate(weights):\n"
        "    accumulator += x[i] * cint(list(row))\n"
        "result = accumulator.reveal_to(0)\n"
        "check_point()\n"
        "print_ln_to(0, 'p2p_owner_result %s', result)\n"
    )


BASE_OPCODES = set("""
inputmixed ldi vldi ldsi vldsi picks vmulm vadds vaddm adds addm
privateoutput check playerid ldint eqc movint convint cond_print_str
cond_print_plain use_inp use ldmc gldmc ldmint ldms gldms active
""".split())


def inspect_assembly(lines):
    instructions = []
    for line in lines:
        instr = line.split("#", 1)[0].strip()
        if not instr:
            continue
        op, _, args = instr.partition(" ")
        if op not in BASE_OPCODES:
            raise ValueError(f"unexpected compile-only opcode: {op}")
        instructions.append((op, args))

    owners, private, checks, print_ops, multiplications = [], [], [], [], 0
    for pos, (op, args) in enumerate(instructions):
        fields = args.split(", ")
        if op == "inputmixed":
            if not fields[0].isdigit() or int(fields[0]) != len(fields) - 1 or (len(fields) - 1) % 3:
                raise ValueError("unexpected input record layout")
            for kind, register, owner in zip(fields[1::3], fields[2::3], fields[3::3], strict=True):
                if kind != "0" or not re.fullmatch(r"s\d+", register):
                    raise ValueError("unexpected non-scalar-integer input")
                owners.append(owner)
        elif op == "privateoutput":
            if fields[:3] != ["4", str(WIDTH), "0"] or len(fields) != 5:
                raise ValueError("unexpected private output recipient or cardinality")
            private.append(pos)
        elif op == "check":
            checks.append(pos)
        elif op.startswith("cond_print"):
            print_ops.append((pos, op))
        elif op == "vmulm":
            if fields[0] != str(WIDTH):
                raise ValueError("unexpected clear-coefficient multiply width")
            multiplications += 1
    if owners != ["0"] * DEPTH or multiplications != DEPTH:
        raise ValueError("unexpected input/multiply counts")
    if (len(private) != 1 or len(checks) != 1 or not print_ops
            or sum(op == "cond_print_plain" for _, op in print_ops) != 1
            or not private[0] < checks[0] < print_ops[0][0]):
        raise ValueError("private output/check/print order differs")
    return {"owner_input_scalars": len(owners), "clear_coefficient_vector_multiplies": multiplications,
            "private_output_player_operand": 0, "private_output_width": WIDTH,
            "check_opcode_after_private_output_before_conditional_print": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cli = parser.add_subparsers(dest="action", required=True)
    for name in ("source", "inspect"):
        cli.add_parser(name).add_argument("path", type=Path)
    args = parser.parse_args()
    if args.action == "source":
        with args.path.open("x", encoding="ascii", newline="\n") as out:
            out.write(source())
    else:
        raw = args.path.read_bytes()
        record = inspect_assembly(raw.decode("ascii").splitlines())
        print(json.dumps({"scope": "compile_only_candidate", "runtime_executed": False,
                          "crypto_or_privacy_evidence": False,
                          "assembly_sha256": hashlib.sha256(raw).hexdigest(),
                          **record}, indent=2))


if __name__ == "__main__":
    main()
