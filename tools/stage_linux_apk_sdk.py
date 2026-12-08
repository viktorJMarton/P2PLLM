"""Stage the two approved, pre-obtained SDK ZIPs; no network or license writing."""

import argparse
from contextlib import contextmanager
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import stat
import tempfile
from zipfile import ZipFile, BadZipFile

try:
    import linux_android_sdk as sdk
    from verify_linux_ndk_r27 import MAX_METADATA_BYTES
except ModuleNotFoundError:
    from tools import linux_android_sdk as sdk
    from tools.verify_linux_ndk_r27 import MAX_METADATA_BYTES

ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Package:
    member_root: str
    relative: str
    packed_bytes: int
    sha1: str
    sha256: str
    members: int
    unpacked_bytes: int


BUILD_TOOLS = Package("android-15", f"build-tools/{sdk.BUILD_TOOLS}", sdk.BYTES, sdk.SHA1, sdk.SHA256,
                      168, 153_245_182)
PLATFORM = Package("android-35", "platforms/android-35", 64_273_788,
                   "0bb560a90a7a2cbd0dd8348224d518b638fe7949",
                   "0988cacad01b38a18a47bac14a0695f246bc76c1b06c0eeb8eb0dc825ab0c8e0",
                   11_162, 102_589_879)


@contextmanager
def verified_zip(path, spec):
    if not stat.S_ISREG(path.lstat().st_mode):
        raise sdk.VerificationError("SDK ZIP input must be a regular file")
    with path.open("rb") as stream:
        opened = os.fstat(stream.fileno())
        if not stat.S_ISREG(opened.st_mode) or opened.st_size != spec.packed_bytes:
            raise sdk.VerificationError("SDK ZIP size mismatch")
        sha1, sha256 = hashlib.sha1(), hashlib.sha256()
        remaining = spec.packed_bytes
        while remaining:
            block = stream.read(min(remaining, 1024 * 1024))
            if not block:
                raise sdk.VerificationError("SDK ZIP ended early")
            remaining -= len(block)
            sha1.update(block)
            sha256.update(block)
        if stream.read(1) or (sha1.hexdigest(), sha256.hexdigest()) != (spec.sha1, spec.sha256):
            raise sdk.VerificationError("SDK ZIP digest mismatch")
        stream.seek(0)
        with ZipFile(stream) as archive:
            yield archive


def unzip_package(archive, destination, spec):
    entries = archive.infolist()
    if len(entries) != spec.members or sum(entry.file_size for entry in entries) != spec.unpacked_bytes:
        raise sdk.VerificationError("SDK ZIP member inventory mismatch")
    paths = {}
    seen = set()
    for entry in entries:
        name = entry.filename
        path = PurePosixPath(name)
        mode = entry.external_attr >> 16
        if (len(path.parts) < 2 or path.parts[0] != spec.member_root or path.as_posix() != name
                or name != entry.orig_filename or any(p in (".", "..") for p in path.parts)
                or "\\" in name or ":" in name or not stat.S_ISREG(mode)):
            raise sdk.VerificationError("Unexpected SDK ZIP member")
        relative = PurePosixPath(*path.parts[1:])
        key = relative.as_posix().casefold()
        if key in seen:
            raise sdk.VerificationError("Duplicate SDK ZIP member")
        seen.add(key)
        paths[entry] = (relative, mode)
    for entry, (relative, mode) in paths.items():
        target = destination / str(relative)
        target.parent.mkdir(parents=True, exist_ok=True)
        with archive.open(entry) as source, target.open("xb") as output:
            shutil.copyfileobj(source, output, length=1024 * 1024)
        target.chmod(0o755 if mode & 0o111 else 0o644)


def stage(root, metadata_path, build_tools_path, platform_path):
    lock = json.loads((root / "config/development-windows.json").read_text(encoding="utf-8"))
    if not stat.S_ISREG(metadata_path.lstat().st_mode):
        raise sdk.VerificationError("Metadata input must be a regular file")
    with metadata_path.open("rb") as stream:
        metadata = sdk.verify_metadata(stream.read(MAX_METADATA_BYTES + 1), lock["android_license"])
    root_sdk = sdk.safe_path(root, sdk.SDK_RELATIVE)
    sources = ((build_tools_path, BUILD_TOOLS), (platform_path, PLATFORM))
    destinations = [sdk.safe_path(root, root_sdk / spec.relative) for _, spec in sources]
    if any(path.exists() for path in destinations):
        raise sdk.VerificationError("SDK package already exists; will not overwrite")
    root_sdk.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".apk-sdk-", dir=root_sdk) as temp:
        staging = Path(temp)
        for path, spec in sources:
            with verified_zip(path, spec) as archive:
                unzip_package(archive, staging / spec.relative, spec)
        sdk.check_sdk_packages(root, staging)
        for destination in destinations:
            destination.parent.mkdir(exist_ok=True)
        moved = []
        try:
            for (_, spec), destination in zip(sources, destinations):
                source = staging / spec.relative
                if destination.exists():
                    raise sdk.VerificationError("SDK package already exists; will not overwrite")
                source.rename(destination)
                moved.append((source, destination))
        except (OSError, sdk.VerificationError):
            for source, destination in reversed(moved):
                destination.rename(source)
            raise
    return {"schema_version": 1, "status": "staged", "sdk": sdk.SDK_RELATIVE.as_posix(),
            "packages": [spec.relative for _, spec in sources],
            "build_tools_sha256": BUILD_TOOLS.sha256, "platform_sha256": PLATFORM.sha256,
            "license_lf_sha256": metadata["license_lf_sha256"], "license_file_written": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metadata", required=True, type=Path)
    parser.add_argument("--build-tools", required=True, type=Path)
    parser.add_argument("--platform", required=True, type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(stage(ROOT, args.metadata, args.build_tools, args.platform), sort_keys=True))
    except (OSError, KeyError, ValueError, BadZipFile, sdk.CheckError) as error:
        reason = str(error) if type(error) in (sdk.CheckError, sdk.VerificationError) else "SDK ZIP staging failed"
        print(json.dumps({"status": "rejected", "reason": reason}))
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
