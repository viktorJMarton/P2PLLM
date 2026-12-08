"""Small public fixtures for the pinned Maven replay. No HTTP is performed."""

import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from tools import restore_android_maven as replay


class MavenReplayTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.mirror = self.root / "mirror"
        self.mirror.mkdir()
        self.receipt = self.root / "receipt.json"
        self.bytes = b"small public test artifact"
        self.row = [0, "demo/example/1/example-1.pom", len(self.bytes),
                    hashlib.sha256(self.bytes).hexdigest()]
        self.data = {"schema_version": 1, "columns": replay.COLUMNS,
                     "origins": ["https://repo.maven.apache.org/maven2/"], "files": [self.row]}

    def write(self, data=None):
        self.receipt.write_text(json.dumps(self.data if data is None else data), encoding="utf-8")
        return replay.read_receipt(self.receipt)

    def test_receipt_rejects_noncanonical_paths_and_unknown_sources(self):
        for invalid in ("../a/b/c.jar", "/a/b/c/d.jar", "a//b/c/d.jar",
                        "a/b/c/d.jar?foo", "a/b/c/d%2f.jar", "a/b/c/d.bin", "a/b/c/../d.jar"):
            with self.subTest(path=invalid), self.assertRaisesRegex(replay.RestoreError, "Maven path"):
                self.write({**self.data, "files": [[0, invalid, *self.row[2:]]]})
        with self.assertRaisesRegex(replay.RestoreError, "origins"):
            self.write({**self.data, "origins": ["https://example.invalid/packages/"]})
        with self.assertRaisesRegex(replay.RestoreError, "origin index"):
            self.write({**self.data, "files": [[True, *self.row[1:]]]})
        with self.assertRaisesRegex(replay.RestoreError, "Duplicate Maven path"):
            self.write({**self.data, "files": [self.row, self.row]})
        with self.assertRaisesRegex(replay.RestoreError, "size or digest"):
            self.write({**self.data, "files": [[*self.row[:2], 0, self.row[-1]]]})

    def test_atomic_verification_and_reuse(self):
        artifact, = self.write()
        def fetch(item, temp):
            self.assertEqual(item, artifact)
            temp.write_bytes(self.bytes)
        self.assertTrue(replay.restore_one(self.mirror, artifact, fetch))
        self.assertFalse(replay.restore_one(self.mirror, artifact, lambda *_: self.fail("unexpected fetch")))
        target = self.mirror / artifact.relative
        old = b"x" * len(self.bytes)
        target.write_bytes(old)
        with self.assertRaisesRegex(replay.RestoreError, "digest mismatch"):
            replay.restore_one(self.mirror, artifact, lambda *_: self.fail("unexpected replacement"))
        self.assertEqual(target.read_bytes(), old)

    def test_rejects_partial_transfer_and_does_not_publish_destination(self):
        artifact, = self.write()
        def fetch(_item, temporary):
            temporary.write_bytes(self.bytes[:-1])
        with self.assertRaisesRegex(replay.RestoreError, "file type or size"):
            replay.restore_one(self.mirror, artifact, fetch)
        target = self.mirror / artifact.relative
        self.assertFalse(target.exists())
        self.assertEqual(list(target.parent.iterdir()), [])

    def test_refuses_linked_destination_component(self):
        artifact, = self.write()
        outside = self.root / "outside"
        outside.mkdir()
        try:
            (self.mirror / "demo").symlink_to(outside, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("directory symlinks are unavailable")
        with self.assertRaisesRegex(replay.RestoreError, "Unsafe Maven directory"):
            replay.restore_one(self.mirror, artifact, lambda *_: self.fail("unexpected fetch"))
        self.assertEqual(list(outside.iterdir()), [])
