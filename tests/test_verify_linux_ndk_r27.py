"""Public Linux NDK pin verification with tiny non-executable fixtures."""
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import verify_linux_ndk_r27 as audit


TERMS = "fixture\nnot vendor terms\n"
LOCK = {"id": "android-sdk-license",
        "sha256": hashlib.sha256(TERMS.replace("\n", "\r\n").encode()).hexdigest()}
PACKAGE = f"""<remotePackage path="{audit.PACKAGE}">
<revision><major>27</major><minor>0</minor><micro>12077973</micro></revision>
<uses-license ref="android-sdk-license"/>
<archives><archive><host-os>linux</host-os><complete><url>{audit.ARCHIVE}</url>
<size>{audit.BYTES}</size><checksum>{audit.SHA1}</checksum></complete></archive>
<archive><host-os>windows</host-os></archive></archives></remotePackage>"""
FIXTURE = f'<root><license id="android-sdk-license">{TERMS}</license>{PACKAGE}</root>'


class LinuxNdkVerificationTests(unittest.TestCase):
    def test_metadata_distinguishes_same_terms_from_authorization(self):
        for newline in ("\n", "\r\n"):
            result = audit.verify_metadata(FIXTURE.replace("\n", newline).encode(), LOCK)
            self.assertEqual(result["license_windows_crlf_sha256"], LOCK["sha256"])
            self.assertEqual(result["license_lf_sha256"], hashlib.sha256(TERMS.encode()).hexdigest())
            self.assertNotIn("terms_accepted", result)

    def test_wrong_host_revision_size_digest_and_terms_rejected(self):
        for before, after in (("linux</host-os>", "macosx</host-os>"),
                              ("<micro>12077973", "<micro>12077974"),
                              ("</revision>", "<preview>1</preview></revision>"),
                              (str(audit.BYTES), str(audit.BYTES - 1)),
                              (audit.SHA1, "0" * 40),
                              (audit.ARCHIVE, "https://example.invalid/" + audit.ARCHIVE),
                              ("not vendor terms", "changed terms")):
            with self.subTest(field=before), self.assertRaises(audit.VerificationError):
                audit.verify_metadata(FIXTURE.replace(before, after).encode(), LOCK)

    def test_duplicate_package_host_and_entity_markup_rejected(self):
        for xml in (FIXTURE.replace("</root>", PACKAGE + "</root>"),
                    FIXTURE.replace("<host-os>windows", "<host-os>linux"),
                    '<!DOCTYPE root [<!ENTITY x "x">]>' + FIXTURE):
            with self.subTest(size=len(xml)), self.assertRaises(audit.VerificationError):
                audit.verify_metadata(xml.encode(), LOCK)

    def test_local_archive_requires_exact_bytes_and_both_checksums(self):
        fixture = b"unopened test archive"
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / audit.ARCHIVE
            with patch.multiple(audit, BYTES=len(fixture), SHA1=hashlib.sha1(fixture).hexdigest(),
                                SHA256=hashlib.sha256(fixture).hexdigest()):
                path.write_bytes(fixture)
                audit.verify_archive(path)
                path.write_bytes(b"X" + fixture[1:])
                with self.assertRaisesRegex(audit.VerificationError, "checksum mismatch"):
                    audit.verify_archive(path)
                path.write_bytes(fixture[:-1])
                with self.assertRaisesRegex(audit.VerificationError, "size mismatch"):
                    audit.verify_archive(path)
