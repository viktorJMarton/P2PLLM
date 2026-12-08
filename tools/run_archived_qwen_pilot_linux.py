"""Isolated sequential Linux baseline for the frozen 13-case local Qwen pilot."""

import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import quality_pilot as pilot
from tools.check_archived_qwen_greeting_linux import ARCHIVED_INPUTS, BUDGET, CUSTOM_PIN, QUANTIZED_PIN, WHEEL
from tools.quality_reference import text_digest

PROFILE = "wheel_with_quantized_and_custom_registration"
SCOPE = "stock_export_host_diagnostic_not_android_or_quality_acceptance"
CASE_TIMEOUT = 180
RUNTIME_PINS = {
    "wheel_sha256": WHEEL[1], "wheel_quantized_sha256": QUANTIZED_PIN[1], "wheel_custom_sha256": CUSTOM_PIN[1],
    "native_binding_sha256": "28fad8296eb8acbb1c67a4ea6bb0918b7f5069d48f75d265fec092f3bffc3a08",
    "executorch": "1.5.1", "torch": "2.14.0+cpu", "allowed_cpu_count": 4,
    "max_new_tokens": BUDGET, "temperature": 0,
}
HEX = frozenset("0123456789abcdef")


def valid_digest(value):
    return isinstance(value, str) and len(value) == 64 and set(value) <= HEX


def run_case(case, model_dir, wheel):
    case_id = case["id"]
    argv = [sys.executable, "-I", "-B", str(ROOT / "tools/check_archived_qwen_greeting_linux.py"),
            "--model-dir", str(model_dir), "--wheel", str(wheel), "--profile", PROFILE, "--case-id", case_id]
    try:
        p = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, timeout=CASE_TIMEOUT, check=False)
    except subprocess.TimeoutExpired:
        return {"fixture_id": case_id, "status": "timeout"}
    except OSError:
        return {"fixture_id": case_id, "status": "worker_unavailable"}
    if p.returncode != 0:
        return {"fixture_id": case_id, "status": "worker_failed", "exit_code": p.returncode}
    try:
        row = json.loads(p.stdout) if len(p.stdout) <= 8192 and not p.stderr else None
    except (ValueError, UnicodeError):
        row = None
    return accepted_row(case, row)


def accepted_row(case, row):
    case_id = case["id"]
    rejected = {"fixture_id": case_id, "status": "unexpected_worker_receipt"}
    if (not isinstance(row, dict) or row.get("status") != "observed" or row.get("phase") != "complete"
            or row.get("profile") != PROFILE or row.get("raw_answer_saved") is not False
            or row.get("fixture_id") != case_id
            or row.get("fixture_sha256") != text_digest(pilot.render_case(case))
            or any(row.get(k) != pin for k, pin in RUNTIME_PINS.items()) or row.get("coherence") != "not_rated"
            or row.get("input_sha256") != {name: pin[1] for name, pin in ARCHIVED_INPUTS.items()}
            or row.get("observed_missing_operators") != []):
        return rejected
    keys = ("trimmed_answer_bytes", "runner_prompt_tokens", "runner_generated_stat", "callback_chunks",
            "max_repeated_word_trigram")
    flags = ("pathological_repetition_flag", "directive_or_protocol_fragment", "decoded_marker_seen")
    match = row.get("deterministic_match")
    if (any(type(row.get(k)) is not int or row[k] < 0 for k in keys)
            or not 1 <= row["callback_chunks"] <= BUDGET or not 1 <= row["runner_prompt_tokens"] <= 1024
            or not row["runner_generated_stat"] <= BUDGET or row["trimmed_answer_bytes"] > 16400 or not valid_digest(row.get("trimmed_answer_sha256"))
            or any(type(row.get(k)) is not bool for k in flags)
            or row["pathological_repetition_flag"] != (row["max_repeated_word_trigram"] >= 3)
            or (case["expected_kind"] == "review" and match is not None)
            or (case["expected_kind"] != "review" and type(match) is not bool)):
        return rejected
    # Return only summary fields. The common runtime and inputs were verified by
    # the worker and compared above, so no child extras or payloads can escape.
    return {"fixture_id": case_id, "fixture_sha256": row["fixture_sha256"], "status": "observed",
            "trimmed_answer_sha256": row["trimmed_answer_sha256"],
            "deterministic_match": match, **{k: row[k] for k in (*keys, *flags)}}


def summarize(cases, rows):
    if [case["id"] for case in cases] != [row["fixture_id"] for row in rows]:
        raise ValueError("pilot order or membership mismatch")
    deterministic = [row for case, row in zip(cases, rows) if case["expected_kind"] != "review"]
    return {
        "cases_expected": len(cases),
        "cases_observed": sum(row["status"] == "observed" for row in rows),
        "deterministic_expected": len(deterministic),
        "deterministic_pass": sum(row.get("deterministic_match") is True for row in deterministic),
        "deterministic_unobserved": sum(row["status"] != "observed" for row in deterministic),
        "repetition_cases": [row["fixture_id"] for row in rows if row.get("pathological_repetition_flag") is True],
        "fragment_cases": [row["fixture_id"] for row in rows if row.get("directive_or_protocol_fragment") is True],
        "human_scores": "not_rated",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", type=Path, required=True)
    parser.add_argument("--wheel", type=Path, required=True)
    args = parser.parse_args()
    cases = pilot.load_cases(ROOT)
    rows = [run_case(case, args.model_dir, args.wheel) for case in cases]
    aggregate = summarize(cases, rows)
    status = "observed" if aggregate["cases_observed"] == len(cases) else "incomplete"
    result = {"schema_version": 1, "scope": SCOPE, "status": status, "raw_answer_saved": False,
              "profile": PROFILE, "fresh_process_per_case": True, "case_timeout_seconds": CASE_TIMEOUT,
              "corpus_sha256": pilot.CORPUS_SHA256, "runtime": RUNTIME_PINS,
              "input_sha256": {name: pin[1] for name, pin in ARCHIVED_INPUTS.items()},
              "summary": aggregate, "rows": rows}
    print(json.dumps(result, sort_keys=True))
    return 0 if status == "observed" else 3


if __name__ == "__main__":
    raise SystemExit(main())
