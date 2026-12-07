"""Check one saved raw am-instrument result for the named synthetic fixture."""

import argparse
import json
from pathlib import Path
import sys


LIMIT = 16_384
STATUS = "INSTRUMENTATION_STATUS: "
STATUS_CODE = "INSTRUMENTATION_STATUS_CODE: "
RESULT = "INSTRUMENTATION_RESULT: "
RESULT_CODE = "INSTRUMENTATION_CODE: "
CASE = {
    "class": "org.p2pai.splitlab.FixtureInstrumentation",
    "current": "1",
    "id": "FixtureInstrumentation",
    "numtests": "1",
    "test": "syntheticSplitFixture",
}


class ReportError(ValueError):
    """Fixed diagnostic only; never interpolate raw device output."""


def parse(raw):
    if not raw or len(raw) > LIMIT:
        raise ReportError("report_missing_or_too_large")
    try:
        # Accept LF or CRLF only, not other Unicode line separators/control bytes.
        source = raw.decode("ascii").replace("\r\n", "\n")
    except UnicodeDecodeError:
        raise ReportError("report_not_ascii") from None
    if not source.endswith("\n") or any(ord(c) < 32 and c != "\n" for c in source):
        raise ReportError("report_truncated_or_nontext")
    bundle = {}
    seen = 0
    for line in source[:-1].split("\n"):
        if seen < 2:
            if line.startswith(STATUS):
                prefix = STATUS
            elif line.startswith(STATUS_CODE):
                if bundle != CASE or line != STATUS_CODE + ("1" if seen == 0 else "0"):
                    raise ReportError("named_case_identity_or_status_mismatch")
                seen += 1
                bundle.clear()
                continue
            else:
                raise ReportError("named_case_missing_or_out_of_order")
        elif seen == 2:
            if line.startswith(RESULT):
                prefix = RESULT
            elif line.startswith(RESULT_CODE):
                if (line != RESULT_CODE + "-1" or
                        bundle != {"status": "verified", "passed_cases": "8"}):
                    raise ReportError("final_fixture_result_mismatch")
                seen += 1
                continue
            else:
                raise ReportError("final_fixture_result_missing")
        else:
            raise ReportError("unexpected_output_after_final_result")
        key, sep, value = line[len(prefix):].partition("=")
        if not sep or not key or key in bundle:
            raise ReportError("invalid_or_duplicate_bundle_field")
        bundle[key] = value
    if seen != 3:
        raise ReportError("report_incomplete")
    return {"scope": "raw_instrumentation_text_only", "result": "expected_markers_present",
            "expected_case": CASE["test"], "reported_passed_cases": 8,
            "device_attested": False, "artifact_identity_attested": False, "hosted_parser_verified": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("transcript", type=Path, help="saved stdout of one am instrument -w -r command")
    args = parser.parse_args()
    try:
        with args.transcript.open("rb") as source:
            report = parse(source.read(LIMIT + 1))
    except ReportError as error:
        parser.exit(1, f"{error}\n")
    except OSError:
        parser.exit(1, "cannot_read_report\n")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
