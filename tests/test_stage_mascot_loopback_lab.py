import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import stage_mascot_loopback_lab as lab


class StageMascotLoopbackLabTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.upstream = root / "source"
        self.output = root / "candidate"
        (self.upstream / "Networking").mkdir(parents=True)
        self.rows = []
        for name, _, old, new in lab.PATCHES:
            source = b"before\n" + old + b"\nafter\n"
            (self.upstream / name).write_bytes(source)
            self.rows.append((name, lab.sha256(source), old, new))
        pins = patch.object(lab, "PATCHES", self.rows)
        git = patch.object(lab.subprocess, "check_output", return_value=lab.REVISION + "\n")
        pins.start()
        self.git = git.start()
        self.addCleanup(pins.stop)
        self.addCleanup(git.stop)

    def test_exact_changes_in_fresh_tree_only(self):
        report = lab.stage_sources(self.upstream, self.output)
        for name, source_hash, old, new in self.rows:
            self.assertEqual(lab.sha256((self.upstream / name).read_bytes()), source_hash)
            expected = b"before\n" + new + b"\nafter\n"
            self.assertEqual((self.output / name).read_bytes(), expected)
            self.assertEqual(report["staged_sha256"][name], lab.sha256(expected))
        with self.assertRaises(FileExistsError):
            lab.stage_sources(self.upstream, self.output)

    def test_wrong_revision_and_wrong_source_fail_before_output(self):
        self.git.return_value = "wrong\n"
        with self.assertRaisesRegex(ValueError, "revision"):
            lab.stage_sources(self.upstream, self.output)
        self.git.return_value = lab.REVISION + "\n"
        (self.upstream / self.rows[1][0]).write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "source bytes"):
            lab.stage_sources(self.upstream, self.output)
        self.assertFalse(self.output.exists())

    def test_source_symlink_and_in_tree_output_rejected(self):
        with self.assertRaisesRegex(ValueError, "outside"):
            lab.stage_sources(self.upstream, self.upstream / "local")
        source = self.upstream / self.rows[0][0]
        other = self.output.with_suffix(".source")
        source.rename(other)
        os.symlink(other, source)
        with self.assertRaisesRegex(ValueError, "symlink"):
            lab.stage_sources(self.upstream, self.output)
        self.assertFalse(self.output.exists())
