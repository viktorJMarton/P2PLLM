#!/usr/bin/env python3
"""Check bounded sanitized observations for one authorized Android/Linux square lab."""

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import plan_noise_android_pair as plan

LINUX_SHA = "ed52547952a7a8963af902265c95752478eb09cf39134e6899719e180e4047c2"
TRIALS = ("trusted_before", "unlisted_client", "trusted_after")
CLIENT_STATES = {"square_49", "closed_without_result", "timeout", "transport_failed"}
SERVER_STATES = {"served", "explicit_unlisted_identity_denial", "timeout", "listen_failed", "no_handler_result"}
LIMIT = 4096


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate observation field")
        result[key] = value
    return result


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError("missing or unexpected observation fields")


def observe(obj):
    fields(obj, "schema_version source lab_revision android_sha256 linux_sha256 "
                "device_class android_abi android_api pairing_scope trials")
    version = obj["schema_version"]
    if type(version) is not int or version not in (1, 2):
        raise ValueError("unsupported schema")
    if obj["source"] not in ("operator_observation", "synthetic_fixture"):
        raise ValueError("unsupported observation source")
    expected_pins = ((plan.V2_LAB_REVISION, plan.V2_ANDROID_SHA, plan.V2_LINUX_SHA)
                     if version == 2 else (plan.LAB_REVISION, plan.ANDROID_SHA, LINUX_SHA))
    if (obj["lab_revision"], obj["android_sha256"], obj["linux_sha256"]) != expected_pins:
        raise ValueError("wrong lab artifact identity")
    if (obj["device_class"] not in ("Galaxy_A72", "other_physical_arm64", "fixture")
            or obj["android_abi"] != "arm64-v8a" or type(obj["android_api"]) is not int
            or not 26 <= obj["android_api"] <= 999):
        raise ValueError("unsupported device observation")
    if (obj["device_class"] == "fixture") != (obj["source"] == "synthetic_fixture"):
        raise ValueError("fixture cannot be represented as physical device evidence")
    scope = obj["pairing_scope"]
    fields(scope, "authorized_same_physical_pair same_selected_lan_and_port "
                  "trusted_out_of_band_ids local_cleanup_complete")
    if any(type(value) is not bool for value in scope.values()):
        raise ValueError("invalid scope observation")
    trials = obj["trials"]
    if not isinstance(trials, list) or len(trials) != len(TRIALS):
        raise ValueError("expected three observations bracketing the defined negative case")
    for trial, expected in zip(trials, TRIALS, strict=True):
        fields(trial, "trial fresh_session listener_ready pair_input_observed client_outcome "
                      "server_outcome client_exit server_exit")
        if (trial["trial"] != expected
                or any(type(trial[key]) is not bool for key in ("fresh_session", "listener_ready", "pair_input_observed"))
                or not isinstance(trial["client_outcome"], str)
                or trial["client_outcome"] not in CLIENT_STATES
                or not isinstance(trial["server_outcome"], str)
                or trial["server_outcome"] not in SERVER_STATES
                or any(type(trial[key]) is not int or not 0 <= trial[key] <= 255
                       for key in ("client_exit", "server_exit"))):
            raise ValueError("unsupported or out-of-order trial observation")

    first, negative, last = trials
    complete_pairing = all(t["fresh_session"] and t["listener_ready"] and t["pair_input_observed"]
                           for t in trials)
    positive = all((t["client_outcome"], t["server_outcome"], t["client_exit"], t["server_exit"])
                   == ("square_49", "served", 0, 0) for t in (first, last))
    negative_clear = (negative["client_outcome"] in ("closed_without_result", "timeout")
                      and negative["server_outcome"] == "explicit_unlisted_identity_denial"
                      and negative["client_exit"] != 0 and negative["server_exit"] != 0)
    if not all(scope.values()) or not complete_pairing or not positive:
        outcome = "inconclusive_scope_or_bracketing"
    elif negative["client_outcome"] == "square_49" or negative["server_outcome"] == "served":
        outcome = "negative_result_unexpectedly_observed"
    elif not negative_clear:
        outcome = "inconclusive_negative_cause"
    elif version == 1 and obj["source"] == "operator_observation":
        outcome = "inconclusive_legacy_denial_unavailable"
    else:
        outcome = "reported_conditions_match"
    return {"schema_version": version, "scope": "observation_check_only", "outcome": outcome,
            "fixture": obj["source"] == "synthetic_fixture", "raw_transcripts_consumed": False,
            "device_runs_by_tool": False, "device_attested": False, "privacy_verified": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("observation", type=Path)
    try:
        path = parser.parse_args().observation
        if not path.is_file():
            raise ValueError("expected one local observation file")
        with path.open("rb") as stream:
            raw = stream.read(LIMIT+1)
        if len(raw) > LIMIT:
            raise ValueError("observation record too large")
        result = observe(json.loads(raw, object_pairs_hook=unique_object))
    except (OSError, ValueError, RecursionError):
        parser.exit(2, "invalid or unsanitized observation record\n")
    print(json.dumps(result, indent=2))
    return 0 if result["outcome"] == "reported_conditions_match" else 1


if __name__ == "__main__":
    raise SystemExit(main())
