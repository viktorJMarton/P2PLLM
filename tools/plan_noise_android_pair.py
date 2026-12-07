#!/usr/bin/env python3
"""Offline command planner for one explicitly selected synthetic Android/Linux pair."""

import argparse
import hashlib
import ipaddress
import json
from pathlib import Path
import re
import shlex
import stat

ANDROID_SHA = "1a2c799b6d8a118cae74c40152795d7d3efcd83abe0d4f77decf9cd8a0514fda"
DEVICE_PATH = "/data/local/tmp/p2pllm-square-b73c044"
LAB_REVISION = "b73c044ba18575dc11bd0cbad20dca57bac0f9fe"
PRIVATE = tuple(map(ipaddress.IPv4Network, ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")))


class PlanError(ValueError):
    """The supplied local evidence is incomplete or inconsistent."""


def rfc1918(value: str) -> ipaddress.IPv4Address:
    address = ipaddress.IPv4Address(value)
    if not any(address in network for network in PRIVATE):
        raise PlanError("both endpoints must be explicit RFC1918 IPv4 addresses")
    return address


def check_subnet(snapshot, name, local, phone):
    if not isinstance(snapshot, list) or len(snapshot) != 1:
        raise PlanError("capture exactly the intended interface, not a discovery listing")
    row = snapshot[0]
    if not isinstance(row, dict) or row.get("ifname") != name:
        raise PlanError("snapshot does not name the intended Linux interface")
    flags, records = row.get("flags"), row.get("addr_info")
    if not isinstance(flags, list) or "UP" not in flags or not isinstance(records, list):
        raise PlanError("the intended Linux interface must be up with IPv4 metadata")
    matches = [
        item for item in records
        if isinstance(item, dict) and item.get("family") == "inet" and item.get("local") == str(local)
    ]
    if len(matches) != 1 or matches[0].get("scope") != "global":
        raise PlanError("intended Linux address must be assigned exactly once in the snapshot")
    prefix = matches[0].get("prefixlen")
    if type(prefix) is not int or not 1 <= prefix <= 31:
        raise PlanError("Linux address needs a valid subnet prefix for two endpoints")
    subnet = ipaddress.IPv4Network((local, prefix), strict=False)
    if not any(subnet.subnet_of(network) for network in PRIVATE):
        raise PlanError("declared interface subnet must be entirely RFC1918")
    if phone == local or phone not in subnet:
        raise PlanError("Android address must be distinct and on the declared Linux subnet")
    if prefix < 31 and {phone, local} & {subnet.network_address, subnet.broadcast_address}:
        raise PlanError("neither endpoint may be the subnet or broadcast address")


def verify_binary(path: Path, expected: str) -> Path:
    path = path.resolve(strict=True)
    metadata = path.stat()
    if not stat.S_ISREG(metadata.st_mode) or not 0 < metadata.st_size <= 64 * 1024**2:
        raise PlanError("expected a bounded regular lab binary")
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != expected:
        raise PlanError("binary SHA-256 does not match the supplied approved pin")
    return path


def make_plan(args, snapshot):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,14}", args.interface):
        raise PlanError("supply one explicit Linux interface name")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}", args.android_serial):
        raise PlanError("supply an explicit USB ADB serial, not an address or selector")
    if args.android_abi != "arm64-v8a" or not 26 <= args.android_api <= 999:
        raise PlanError("Android requires observed arm64-v8a and API 26 or higher")
    if not 1024 <= args.port <= 65535:
        raise PlanError("use an explicit unprivileged TCP port")
    if not re.fullmatch(r"[a-f0-9]{64}", args.linux_sha256):
        raise PlanError("supply the independently approved Linux build digest")
    local, phone = rfc1918(args.linux_address), rfc1918(args.android_address)
    check_subnet(snapshot, args.interface, local, phone)
    android = verify_binary(args.android_binary, ANDROID_SHA)
    linux = verify_binary(args.linux_binary, args.linux_sha256)
    if not linux.stat().st_mode & 0o111:
        raise PlanError("the Linux lab binary must be executable")
    if args.linux_sha256 == ANDROID_SHA:
        raise PlanError("do not use the Android binary as the Linux probe")
    adb = ["adb", "-s", args.android_serial]
    multiaddr = f"/ip4/{local}/tcp/{args.port}"
    return {
        "scope": "local operator plan only; no commands executed; not an acceptance receipt",
        "lab_revision": LAB_REVISION,
        "pins": {"android": ANDROID_SHA, "linux_operator_supplied": args.linux_sha256},
        "commands": {
            "confirm_unused_phone_path": shlex.join(adb + ["shell", "ls", "-ld", DEVICE_PATH]),
            "stage_after_confirming_unused": shlex.join(adb + ["push", str(android), DEVICE_PATH]),
            "set_exec": shlex.join(adb + ["shell", "chmod", "700", DEVICE_PATH]),
            "verify_staged_phone_sha256": shlex.join(adb + ["shell", "sha256sum", DEVICE_PATH]),
            "linux_listener": shlex.join(["timeout", "-k", "2s", "60s", str(linux),
                                          "square-listen", multiaddr]),
            "android_client": shlex.join(adb + ["shell", "-t", DEVICE_PATH, "square-probe", "7"]),
            "remove_only_this_run_artifact": shlex.join(adb + ["shell", "rm", DEVICE_PATH]),
        },
        "pairing": {
            "linux_stdin": "verified Android PEER ID only",
            "android_stdin_after_ready": f"verified Linux PEER ID, one space, {multiaddr}",
            "max_line_bytes_including_line_ending": 512,
            "server_after_pairing_seconds": 30,
            "client_after_pairing_seconds": 8,
        },
        "expected": {
            "positive": {"android": "SQUARE_OK 49", "linux": "SERVED", "both_exit": 0},
            "negative": "separate run with fresh identities; unlisted client must not succeed",
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--interface", required=True)
    parser.add_argument("--linux-address", required=True)
    parser.add_argument("--android-address", required=True)
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--interface-snapshot", type=Path, required=True,
                        help="local file from ip -j -4 addr show dev for the selected interface")
    parser.add_argument("--android-serial", required=True)
    parser.add_argument("--android-abi", required=True)
    parser.add_argument("--android-api", type=int, required=True)
    parser.add_argument("--android-binary", type=Path, required=True)
    parser.add_argument("--linux-binary", type=Path, required=True)
    parser.add_argument("--linux-sha256", required=True)
    args = parser.parse_args()
    try:
        if not args.interface_snapshot.is_file():
            raise PlanError("expected a local interface snapshot file")
        with args.interface_snapshot.open("rb") as stream:
            data = stream.read(32769)
        if len(data) > 32768:
            raise PlanError("interface snapshot exceeds 32 KiB")
        plan = make_plan(args, json.loads(data))
    except (OSError, ValueError, RuntimeError) as error:
        # In particular, do not print absolute paths from OSError or raw JSON.
        message = str(error) if isinstance(error, PlanError) else "unreadable or invalid local inputs"
        parser.error(message)
    print(json.dumps(plan, indent=2))


if __name__ == "__main__":
    main()
