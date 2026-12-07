import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import check_mascot_ot_sources as check


class MascotOTSourcesTests(unittest.TestCase):
    def test_incomplete_lock_stops_before_git(self):
        with patch.object(check.source, "git") as git:
            with self.assertRaisesRegex(ValueError, "incomplete"):
                check.verify(Path("."), {"schema_version": 1, "sources": {}})
        git.assert_not_called()

    def test_exact_recipe_digest_no_symlink_traversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            data = b"public synthetic recipe bytes\r\n"
            (root/"source").write_bytes(data)
            self.assertEqual(check.verified_digest(root,"source"), hashlib.sha256(data).hexdigest())
            (root/"alias").symlink_to(root/"source")
            with self.assertRaisesRegex(ValueError, "regular file"):
                check.verified_digest(root,"alias")

    def test_unexpected_identity_stops_before_recipe(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            lock = {"schema_version": 1, "sources": {
                name: {"commit": "a"*40, "tree": "b"*40} for name in sorted(check.NAMES)}}
            first = root / sorted(check.NAMES)[0]
            first.mkdir()
            with patch.object(check.source, "git", side_effect=[
                (str(first)+"\n").encode(), (("c"*40)+"\n"+("b"*40)+"\n").encode(),
            ]), patch.object(check, "verified_digest") as read:
                with self.assertRaisesRegex(ValueError, "identity changed"):
                    check.verify(root, lock)
                read.assert_not_called()


if __name__ == "__main__":
    unittest.main()
