"""Run only the pinned synthetic split-sidecar probe on an explicit ADB target."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shlex
import shutil
import stat
import subprocess
import tempfile

if __package__:
    from .check_native_split_smoke import CASES
else:
    from check_native_split_smoke import CASES


# WORK-0006 android-split-native-smoke-20261206: dynamic Android PIE, not QEMU ELF.
FILES = {
    "p2p_split_smoke": (3656048, "10b205e702c044e9d685c66260c1f41ad8960d351df109a453a7fe6833523dce"),
    "toy.pte": (1416, "5be76ce4fe97d4850a03114eeb3b66a3a16d348db0602b1826dfdb8c42cd4783"),
    "adapter-a.ptd": (264, "ffc63ca55c87c49e6dd6b5e6595d8ede93fc16ba399d056fc49979f63e0a22f8"),
    "adapter-b.ptd": (264, "598118fe4643b87c52f1991c6fd75540ad235e06ec4b0c2d67c240192dd8b396"),
    "corrupt.ptd": (264, "c8e4b50bdded7c56c0ce94059bb998d683c7e6f72de3351a6376264a5c6f0ba2"),
}
PROBE = "p2p_split_smoke"


def stage(bundle, staging):
    for name, (size, digest) in FILES.items():
        src = bundle / name
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        if not stat.S_ISREG(src.lstat().st_mode):
            raise ValueError(f"unrecognized_artifact_{name}")
        with os.fdopen(os.open(src, flags | getattr(os, "O_BINARY", 0)), "rb") as file:
            info = os.fstat(file.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_size != size:
                raise ValueError(f"unrecognized_artifact_{name}")
            data = file.read(size + 1)
        if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"unrecognized_artifact_{name}")
        (staging / name).write_bytes(data)


def exercise(adb, serial, staging):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.:\[\]-]{0,127}", serial):
        raise ValueError("invalid_adb_serial")

    def command(*args, expected=0, label):
        result = subprocess.run(
            [adb, "-s", serial, *args], capture_output=True, timeout=20, check=False,
        )
        if result.returncode != expected:
            # Do not log raw adb output; it can include a device ID or local path.
            raise RuntimeError(f"{label}_exit_{result.returncode}")
        return result.stdout

    def shell(*args, expected=0, label):
        return command("shell", "-T", "-n", shlex.join(args), expected=expected, label=label)

    def prop(name):
        return shell("getprop", name, label="device_property").decode("ascii").strip()

    if command("get-state", label="device_state").strip() != b"device":
        raise RuntimeError("device_not_ready")
    if shell("exit", "37", expected=37, label="verify_shell_exit_forwarding"):
        raise RuntimeError("unexpected_shell_exit_probe_output")
    sdk = prop("ro.build.version.sdk")
    abis = prop("ro.product.cpu.abilist").split(",")
    if not re.fullmatch(r"[0-9]{2,3}", sdk) or int(sdk) < 26 or "arm64-v8a" not in abis:
        raise RuntimeError("android_api26_arm64_required")
    emulator_indicator = (
        serial.startswith("emulator-") or prop("ro.kernel.qemu") == "1"
        or prop("ro.boot.qemu") == "1"
    )
    remote = "/data/local/tmp/p2pllm-split-" + secrets.token_hex(16)
    shell("mkdir", "-m", "700", remote, label="create_probe_directory")
    try:
        for name, (_, digest) in FILES.items():
            dest = f"{remote}/{name}"
            command("push", str(staging / name), dest, label="push_artifact")
            receipt = shell("sha256sum", dest, label="read_device_artifact_digest").split()
            if receipt != [digest.encode("ascii"), dest.encode("ascii")]:
                raise RuntimeError(f"device_digest_mismatch_{name}")
        binary = f"{remote}/{PROBE}"
        shell("chmod", "700", binary, label="make_probe_executable")
        shell("test", "!", "-e", f"{remote}/missing.ptd", label="negative_fixture_absent")
        observations = []
        for arm, scenario, expected_rc in CASES:
            out = shell(binary, arm, scenario, remote, expected=expected_rc,
                        label=f"native_probe_{arm}_{scenario}")
            expected_marker = b"verified\n" if expected_rc == 0 else b"rejected_before_load\n"
            if out != expected_marker:
                raise RuntimeError(f"unexpected_probe_marker_{arm}_{scenario}")
            observations.append({"arm": arm, "scenario": scenario, "exit": expected_rc})
        if shell("find", remote, "-name", ".verified-split-*", "-print", label="private_copy_scan"):
            raise RuntimeError("native_probe_left_private_copy")
    finally:
        shell("rm", "-rf", remote, label="cleanup_probe_directory")
    return {
        "scope": "adb_target_reported_android_arm64", "reported_android_sdk": int(sdk),
        "emulator_indicator_reported": emulator_indicator, "physical_device_attested": False,
        "actual_model_exercised": False, "synthetic_only": True, "app_exercised": False,
        "durable_activation_exercised": False, "network_feature_exercised": False,
        "observed": observations, "exact_inputs_per_success": 3,
        "binary_sha256": FILES[PROBE][1],
        "fixture_sha256": {name: pin[1] for name, pin in FILES.items() if name != PROBE},
    }


def host_bundle_receipt():
    # stage() must already have checked the pinned bytes. These are provenance
    # claims only: this branch never locates ADB or executes the binary.
    return {
        "scope": "host_bundle_verification_only", "synthetic_only": True,
        "adb_invoked": False, "android_exercised": False, "app_exercised": False,
        "physical_device_attested": False, "actual_model_exercised": False,
        "durable_activation_exercised": False, "network_feature_exercised": False,
        "files": {name: {"size": size, "sha256": digest}
                  for name, (size, digest) in FILES.items()},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adb", default="adb")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--serial", help="already-connected test device, from adb devices")
    mode.add_argument("--verify-bundle-only", action="store_true",
                      help="check the exact host files without invoking ADB or running the binary")
    parser.add_argument("--bundle", type=Path, required=True, help="five exact checked binary/fixture files")
    parser.add_argument("--receipt", type=Path, required=True, help="new local output path")
    args = parser.parse_args()
    adb = None if args.verify_bundle_only else shutil.which(args.adb)
    if not args.verify_bundle_only and adb is None:
        parser.exit(1, "adb_not_available\n")
    if args.receipt.exists() or args.receipt.is_symlink() or not args.receipt.parent.is_dir():
        parser.exit(1, "new_receipt_path_required\n")
    try:
        with tempfile.TemporaryDirectory(prefix="p2pllm-device-") as temp:
            staging = Path(temp)
            stage(args.bundle, staging)
            result = (host_bundle_receipt() if args.verify_bundle_only
                      else exercise(adb, args.serial, staging))
        with args.receipt.open("x", encoding="utf-8") as file:
            json.dump(result, file, sort_keys=True, indent=2)
            file.write("\n")
    except (RuntimeError, ValueError) as err:
        parser.exit(1, f"{err}\n")
    except subprocess.TimeoutExpired:
        parser.exit(1, "adb_command_timeout\n")
    except OSError:
        parser.exit(1, "local_io_error\n")


if __name__ == "__main__":
    main()
