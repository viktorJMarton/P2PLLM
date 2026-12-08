import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from tools import stage_noise_marker_v2_pair as stager


class NoiseMarkerBundleTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.linux, self.android = self.root / "linux", self.root / "android"
        self.output = self.root / "pair.zip"
        for key, path, data in [
            ("V2_LINUX_SHA", self.linux, b"Linux fixture"),
            ("V2_ANDROID_SHA", self.android, b"Android fixture"),
        ]:
            path.write_bytes(data)
            pin = patch.object(stager, key, hashlib.sha256(data).hexdigest())
            pin.start()
            self.addCleanup(pin.stop)

    def test_exact_members_checksum_and_repeatability(self):
        expected = stager.stage(self.linux, self.android, self.output)
        second = self.root / "same.zip"
        stager.stage(self.linux, self.android, second)
        self.assertEqual(self.output.read_bytes(), second.read_bytes())
        with zipfile.ZipFile(self.output) as archive:
            manifest = json.loads(archive.read("manifest.json"))
            self.assertEqual(manifest, expected)
            self.assertEqual(set(archive.namelist()), set(manifest["artifacts"]) | {"manifest.json"})
            for name, path in {"android-arm64": self.android, "linux-x86_64": self.linux}.items():
                name += "/p2p-noise-host"
                self.assertEqual(archive.read(name), path.read_bytes())
                self.assertEqual(manifest["artifacts"][name]["sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
                self.assertEqual((archive.getinfo(name).external_attr >> 16) & 0o777, 0o700)
            self.assertIsNone(archive.testzip())

    def test_mutated_or_swapped_input_leaves_no_archive(self):
        with self.assertRaisesRegex(stager.StageError, "Linux binary"):
            stager.stage(self.android, self.linux, self.output)
        self.android.write_bytes(self.android.read_bytes() + b"!")
        with self.assertRaisesRegex(stager.StageError, "Android binary"):
            stager.stage(self.linux, self.android, self.output)
        self.assertFalse(self.output.exists())

    def test_existing_destination_unchanged(self):
        self.output.write_bytes(b"keep")
        with self.assertRaises(FileExistsError):
            stager.stage(self.linux, self.android, self.output)
        self.assertEqual(self.output.read_bytes(), b"keep")
        self.assertEqual(list(self.root.glob(".noise-pair-*")), [])

    def test_failed_zip_write_leaves_no_destination(self):
        real_write = stager.write_member

        def fail_on_second(archive, name, data, mode):
            if name.startswith("android-arm64/"):
                raise OSError("synthetic write failure")
            real_write(archive, name, data, mode)

        with patch.object(stager, "write_member", side_effect=fail_on_second):
            with self.assertRaises(OSError):
                stager.stage(self.linux, self.android, self.output)
        self.assertFalse(self.output.exists())
        self.assertEqual(list(self.root.glob(".noise-pair-*")), [])
