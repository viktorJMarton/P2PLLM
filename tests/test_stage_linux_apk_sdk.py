"""Small ZIP fixtures for offline SDK staging and rejection paths."""

from dataclasses import replace
import hashlib
from pathlib import Path
import stat
import tempfile
import unittest
from zipfile import ZipFile, ZipInfo

from tools import stage_linux_apk_sdk as installer


class StageSdkTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.archive = self.root / "fixture.zip"

    def package(self, members):
        with ZipFile(self.archive, "w") as archive:
            for name, mode in members:
                info = ZipInfo(name)
                info.create_system = 3
                info.external_attr = mode << 16
                archive.writestr(info, b"fixture")
        raw = self.archive.read_bytes()
        return installer.Package("android-15", "build-tools/35.0.0", len(raw),
                                 hashlib.sha1(raw).hexdigest(), hashlib.sha256(raw).hexdigest(),
                                 len(members), 7 * len(members))

    def test_exact_hashes_and_executable_mode(self):
        spec = self.package([("android-15/aapt2", stat.S_IFREG | 0o755),
                             ("android-15/lib/info", stat.S_IFREG | 0o644)])
        out = self.root / "staging"
        with installer.verified_zip(self.archive, spec) as archive:
            installer.unzip_package(archive, out, spec)
        self.assertEqual((out / "aapt2").read_bytes(), b"fixture")
        self.assertEqual((out / "lib/info").read_bytes(), b"fixture")
        for changed in (replace(spec, sha1="0" * 40), replace(spec, sha256="0" * 64)):
            with self.assertRaisesRegex(installer.sdk.VerificationError, "digest mismatch"):
                with installer.verified_zip(self.archive, changed):
                    self.fail("unverified archive opened")
        self.archive.write_bytes(self.archive.read_bytes() + b"x")
        with self.assertRaisesRegex(installer.sdk.VerificationError, "size mismatch"):
            with installer.verified_zip(self.archive, spec):
                self.fail("unverified archive opened")

    def test_rejects_bad_members_before_extracting_anything(self):
        writable = stat.S_IFREG | 0o644
        for rejected in (("android-15/../other", writable), ("android-15//other", writable),
                         ("/android-15/file", writable), ("alternate/file", writable),
                         ("android-15/aApT2", writable),
                         ("android-15/alias", stat.S_IFLNK | 0o777)):
            spec = self.package([("android-15/aapt2", writable), rejected])
            out = self.root / "staging"
            with self.subTest(path=rejected[0]), installer.verified_zip(self.archive, spec) as archive:
                with self.assertRaises(installer.sdk.VerificationError):
                    installer.unzip_package(archive, out, spec)
            self.assertFalse(out.exists())

    def test_wrong_uncompressed_inventory_cannot_stage(self):
        spec = self.package([("android-15/aapt2", stat.S_IFREG | 0o755)])
        with installer.verified_zip(self.archive, spec) as archive:
            with self.assertRaisesRegex(installer.sdk.VerificationError, "inventory mismatch"):
                installer.unzip_package(archive, self.root / "staging", replace(spec, unpacked_bytes=6))
        self.assertFalse((self.root / "staging").exists())
