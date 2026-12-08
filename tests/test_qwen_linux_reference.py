import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace

from tools import qwen_linux_reference as linux
from tools.run_checks import CheckError


class LinuxReferenceTests(unittest.TestCase):
    def test_exact_hash_lock_and_roots(self):
        versions = linux.lock_versions(linux.LOCK.read_bytes())
        self.assertEqual(len(versions), 38)
        self.assertEqual(versions["torch"], "2.14.0+cpu")
        self.assertEqual(versions["transformers"], "5.0.0rc1")
        self.assertNotIn("executorch", versions)
        self.assertNotIn("antlr4-python3-runtime", versions)

    def test_lock_rejects_duplicate_and_unhashed_lines(self):
        raw = linux.LOCK.read_bytes()
        for bad in (raw + raw.splitlines()[1] + b"\n", raw + b"dummy==1\n",
                    raw.replace(b"torch==2.14.0+cpu", b"torch==2.14.0")):
            with self.subTest(bad=bad[-22:]), self.assertRaises(CheckError):
                linux.lock_versions(bad)

    def test_drift_prefix_preserves_first_three_pilot_cases(self):
        full = linux.reference_cases("pilot")
        self.assertEqual(len(full), 13)
        self.assertEqual(linux.reference_cases("drift-prefix"), full[:3])
        self.assertEqual([case["id"] for case in full[:3]], ["G01", "HU01", "HU02"])
        self.assertEqual(linux.reference_cases("greeting"), full[:1])
        with self.assertRaises(CheckError):
            linux.reference_cases("arbitrary-user-prompt")

    def test_token_observer_records_once_and_never_stops_generation(self):
        ticks = iter([1.25])
        observer = linux.FirstTokenObservation(3, lambda: next(ticks))
        self.assertIs(observer(SimpleNamespace(shape=(1, 4)), None), False)
        self.assertIs(observer(SimpleNamespace(shape=(1, 5)), None), False)
        self.assertEqual(observer.summary(1, 2, 4), {
            "first_token_observed_seconds": 0.25,
            "seconds_after_first_token": 0.75,
            "tokens_per_second_after_first": 4.0,
        })
        self.assertIsNone(observer.summary(1, 2, 1)["tokens_per_second_after_first"])

    def test_token_observer_rejects_missing_late_and_invalid_clock(self):
        observer = linux.FirstTokenObservation(3, lambda: 1.25)
        with self.assertRaisesRegex(CheckError, "missing_or_invalid"):
            observer.summary(1, 2, 4)
        with self.assertRaisesRegex(CheckError, "not_at_single_append"):
            observer(SimpleNamespace(shape=(1, 5)), None)
        observer(SimpleNamespace(shape=(1, 4)), None)
        with self.assertRaisesRegex(CheckError, "missing_or_invalid"):
            observer.summary(1.5, 2, 4)

    def test_bad_thread_choice_leaves_no_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "report.json"
            proc = subprocess.run([sys.executable, "-I", str(linux.ROOT / "tools/qwen_linux_reference.py"),
                                   tmp, str(report), "--seed", "0", "--threads", "0"],
                                  capture_output=True, timeout=30)
            self.assertEqual(proc.returncode, 2)
            self.assertFalse(report.exists())

    def test_refuses_to_replace_existing_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "report.json"
            report.write_bytes(b"existing")
            proc = subprocess.run([sys.executable, "-I", str(linux.ROOT / "tools/qwen_linux_reference.py"),
                                   tmp, str(report), "--seed", "0"], capture_output=True,
                                  env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}, timeout=30)
            self.assertNotEqual(proc.returncode, 0)
            self.assertEqual(report.read_bytes(), b"existing")


if __name__ == "__main__":
    unittest.main()
