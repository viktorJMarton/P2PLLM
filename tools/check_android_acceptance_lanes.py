"""Summarize two independent operator receipts, without running a device."""

import argparse
import json
from pathlib import Path
import stat
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import check_android_offline_ui_smoke as offline, check_noise_pair_evidence as pair


def read_bounded(path, decode, classify):
    if path is None:
        return None
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError("not a regular input")
    with path.open("rb") as source:
        raw = source.read(pair.LIMIT + 1)
    if len(raw) > pair.LIMIT:
        raise ValueError("exceeds receipt limit")
    obj = json.loads(raw.decode("utf-8"), object_pairs_hook=decode)
    return classify(obj)


def outcome(path, decode, classify):
    try:
        return read_bounded(path, decode, classify) or "not_provided"
    except (OSError, ValueError, RecursionError):
        return "invalid_receipt"


def lan_status(obj):
    result = pair.observe(obj)
    if result["fixture"]:
        return "synthetic_fixture_only"
    if result["outcome"] == "reported_conditions_match":
        # The underlying check excludes legacy schema-1 operator matches.
        return "operator_reported_match"
    return result["outcome"]


def summarize(offline_path=None, lan_path=None):
    app = outcome(offline_path, offline.unique_object, offline.classify)
    if isinstance(app, dict):
        local, greeting = app["status"], app["greeting_g01_status"]
    else:
        local = greeting = app
    lan = outcome(lan_path, pair.unique_object, lan_status)
    if "invalid_receipt" in (local, lan):
        code = 2
    elif local == "failed" or lan == "negative_result_unexpectedly_observed":
        code = 1
    elif local == "operator_reported_pass" and lan == "operator_reported_match":
        code = 0
    else:
        code = 3
    return {"offline_app": local, "offline_greeting_g01": greeting, "standalone_lan_lab": lan,
            "both_operator_reports_match": code == 0,
            "device_attested": False, "app_network_integration_tested": False,
            "privacy_verified": False, "release_approved": False}, code


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline-receipt", type=Path)
    parser.add_argument("--lan-receipt", type=Path)
    args = parser.parse_args()
    summary, code = summarize(args.offline_receipt, args.lan_receipt)
    print(json.dumps(summary, sort_keys=True))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
