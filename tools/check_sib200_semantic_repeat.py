"""Compare a fresh semantic-dev receipt to the pinned aggregate-only reference."""

import argparse
import hashlib
import json
from math import isfinite
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.sib200_semantic_continuations import SCORE_TOLERANCE

REFERENCE = ROOT / "work/WORK-0006-private-shared-learning/sib200-semantic-rerun-20261206.json"
REFERENCE_SHA256 = "428fdeb37bb5e06d6778ce1ab908d9310c2da45686e44793b57a1830287f54e5"
MAX_RECEIPT_BYTES = 64 * 1024
TIMINGS = {"load_seconds", "elapsed_s"}
AGGREGATES = {"token_lengths", "paired_comparisons", "selected_counts"}
CHECKS = {"uncached_max_abs", "reverse_order_max_abs"}


def no_duplicate_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate receipt key")
        result[key] = value
    return result


def read_receipt(path):
    with path.open("rb") as source:
        payload = source.read(MAX_RECEIPT_BYTES + 1)
    if not payload or len(payload) > MAX_RECEIPT_BYTES:
        raise ValueError("receipt is empty or oversized")
    value = json.loads(payload, object_pairs_hook=no_duplicate_fields)
    if not isinstance(value, dict):
        raise ValueError("receipt must be an object")
    return payload, value


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def anchor_errors(receipt, expected_shape):
    values = receipt["tolerances"]
    if not isinstance(values, dict) or set(values) != set(expected_shape):
        raise ValueError("unexpected parity language set")
    errors = []
    for language, anchors in values.items():
        if not isinstance(anchors, dict) or set(anchors) != set(expected_shape[language]):
            raise ValueError("unexpected parity anchor set")
        for control in anchors.values():
            if not isinstance(control, dict) or set(control) != CHECKS:
                raise ValueError("unexpected parity checks")
            for number in control.values():
                if type(number) not in (int, float) or not isfinite(number) or not 0 <= number <= SCORE_TOLERANCE:
                    raise ValueError("receipt exceeds frozen parity bound")
                errors.append(number)
    return errors


def compare(reference, candidate):
    if reference.get("status") != "observed" or candidate.get("status") != "observed":
        raise ValueError("requires complete observed receipts")
    if set(reference) != set(candidate):
        raise ValueError("receipt schema differs")
    parity_max = max(anchor_errors(candidate, reference["tolerances"]))
    identity = set(reference) - TIMINGS - AGGREGATES - {"tolerances"}
    identities_match = all(canonical(reference[k]) == canonical(candidate[k]) for k in identity)
    if not identities_match:
        raise ValueError("runtime, cohort or decision scope changed")
    changed = sorted(k for k in AGGREGATES if canonical(reference[k]) != canonical(candidate[k]))
    return {"schema_version": 1, "status": "match" if not changed else "aggregate_mismatch",
            "identity_fields_match": True, "changed_aggregate_fields": changed,
            "max_observed_parity_error": parity_max, "frozen_parity_bound": SCORE_TOLERANCE,
            "scope": "aggregate_only_not_per_group_reproducibility"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args()
    output = {"schema_version": 1, "status": "rejected"}
    with args.receipt.open("x", encoding="utf-8") as destination:
        try:
            payload, reference = read_receipt(REFERENCE)
            if hashlib.sha256(payload).hexdigest() != REFERENCE_SHA256:
                raise ValueError("pinned reference receipt changed")
            payload, candidate = read_receipt(args.candidate)
            output = compare(reference, candidate)
            output.update(reference_sha256=REFERENCE_SHA256,
                          candidate_sha256=hashlib.sha256(payload).hexdigest())
        except (OSError, ValueError, TypeError, KeyError, OverflowError) as error:
            output["error_type"] = type(error).__name__
        json.dump(output, destination, indent=2, allow_nan=False)
        destination.write("\n")
    return 0 if output["status"] == "match" else 1


if __name__ == "__main__":
    raise SystemExit(main())
