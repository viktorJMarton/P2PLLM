"""Read-only evidence for Linux NDK r27; never download, accept terms or install."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "ndk;27.0.12077973"
ARCHIVE = "android-ndk-r27-linux.zip"
BYTES = 663957918
SHA1 = "5e5cd517bdb98d7e0faf2c494a3041291e71bdcc"
SHA256 = "2f17eb8bcbfdc40201c0b36e9a70826fcd2524ab7a2a235e2c71186c302da1dc"
MAX_METADATA_BYTES = 8 * 1024 * 1024


class VerificationError(ValueError):
    """Report a bounded error without dumping metadata or local paths."""


def one(parent, xpath, label):
    matches = parent.findall(xpath)
    if len(matches) != 1:
        raise VerificationError(f"Expected one {label}")
    return matches[0]


def parse_sdk_metadata(raw):
    if (not raw or len(raw) > MAX_METADATA_BYTES
            or b"\x00" in raw or re.search(br"<!\s*(?:DOCTYPE|ENTITY)\b", raw, re.I)):
        raise VerificationError("Invalid SDK repository metadata")
    try:
        # Require UTF-8 before parsing so DTD screening is not encoding-dependent.
        return ET.fromstring(raw.decode("utf-8-sig"))
    except (UnicodeError, ET.ParseError) as error:
        raise VerificationError("Malformed SDK repository metadata") from error


def verify_sdk_license(root, package, windows_license):
    license_id = one(package, "uses-license", "package license reference").get("ref")
    if license_id != windows_license["id"]:
        raise VerificationError("SDK license reference changed")
    license_node = one(root, f"./license[@id='{license_id}']", "SDK license text")
    if len(license_node) or not license_node.text:
        raise VerificationError("Invalid SDK license text")
    # XML parsers normalize LF; the October Windows lock hashed the exact UTF-8
    # bytes written via Windows text mode. Recreate that newline transformation.
    lf = license_node.text.encode("utf-8")
    crlf = license_node.text.replace("\n", "\r\n").encode("utf-8")
    if hashlib.sha256(crlf).hexdigest() != windows_license["sha256"]:
        raise VerificationError("SDK license text differs from Windows lock")
    return {
        "license_id": license_id,
        "license_lf_sha256": hashlib.sha256(lf).hexdigest(),
        "license_windows_crlf_sha256": windows_license["sha256"],
    }


def verify_metadata(raw, windows_license):
    root = parse_sdk_metadata(raw)
    package = one(root, f"./remotePackage[@path='{PACKAGE}']", "pinned NDK package")
    revision = one(package, "revision", "NDK revision")
    if ([one(revision, key, key).text for key in ("major", "minor", "micro")]
            != ["27", "0", "12077973"] or revision.findall("preview")):
        raise VerificationError("NDK package revision mismatch")
    linux = one(package, "archives/archive[host-os='linux']", "Linux archive")
    if one(linux, "host-os", "archive host").text != "linux":
        raise VerificationError("NDK archive host mismatch")
    complete = one(linux, "complete", "complete package record")
    checksum = one(complete, "checksum", "archive checksum")
    if (one(complete, "url", "archive URL").text != ARCHIVE
            or one(complete, "size", "archive size").text != str(BYTES)
            or checksum.text != SHA1 or checksum.attrib.get("type", "sha1") != "sha1"):
        raise VerificationError("Linux NDK archive metadata mismatch")

    return verify_sdk_license(root, package, windows_license)


def verify_archive(path):
    if not stat.S_ISREG(path.lstat().st_mode):
        raise VerificationError("Archive input must be a regular file")
    sha1, sha256 = hashlib.sha1(), hashlib.sha256()
    remaining = BYTES
    with path.open("rb") as stream:
        opened = os.fstat(stream.fileno())
        if not stat.S_ISREG(opened.st_mode) or opened.st_size != BYTES:
            raise VerificationError("Linux NDK archive size mismatch")
        while remaining:
            block = stream.read(min(remaining, 1024 * 1024))
            if not block:
                raise VerificationError("Linux NDK archive size changed during read")
            remaining -= len(block)
            sha1.update(block)
            sha256.update(block)
        if stream.read(1):
            raise VerificationError("Linux NDK archive size changed during read")
    if sha1.hexdigest() != SHA1 or sha256.hexdigest() != SHA256:
        raise VerificationError("Linux NDK archive checksum mismatch")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metadata", type=Path, required=True, help="Local Google repository XML snapshot")
    parser.add_argument("--archive", type=Path, help="Optional already obtained Linux ZIP; no extraction")
    args = parser.parse_args()
    try:
        lock = json.loads((ROOT / "config/development-windows.json").read_text(encoding="utf-8"))
        if not stat.S_ISREG(args.metadata.lstat().st_mode):
            raise VerificationError("Metadata input must be a regular file")
        with args.metadata.open("rb") as stream:
            metadata = verify_metadata(stream.read(MAX_METADATA_BYTES + 1), lock["android_license"])
        if args.archive is not None:
            verify_archive(args.archive)
        report = {"schema_version": 1, "package": PACKAGE, "host": "linux",
                  "status": "archive_bytes_verified" if args.archive is not None else "metadata_verified_only",
                  "archive": ARCHIVE, "expected_bytes": BYTES, "expected_sha1": SHA1,
                  "expected_sha256": SHA256, **metadata, "authorization_checked": False,
                  "terms_accepted": False, "installed": False}
        print(json.dumps(report, sort_keys=True))
    except (OSError, KeyError, ValueError) as error:
        reason = str(error) if isinstance(error, VerificationError) else "verification_input_or_io_failed"
        print(json.dumps({"status": "rejected", "reason": reason}))
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
