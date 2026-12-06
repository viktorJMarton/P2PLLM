"""Process-exit reference tests for a local, synthetic SQLite pointer."""

from contextlib import closing
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools import split_activation_lab as lab


PAYLOADS = {"toy.pte": b"synthetic-base", "adapter-a.ptd": b"side-a", "adapter-b.ptd": b"side-b"}
PINS = {key: (len(data), hashlib.sha256(data).hexdigest()) for key, data in PAYLOADS.items()}
CRASH = """
import os, sys
from tools import split_activation_lab as lab
lab.pinned.FILES = %r
class Crash(lab.ActivationLab):
    def _after_publish(self, stage):
        if stage == sys.argv[3]:
            os._exit(47)
x = Crash(sys.argv[1])
x.activate(sys.argv[2], "b")
""" % PINS


@unittest.skipUnless(os.name == "posix" and hasattr(os, "O_DIRECTORY"),
                     "requires the host POSIX directory sync API")
class SplitActivationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.db, self.bundle = root / "state", root / "bundle"
        self.db.mkdir()
        self.bundle.mkdir()
        for name, data in PAYLOADS.items():
            (self.bundle / name).write_bytes(data)
        handle = patch.object(lab.pinned, "FILES", PINS)
        handle.start()
        self.addCleanup(handle.stop)
        with closing(lab.ActivationLab(self.db)) as reader:
            reader.activate(self.bundle, "a")

    def observations(self, expected, operations):
        with closing(lab.ActivationLab(self.db)) as reader:
            self.assertEqual(reader.active(), expected)
            self.assertEqual(reader.db.execute(
                "SELECT operation,active FROM journal ORDER BY generation").fetchall(), operations)

    def crash(self, boundary):
        result = subprocess.run([sys.executable, "-c", CRASH, str(self.db), str(self.bundle), boundary],
                                capture_output=True, timeout=15, check=False)
        self.assertEqual(result.returncode, 47, result.stderr)

    def test_partial_is_unselectable_then_replaced_by_known_good_bytes(self):
        self.crash("before_artifact_rename")
        self.assertTrue((self.db / ".adapter-b.ptd.partial").exists())
        self.assertFalse((self.db / "adapter-b.ptd").exists())
        self.observations("a", [("activate", "a")])
        with closing(lab.ActivationLab(self.db)) as reader:
            reader.activate(self.bundle, "b")
        self.assertFalse((self.db / ".adapter-b.ptd.partial").exists())
        self.observations("b", [("activate", "a"), ("activate", "b")])

    def test_artifacts_without_pointer_survive_as_safe_nonactive_files(self):
        self.crash("durable_artifacts")
        self.assertTrue((self.db / "adapter-b.ptd").exists())
        self.observations("a", [("activate", "a")])
        with closing(lab.ActivationLab(self.db)) as reader:
            reader.activate(self.bundle, "b")
        self.observations("b", [("activate", "a"), ("activate", "b")])

    def test_pre_commit_crash_rolls_back_pointer_and_event_together(self):
        self.crash("before_commit")
        self.observations("a", [("activate", "a")])

    def test_post_commit_crash_preserves_pointer_and_previous_for_rollback(self):
        self.crash("after_commit")
        self.observations("b", [("activate", "a"), ("activate", "b")])
        with closing(lab.ActivationLab(self.db)) as reader:
            reader.rollback()
        self.observations("a", [("activate", "a"), ("activate", "b"), ("rollback", "a")])

    def test_wrong_bytes_cannot_change_active_and_reopen(self):
        (self.bundle / "adapter-b.ptd").write_bytes(b"side-x")
        with closing(lab.ActivationLab(self.db)) as reader:
            with self.assertRaisesRegex(ValueError, "digest_mismatch"):
                reader.activate(self.bundle, "b")
        self.observations("a", [("activate", "a")])
        self.assertFalse((self.db / "adapter-b.ptd").exists())

    def test_damaged_active_fails_closed_instead_of_loading_previous(self):
        with closing(lab.ActivationLab(self.db)) as reader:
            reader.activate(self.bundle, "b")
        (self.db / "adapter-b.ptd").write_bytes(b"side-x")
        with closing(lab.ActivationLab(self.db)) as reader:
            with self.assertRaisesRegex(ValueError, "digest_mismatch"):
                reader.active()
            self.assertEqual(reader.record(), ("b", "a", 2))

    def test_damaged_previous_prevents_rollback_and_keeps_good_active(self):
        with closing(lab.ActivationLab(self.db)) as reader:
            reader.activate(self.bundle, "b")
            (self.db / "adapter-a.ptd").write_bytes(b"side-x")
            with self.assertRaisesRegex(ValueError, "digest_mismatch"):
                reader.rollback()
        self.observations("b", [("activate", "a"), ("activate", "b")])


if __name__ == "__main__":
    unittest.main()
