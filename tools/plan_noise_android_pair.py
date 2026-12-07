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
V2_LAB_REVISION = "ecf1013bcf536fb98eb15b938c9b408216a4a713"
V2_ANDROID_SHA = "1087dd223a61130b5d0fa7c1f7872feabade4d64c6262614254cba121a4cdcd3"
V2_LINUX_SHA = "5a014e3b62f5f71f81dc01a52da5a54e3b3c2c0ee1723158ef2147f174d0b847"
V2_DEVICE_PATH = "/data/local/tmp/p2pllm-square-ecf1013"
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


def check_linux_route(snapshot, interface, local, phone):
    if not isinstance(snapshot, list) or len(snapshot) != 1 or not isinstance(snapshot[0], dict):
        raise PlanError("capture one source-bound route lookup for the selected phone")
    route = snapshot[0]
    if (route.get("dst"), route.get("from"), route.get("dev")) != (
        str(phone), str(local), interface
    ):
        raise PlanError("Linux route must match the selected phone, source and interface")
    if route.get("type", "unicast") != "unicast" or any(
        field in route for field in ("gateway", "via", "multipath", "nexthops", "nhid", "encap")
    ):
        raise PlanError("Linux route must be direct unicast without a gateway or nexthop")


def read_snapshot(path: Path):
    if not path.is_file():
        raise PlanError("expected a local snapshot file")
    with path.open("rb") as stream:
        data = stream.read(32769)
    if len(data) > 32768:
        raise PlanError("snapshot exceeds 32 KiB")
    return json.loads(data)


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


def make_plan(args, snapshot, linux_route=None):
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
    if linux_route is not None:
        check_linux_route(linux_route, args.interface, local, phone)
    if args.pair_profile == "marker-v2":
        android_sha, revision, device_path = V2_ANDROID_SHA, V2_LAB_REVISION, V2_DEVICE_PATH
        if args.linux_sha256 != V2_LINUX_SHA:
            raise PlanError("marker-v2 requires its fixed Linux SHA-256")
        pins = {"android": android_sha, "linux": V2_LINUX_SHA}
        negative = "fresh unlisted trial: exact Linux UNLISTED_IDENTITY_DENIED, no client result"
        schema_version = 2
    elif args.pair_profile == "legacy-v1":
        android_sha, revision, device_path = ANDROID_SHA, LAB_REVISION, DEVICE_PATH
        pins = {"android": android_sha, "linux_operator_supplied": args.linux_sha256}
        negative = "fresh unlisted trial: no result; this build cannot report the specific denial"
        schema_version = 1
    else:
        raise PlanError("unknown pair profile")
    android = verify_binary(args.android_binary, android_sha)
    linux = verify_binary(args.linux_binary, args.linux_sha256)
    if not linux.stat().st_mode & 0o111:
        raise PlanError("the Linux lab binary must be executable")
    if args.linux_sha256 == android_sha:
        raise PlanError("do not use the Android binary as the Linux probe")
    adb = ["adb", "-s", args.android_serial]
    multiaddr = f"/ip4/{local}/tcp/{args.port}"
    return {
        "scope": "local operator plan only; no commands executed; not an acceptance receipt",
        "linux_route_check": "snapshot_consistent" if linux_route is not None else "not_provided",
        "lab_revision": revision,
        "observation_schema_version": schema_version,
        "pins": pins,
        "commands": {
            "confirm_unused_phone_path": shlex.join(adb + ["shell", "ls", "-ld", device_path]),
            "stage_after_confirming_unused": shlex.join(adb + ["push", str(android), device_path]),
            "set_exec": shlex.join(adb + ["shell", "chmod", "700", device_path]),
            "verify_staged_phone_sha256": shlex.join(adb + ["shell", "sha256sum", device_path]),
            "linux_listener": shlex.join(["timeout", "-k", "2s", "60s", str(linux),
                                          "square-listen", multiaddr]),
            "android_client": shlex.join(adb + ["shell", "-t", device_path, "square-probe", "7"]),
            "remove_only_this_run_artifact": shlex.join(adb + ["shell", "rm", device_path]),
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
            "negative": negative,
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
    parser.add_argument("--linux-route-snapshot", type=Path,
                        help="local file from ip -j -4 route get PHONE from HOST")
    parser.add_argument("--android-serial", required=True)
    parser.add_argument("--android-abi", required=True)
    parser.add_argument("--android-api", type=int, required=True)
    parser.add_argument("--android-binary", type=Path, required=True)
    parser.add_argument("--linux-binary", type=Path, required=True)
    parser.add_argument("--linux-sha256", required=True)
    parser.add_argument("--pair-profile", choices=("legacy-v1", "marker-v2"), default="legacy-v1")
    args = parser.parse_args()
    try:
        interface = read_snapshot(args.interface_snapshot)
        if args.linux_route_snapshot is None:
            plan = make_plan(args, interface)
        else:
            route = read_snapshot(args.linux_route_snapshot)
            if route is None:
                raise PlanError("expected a Linux route snapshot, not null")
            plan = make_plan(args, interface, route)
    except (OSError, ValueError, RuntimeError) as error:
        # In particular, do not print absolute paths from OSError or raw JSON.
        message = str(error) if isinstance(error, PlanError) else "unreadable or invalid local inputs"
        parser.error(message)
    print(json.dumps(plan, indent=2))


if __name__ == "__main__":
    main()
