#!/usr/bin/env python3
"""Check quarantined output of the fixed synthetic public-W fixture; never run it."""

import argparse
import json
import os
from pathlib import Path
import re
import stat
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import check_mascot_public_w_stage_b as stage
from tools import projection_public_contract as contract

MAX_BYTES = 4096
FRAME = re.compile(rb"p2p_owner_result \[([^\[\]\r\n]+)\]\n")
MARKER_INTEGER = re.compile(rb"(?:0|-?[1-9][0-9]{0,6})")


def read_capture(path):
    # Linux capture files: reject symlinks and avoid blocking on a FIFO.
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, "rb") as stream:
        metadata = os.fstat(stream.fileno())
        if not stat.S_ISREG(metadata.st_mode):
            raise ValueError("expected separate regular local capture files")
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("capture limit exceeded")
    return (metadata.st_dev, metadata.st_ino), data


def check_output(owner, helper, owner_exit, helper_exit):
    if any(type(code) is not int or code != 0 for code in (owner_exit, helper_exit)):
        raise ValueError("both supplied exit codes must be zero")
    if len(owner) > MAX_BYTES or len(helper) > MAX_BYTES:
        raise ValueError("capture limit exceeded")
    if helper != b"":
        raise ValueError("unexpected bytes in helper program output")
    match = FRAME.fullmatch(owner)
    if match is None:
        raise ValueError("expected exactly one owner result frame")
    fields = match.group(1).split(b", ")
    if len(fields) != stage.program.WIDTH or any(not MARKER_INTEGER.fullmatch(x) for x in fields):
        raise ValueError("invalid width or signed decimal format")
    limit = contract.bound(stage.program.DEPTH, stage.program.WIDTH, stage.PRIME)
    values = tuple(int(x) for x in fields)
    if any(abs(x) > limit for x in values):
        raise ValueError("signed output exceeds the fixed workload bound")
    actual = stage.hash_json(values)
    if actual != stage.PIN_OUTPUT:
        raise ValueError("owner result differs from the fixed oracle")
    return {
        "scope": "provided_synthetic_output_bytes_only",
        "owner_output_width": stage.program.WIDTH,
        "owner_output_sha256": actual,
        "helper_capture_empty": True,
        "supplied_exit_codes_zero": True,
        "process_exits_observed": False,
        "runtime_or_mac_checks_verified": False,
        "privacy_verified": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--owner-output", type=Path, required=True)
    parser.add_argument("--helper-output", type=Path, required=True)
    parser.add_argument("--owner-exit", type=int, required=True)
    parser.add_argument("--helper-exit", type=int, required=True)
    args = parser.parse_args()
    try:
        # Treat both inputs as untrusted quarantine captures. Never echo their content.
        owner_id, owner = read_capture(args.owner_output)
        helper_id, helper = read_capture(args.helper_output)
        if owner_id == helper_id:
            raise ValueError("capture files must be separate")
        result = check_output(owner, helper, args.owner_exit, args.helper_exit)
    except OSError:
        parser.exit(2, "Unable to read local quarantine captures.\n")
    except ValueError as error:
        parser.exit(2, f"{error}.\n")
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
