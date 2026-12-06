import hashlib
import json
import sys
from pathlib import Path
import shlex
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tools import check_android_split_device as device


class FakeAdb:
    def __init__(self):
        self.calls = []
        self.props = {"ro.build.version.sdk": b"34\n",
                      "ro.product.cpu.abilist": b"arm64-v8a,armeabi-v7a\n"}
        self.remote_digest_ok = True
        self.return_default_exit_code = False
        self.weird_marker = False
        self.bad_shell_feature = False
        self.leftovers = False
        self.cleanup_fails = False

    def __call__(self, argv, **kwargs):
        self.calls.append(argv)
        assert argv[:3] == ["adb-path", "-s", "TEST_DEVICE"], argv
        assert kwargs == {"capture_output": True, "timeout": 20, "check": False}
        rc, output = 0, b""
        if argv[3] == "get-state":
            output = b"device\n"
        elif argv[3] == "push":
            assert len(argv) == 6
        else:
            assert argv[3:6] == ["shell", "-T", "-n"]
            cmd, *args = shlex.split(argv[6])
            if cmd == "exit":
                rc = 0 if self.bad_shell_feature else int(args[0])
            elif cmd == "getprop":
                output = self.props.get(args[0], b"\n")
            elif cmd == "sha256sum":
                digest = device.FILES[args[0].rsplit("/", 1)[-1]][1]
                output = f"{digest if self.remote_digest_ok else '0' * 64}  {args[0]}\n".encode()
            elif cmd == "find":
                output = b"leftover\n" if self.leftovers else b""
            elif cmd == "rm" and self.cleanup_fails:
                rc = 1
            elif cmd.endswith("/" + device.PROBE):
                rc, output = (0, b"verified\n") if args[1] == "valid" else (3, b"rejected_before_load\n")
                if self.return_default_exit_code:
                    rc = 0
                if self.weird_marker:
                    output = b"unexpected\n"
        return subprocess.CompletedProcess(argv, rc, output, b"")

    def shell_calls(self):
        return [shlex.split(argv[6]) for argv in self.calls if argv[3] == "shell"]


class AndroidSplitDeviceTest(unittest.TestCase):
    def setUp(self):
        self.fake = FakeAdb()

    def run_device(self, serial="TEST_DEVICE"):
        with patch.object(device.secrets, "token_hex", return_value="1" * 32):
            with patch.object(device.subprocess, "run", self.fake):
                return device.exercise("adb-path", serial, Path("with spaces"))

    def test_exact_fresh_sequence_and_sanitized_receipt(self):
        result = self.run_device()
        self.assertEqual([(row["arm"], row["scenario"], row["exit"]) for row in result["observed"]],
                         list(device.CASES))
        self.assertFalse(result["physical_device_attested"])
        self.assertFalse(result["emulator_indicator_reported"])
        self.assertNotIn("TEST_DEVICE", repr(result))
        self.assertEqual(self.fake.shell_calls()[-1], [
            "rm", "-rf", "/data/local/tmp/p2pllm-split-" + "1" * 32])
        self.assertEqual(sum(call[3] == "push" for call in self.fake.calls), 5)
        self.assertTrue(all(call[4].startswith("with spaces")
                            for call in self.fake.calls if call[3] == "push"))

    def test_emulator_report_is_not_hardware_evidence(self):
        self.fake.props["ro.boot.qemu"] = b"1\n"
        result = self.run_device()
        self.assertTrue(result["emulator_indicator_reported"])
        self.assertFalse(result["physical_device_attested"])

    def test_old_api_stops_before_writing(self):
        self.fake.props["ro.build.version.sdk"] = b"25\n"
        with self.assertRaisesRegex(RuntimeError, "api26_arm64"):
            self.run_device()
        self.assertFalse(any(call[0] == "mkdir" for call in self.fake.shell_calls()))

    def test_wrong_abi_stops_before_writing(self):
        self.fake.props["ro.product.cpu.abilist"] = b"x86_64\n"
        with self.assertRaisesRegex(RuntimeError, "api26_arm64"):
            self.run_device()
        self.assertFalse(any(call[0] == "mkdir" for call in self.fake.shell_calls()))

    def test_invalid_serial_stops_before_subprocess(self):
        with self.assertRaisesRegex(ValueError, "serial"):
            self.run_device("A; echo test")
        self.assertFalse(self.fake.calls)

    def test_remote_mismatch_stops_before_execution_and_cleans_up(self):
        self.fake.remote_digest_ok = False
        with self.assertRaisesRegex(RuntimeError, "device_digest_mismatch"):
            self.run_device()
        self.assertFalse(any(call[0] == "chmod" for call in self.fake.shell_calls()))
        self.assertEqual(self.fake.shell_calls()[-1][0], "rm")

    def test_missing_shell_protocol_fails_before_writes(self):
        self.fake.bad_shell_feature = True
        with self.assertRaisesRegex(RuntimeError, "verify_shell_exit_forwarding"):
            self.run_device()
        self.assertFalse(any(call[0] == "mkdir" for call in self.fake.shell_calls()))

    def test_wrong_native_exit_cannot_pass(self):
        self.fake.return_default_exit_code = True
        with self.assertRaisesRegex(RuntimeError, "wrong-valid_exit_0"):
            self.run_device()
        self.assertEqual(self.fake.shell_calls()[-1][0], "rm")

    def test_unexpected_marker_fails(self):
        self.fake.weird_marker = True
        with self.assertRaisesRegex(RuntimeError, "unexpected_probe_marker"):
            self.run_device()
        self.assertEqual(self.fake.shell_calls()[-1][0], "rm")

    def test_leftovers_fail(self):
        self.fake.leftovers = True
        with self.assertRaisesRegex(RuntimeError, "left_private_copy"):
            self.run_device()
        self.assertEqual(self.fake.shell_calls()[-1][0], "rm")

    def test_cleanup_failure_cannot_pass(self):
        self.fake.cleanup_fails = True
        with self.assertRaisesRegex(RuntimeError, "cleanup_probe_directory"):
            self.run_device()

    def test_local_stage_rejects_wrong_content_and_symlink(self):
        with tempfile.TemporaryDirectory() as temp:
            bundle = Path(temp) / "bundle"
            staging = Path(temp) / "staging"
            bundle.mkdir()
            staging.mkdir()
            pin = (3, hashlib.sha256(b"abc").hexdigest())
            payload = bundle / "toy"
            with patch.object(device, "FILES", {"toy": pin}):
                payload.write_bytes(b"abc")
                device.stage(bundle, staging)
                self.assertEqual((staging / "toy").read_bytes(), b"abc")
                payload.write_bytes(b"xyz")
                with self.assertRaisesRegex(ValueError, "unrecognized_artifact"):
                    device.stage(bundle, staging)
                payload.unlink()
                try:
                    payload.symlink_to(staging / "toy")
                except OSError:
                    self.skipTest("symlink not available")
                with self.assertRaisesRegex(ValueError, "unrecognized_artifact"):
                    device.stage(bundle, staging)


class HostBundleCliTests(unittest.TestCase):
    def invoke(self, bundle, receipt, *extra):
        argv = ["check_android_split_device.py", "--verify-bundle-only", "--bundle", str(bundle),
                "--receipt", str(receipt), *extra]
        with patch.object(sys, "argv", argv), patch.object(device.shutil, "which",
                side_effect=AssertionError("ADB lookup forbidden")), patch.object(device, "exercise",
                side_effect=AssertionError("device execution forbidden")):
            device.main()

    def test_pins_only_receipt_has_no_device_claim(self):
        with tempfile.TemporaryDirectory() as temp:
            bundle = Path(temp)
            (bundle / "toy").write_bytes(b"abc")
            receipt = bundle / "receipt.json"
            digest = hashlib.sha256(b"abc").hexdigest()
            with patch.object(device, "FILES", {"toy": (3, digest)}):
                self.invoke(bundle, receipt, "--adb", "does-not-exist")
            result = json.loads(receipt.read_text())
            self.assertEqual(result["scope"], "host_bundle_verification_only")
            self.assertEqual(result["files"], {"toy": {"size": 3, "sha256": digest}})
            for key in ("adb_invoked", "android_exercised", "physical_device_attested", "network_feature_exercised"):
                self.assertIs(result[key], False)
            self.assertNotIn("observed", result)

    def test_modified_bytes_never_create_receipt(self):
        with tempfile.TemporaryDirectory() as temp:
            bundle = Path(temp)
            (bundle / "toy").write_bytes(b"xyz")
            receipt = bundle / "receipt.json"
            with patch.object(device, "FILES", {"toy": (3, hashlib.sha256(b"abc").hexdigest())}):
                with self.assertRaises(SystemExit) as exc:
                    self.invoke(bundle, receipt)
            self.assertEqual(exc.exception.code, 1)
            self.assertFalse(receipt.exists())

    def test_offline_flag_and_real_target_are_exclusive(self):
        with self.assertRaises(SystemExit) as exc:
            self.invoke(".", "unused.json", "--serial", "TEST_DEVICE")
        self.assertEqual(exc.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
