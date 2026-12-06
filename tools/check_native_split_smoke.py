"""Verify the synthetic launcher in fresh host or QEMU user-mode processes."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess


CASES = (
    ("a", "valid", 0), ("b", "valid", 0), ("a", "valid", 0),
    ("a", "wrong-valid", 3), ("a", "corrupt", 3), ("a", "missing", 3),
    ("b", "wrong-valid", 3), ("b", "missing", 3),
)


def verify(binary, fixture, emulator=None):
    binary = binary.resolve(strict=True)
    fixture = fixture.resolve(strict=True)
    if not (fixture / "fixture-receipt.json").is_file() or (fixture / "missing.ptd").exists():
        raise ValueError("fixture_precondition_failed")
    prefix = []
    if emulator is not None:
        emulator = emulator.resolve(strict=True)
        version = subprocess.run([str(emulator), "--version"], capture_output=True,
                                 timeout=5, check=True, text=True).stdout.splitlines()[0]
        if not version.startswith("qemu-aarch64 version "):
            raise ValueError("unexpected_emulator")
        prefix = [str(emulator)]
    evidence = []
    for arm, scenario, expected_rc in CASES:
        check = subprocess.run([*prefix, str(binary), arm, scenario, str(fixture)], capture_output=True,
                               timeout=15, check=False)
        expected = b"verified\n" if expected_rc == 0 else b"rejected_before_load\n"
        if check.returncode != expected_rc or check.stdout != expected:
            raise RuntimeError(f"native_fixture_failure_{arm}_{scenario}_{check.returncode}")
        evidence.append({"arm": arm, "scenario": scenario, "exit": check.returncode})
    if any(fixture.glob(".verified-split-*")):
        raise RuntimeError("native_probe_left_private_copy")
    return {"scope": "linux_qemu_user_arm64_bionic" if emulator else "host_runtime_only",
            "emulator_version": version if emulator else None,
            "synthetic_only": True, "android_exercised": False,
            "network_exercised": False, "actual_model_exercised": False,
            "binary_sha256": hashlib.sha256(binary.read_bytes()).hexdigest(),
            "observed": evidence, "exact_inputs_per_success": 3}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--fixture", type=Path, required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--aarch64-user-emulator", type=Path)
    args = parser.parse_args()
    result = verify(args.binary, args.fixture, args.aarch64_user_emulator)
    with args.receipt.open("x", encoding="utf-8") as out:
        json.dump(result, out, sort_keys=True, indent=2)
        out.write("\n")


if __name__ == "__main__":
    main()
