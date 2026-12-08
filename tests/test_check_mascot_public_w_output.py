from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tools import check_mascot_public_w_output as output
from tools import check_mascot_public_w_stage_b as stage


def frame(values):
    return ("p2p_owner_result [" + ", ".join(map(str, values)) + "]\n").encode("ascii")


class OutputCheckTests(unittest.TestCase):
    def setUp(self):
        _, self.expected = stage.fixture()
        self.valid = frame(self.expected)

    def test_exact_oracle_returns_digest_not_values_and_no_runtime_claim(self):
        result = output.check_output(self.valid, b"", 0, 0)
        self.assertEqual(result["owner_output_sha256"], stage.PIN_OUTPUT)
        self.assertEqual(result["owner_output_width"], 128)
        self.assertFalse(result["process_exits_observed"])
        self.assertFalse(result["runtime_or_mac_checks_verified"])
        self.assertFalse(result["privacy_verified"])

    def test_rejects_provisional_nonzero_and_helper_visibility(self):
        for helper, owner_status, helper_status in [(self.valid, 0, 0), (b"\n", 0, 0), (b"", 1, 0),
                                                    (b"", 0, -9), (b"", True, 0)]:
            with self.subTest(owner_status=owner_status, helper_status=helper_status), self.assertRaises(ValueError):
                output.check_output(self.valid, helper, owner_status, helper_status)

    def test_rejects_malformed_changed_or_ambiguous_frames(self):
        malformed = [b"", self.valid * 2, self.valid[:-1], self.valid[:-1] + b"\r\n",
                     self.valid.replace(b", ", b",", 1), frame(self.expected[:-1]),
                     frame([self.expected[0] + 1, *self.expected[1:]]),
                     frame([1032257, *self.expected[1:]]),
                     frame(["-0", *self.expected[1:]]), frame(["+1", *self.expected[1:]]),
                     self.valid + b"x" * output.MAX_BYTES]
        for data in malformed:
            with self.subTest(length=len(data)), self.assertRaises(ValueError):
                output.check_output(data, b"", 0, 0)

    @unittest.skipUnless(sys.platform == "linux", "Linux quarantine capture")
    def test_cli_rejects_alias_and_does_not_echo_capture(self):
        with tempfile.TemporaryDirectory() as temp:
            owner, helper = (Path(temp) / p for p in ("owner", "helper"))
            owner.write_bytes(self.valid)
            helper.hardlink_to(owner)
            argv = [sys.executable, "-B", str(output.ROOT / "tools/check_mascot_public_w_output.py"),
                    "--owner-output", str(owner), "--helper-output", str(helper),
                    "--owner-exit", "0", "--helper-exit", "0"]
            alias = subprocess.run(argv, capture_output=True, timeout=5)
            self.assertEqual(alias.returncode, 2)
            self.assertEqual(alias.stdout, b"")
            self.assertNotIn(self.valid, alias.stderr)
            helper.unlink()
            helper.symlink_to(owner)
            symlink = subprocess.run(argv, capture_output=True, timeout=5)
            self.assertEqual(symlink.returncode, 2)
            self.assertEqual(symlink.stdout, b"")
            helper.unlink()
            helper.touch()
            valid = subprocess.run(argv, capture_output=True, timeout=5)
            self.assertEqual(valid.returncode, 0)
            self.assertIn(stage.PIN_OUTPUT.encode(), valid.stdout)
            self.assertNotIn(self.valid, valid.stdout)
