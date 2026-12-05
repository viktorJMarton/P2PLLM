import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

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
