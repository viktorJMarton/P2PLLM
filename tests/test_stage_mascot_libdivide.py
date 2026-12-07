import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import stage_mascot_libdivide as tool


class LibdivideStageTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.checkout = self.root / "source"
        self.checkout.mkdir()
        self.header = self.checkout / "libdivide.h"
        self.header.write_bytes(b"fixture header")
        (self.checkout / "LICENSE.txt").write_bytes(b"fixture notice")
        self.output = self.root / "stage"
        digests = {name: hashlib.sha256((self.checkout / name).read_bytes()).hexdigest()
                   for name in tool.FILES}
        self.enterContext(patch.object(tool, "FILES", digests))
        self.git = self.enterContext(patch.object(tool.source, "git"))
        self.git.side_effect = [(f"{self.checkout}\n{tool.COMMIT}\n{tool.TREE}\n").encode(), b""]

    def test_exact_bytes_and_no_license_selection(self):
        result = tool.stage(self.checkout, self.output)
        self.assertEqual((self.output / "include/libdivide.h").read_bytes(), self.header.read_bytes())
        self.assertEqual((self.output / "LICENSE.txt").read_bytes(), b"fixture notice")
        self.assertFalse(result["license_selected"])

    def test_corrupt_bytes_fail_before_stage(self):
        self.header.write_bytes(b"bad")
        with self.assertRaisesRegex(ValueError, "bytes differ"):
            tool.stage(self.checkout, self.output)
        self.assertFalse(self.output.exists())

    def test_existing_stage_never_changes(self):
        self.output.mkdir()
        old = self.output / "keep"
        old.write_text("untouched")
        with self.assertRaises(FileExistsError):
            tool.stage(self.checkout, self.output)
        self.assertEqual(list(self.output.iterdir()), [old])


if __name__ == "__main__":
    unittest.main()
