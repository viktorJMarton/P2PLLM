import sys
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import stage_mascot_lab_tls as tls


@unittest.skipUnless(Path(tls.OPENSSL).is_file() and sys.platform.startswith("linux"),
                     "Linux OpenSSL offline probe")
class StageMascotLabTlsTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.destination = self.root / "state"

    def test_exact_offline_role_state_fresh_private_keys_and_no_overwrite(self):
        first = tls.stage(self.destination)
        for role, peer in (tls.ROLES, tls.ROLES[::-1]):
            directory = self.destination / role / "Player-Data"
            self.assertEqual(directory.stat().st_mode & 0o777, 0o700)
            self.assertEqual((directory / f"{role}.key").stat().st_mode & 0o777, 0o600)
            self.assertFalse((directory / f"{peer}.key").exists())
            self.assertEqual(tls.verify_role(directory, role), first["certificate_sha256"])
        second = tls.stage(self.root / "second")
        self.assertTrue(set(first["certificate_sha256"].values()).isdisjoint(
            second["certificate_sha256"].values()))
        self.assertFalse(first["tls_handshake_executed"])
        with self.assertRaises(FileExistsError):
            tls.stage(self.destination)

    def test_unexpected_entry_rejected_and_failed_new_stage_removed(self):
        tls.stage(self.destination)
        directory = self.destination / "P0" / "Player-Data"
        (directory / "unapproved.pem").touch()
        with self.assertRaisesRegex(ValueError, "inventory"):
            tls.verify_role(directory, "P0")
        failed = self.root / "failed"
        with patch.object(tls, "openssl", side_effect=ValueError("test")):
            with self.assertRaisesRegex(ValueError, "test"):
                tls.stage(failed)
        self.assertFalse(failed.exists())

    def test_symlink_redirect_rejected(self):
        self.destination.symlink_to(self.root / "unintended", target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "unredirected"):
            tls.stage(self.destination)
        self.assertFalse((self.root / "unintended").exists())
