"""Classify a sanitized operator observation for the G117 APK; no device I/O."""

import argparse
import json
from pathlib import Path

APK_SHA256 = "10f0ef9217b5386e8c682ce19447fc90ca4422c9f245afeebd7de20d010e3dbf"
CERT_SHA256 = "f290beea96a5ca09041eb97110a47c028001767d76fc0441f96fbb92c0b2b41d"
STEPS = ("initial_answer", "explicit_cancel", "retry_answer", "force_stop_empty", "restart_answer")
OUTCOMES = ("passed", "failed", "not_run")
KEYS = {"schema_version", "apk_sha256", "certificate_sha256", "install_binding",
        "device_kind", "device_family", "api_level", "offline_throughout", "cancel_phase", "steps"}
BINDINGS = ("fresh_install_verified_apk", "installed_apk_bytes_verified", "unverified", "conflict")
PHASES = ("preparing", "running", "not_observed")


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate_field")
        result[key] = value
    return result


def classify(observation):
    """Report observed coverage, never authenticate an operator or device."""
    if type(observation) is not dict or set(observation) != KEYS:
        raise ValueError("invalid_fields")
    if type(observation["schema_version"]) is not int or observation["schema_version"] != 1:
        raise ValueError("unsupported_schema")
    for field, expected in (("apk_sha256", APK_SHA256), ("certificate_sha256", CERT_SHA256)):
        if observation[field] not in (expected, None):
            raise ValueError("unexpected_artifact")
    if observation["install_binding"] not in BINDINGS:
        raise ValueError("invalid_install_binding")
    if observation["device_kind"] not in ("physical_arm64", "emulator", "unknown"):
        raise ValueError("invalid_device_kind")
    if observation["device_family"] not in ("galaxy_a72_sm_a725f", "other", "unknown"):
        raise ValueError("invalid_device_family")
    api = observation["api_level"]
    if api is not None and (type(api) is not int or not 1 <= api <= 999):
        raise ValueError("invalid_api")
    if type(observation["offline_throughout"]) is not bool:
        raise ValueError("invalid_offline_flag")
    phase = observation["cancel_phase"]
    if phase not in PHASES:
        raise ValueError("invalid_cancel_phase")
    steps = observation["steps"]
    if type(steps) is not dict or set(steps) != set(STEPS) or any(v not in OUTCOMES for v in steps.values()):
        raise ValueError("invalid_steps")
    if (steps["explicit_cancel"] == "not_run") != (phase == "not_observed"):
        raise ValueError("cancel_phase_outcome_conflict")
    if steps["restart_answer"] == "passed" and steps["force_stop_empty"] != "passed":
        raise ValueError("restart_without_empty_check")
    reasons = []
    if (observation["apk_sha256"] is None or observation["certificate_sha256"] is None
            or observation["install_binding"] not in BINDINGS[:2]):
        reasons.append("exact_installed_artifact_unverified")
    if observation["device_kind"] != "physical_arm64" or api is None or api < 26:
        reasons.append("supported_physical_device_unverified")
    if not observation["offline_throughout"]:
        reasons.append("offline_control_unverified")
    failed = [step for step in STEPS if steps[step] == "failed"]
    missing = [step for step in STEPS if steps[step] == "not_run"]
    if reasons:
        status = "inconclusive"
    elif failed:
        status = "failed"
    elif missing:
        status = "inconclusive"
    else:
        status = "operator_reported_pass"
    return {"status": status, "reasons": reasons, "failed_steps": failed,
            "missing_steps": missing, "cancel_phase": phase,
            "scope": "exact APK manual offline UI smoke; not independent device attestation"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("observation", type=Path)
    args = parser.parse_args()
    try:
        with args.observation.open("rb") as source:
            raw = source.read(4097)
        if len(raw) > 4096:
            raise ValueError("oversized")
        obj = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
        result = classify(obj)
    except (OSError, ValueError, RecursionError):
        print(json.dumps({"status": "invalid_observation"}))
        return 2
    print(json.dumps(result, sort_keys=True))
    return {"operator_reported_pass": 0, "failed": 1, "inconclusive": 3}[result["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
