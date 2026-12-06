"""Reject out-of-contract APK inputs before running a build command."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import build_split_android_apks as builder


class AndroidApkBuildInputsTests(unittest.TestCase):
    def test_hash_size_and_symlink_are_checked(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "fixture"
            path.write_bytes(b"synthetic")
            wanted = builder.sha(b"synthetic")
            self.assertEqual(builder.verified(path, wanted, 9), b"synthetic")
            with self.assertRaises(ValueError):
                builder.verified(path, wanted, 8)
            with self.assertRaises(ValueError):
                builder.verified(path, builder.sha(b"modified"), 9)
            link = path.with_name("link")
            link.symlink_to(path)
            with self.assertRaises(ValueError):
                builder.verified(link, wanted, 9)

    def test_packaging_ignores_shell_binary_and_extra_assets(self):
        with tempfile.TemporaryDirectory() as work:
            base = Path(work)
            fixture = base / "toy.pte"
            fixture.write_bytes(b"x")
            library = base / builder.LIB
            library.write_bytes(b"y")
            (base / builder.PROBE).write_bytes(b"shell")
            (base / "extra.ptd").write_bytes(b"unexpected")
            with patch.object(builder, "FILES", {fixture.name: (1, builder.sha(b"x")),
                                                 builder.PROBE: (1, "")}), \
                    patch.object(builder, "JNI_SHA256", builder.sha(b"y")):
                self.assertEqual(builder.pack_assets(base, library), {
                    "assets/toy.pte": b"x", "lib/arm64-v8a/" + builder.LIB: b"y",
                })


if __name__ == "__main__":
    unittest.main()
