"""Restore a measured local Maven file set. No artifact is executed."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import tempfile


ORIGINS = {
    "https://dl.google.com/dl/android/maven2/",
    "https://repo.maven.apache.org/maven2/",
    "https://plugins.gradle.org/m2/",
}
COLUMNS = ["origin_index", "maven_path", "bytes", "sha256"]
MAX_RECEIPT_BYTES = 2 * 1024 * 1024
MAX_ARTIFACT_BYTES = 200 * 1024 * 1024
MAX_TOTAL_BYTES = 2 * 1024 * 1024 * 1024
MAX_FILES = 4000
PART = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.+-]{0,255}")


class RestoreError(ValueError):
    """Bounded diagnostic for receipt, verification or fetch failure."""


@dataclass(frozen=True)
class Artifact:
    url: str
    relative: PurePosixPath
    size: int
    sha256: str


def unique_object(items):
    result = {}
    for key, value in items:
        if key in result:
            raise RestoreError("Duplicate receipt field")
        result[key] = value
    return result


def read_receipt(path):
    if not stat.S_ISREG(path.lstat().st_mode):
        raise RestoreError("Receipt must be a regular file")
    with path.open("rb") as stream:
        raw = stream.read(MAX_RECEIPT_BYTES + 1)
    if not 0 < len(raw) <= MAX_RECEIPT_BYTES:
        raise RestoreError("Invalid Maven receipt size")
    record = json.loads(raw, object_pairs_hook=unique_object)
    if (not isinstance(record, dict) or type(record.get("schema_version")) is not int
            or record["schema_version"] != 1 or record.get("columns") != COLUMNS):
        raise RestoreError("Unrecognized Maven receipt schema")
    origins, files = record.get("origins"), record.get("files")
    if (not isinstance(origins, list) or not 1 <= len(origins) <= len(ORIGINS)
            or any(not isinstance(o, str) or o not in ORIGINS for o in origins)
            or len(set(origins)) != len(origins)):
        raise RestoreError("Unsupported Maven origins")
    if not isinstance(files, list) or not 0 < len(files) <= MAX_FILES:
        raise RestoreError("Invalid Maven receipt file count")
    artifacts = []
    seen = set()
    for row in files:
        if not isinstance(row, list) or len(row) != 4:
            raise RestoreError("Invalid Maven receipt row")
        index, name, size, sha = row
        if type(index) is not int or not 0 <= index < len(origins):
            raise RestoreError("Invalid Maven origin index")
        if not isinstance(name, str) or len(name) > 1024:
            raise RestoreError("Invalid Maven path")
        relative = PurePosixPath(name)
        if (relative.is_absolute() or relative.as_posix() != name or len(relative.parts) < 4
                or any(not PART.fullmatch(p) for p in relative.parts)
                or relative.suffix not in (".pom", ".module", ".jar", ".aar")):
            raise RestoreError("Invalid Maven path")
        if name.casefold() in seen:
            raise RestoreError("Duplicate Maven path")
        seen.add(name.casefold())
        if (type(size) is not int or not 0 < size <= MAX_ARTIFACT_BYTES
                or not isinstance(sha, str) or not re.fullmatch(r"[a-f0-9]{64}", sha)):
            raise RestoreError("Invalid Maven size or digest")
        artifacts.append(Artifact(origins[index] + name, relative, size, sha))
    if sum(a.size for a in artifacts) > MAX_TOTAL_BYTES:
        raise RestoreError("Maven receipt exceeds byte budget")
    return artifacts


def verify_file(path, artifact):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_size != artifact.size:
        raise RestoreError(f"Wrong Maven file type or size: {artifact.relative}")
    with path.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != artifact.sha256:
        raise RestoreError(f"Maven digest mismatch: {artifact.relative}")


def curl_fetch(artifact, temporary):
    result = subprocess.run(
        ["curl", "--disable", "--fail", "--silent", "--show-error", "--location",
         "--proto", "=https", "--proto-redir", "=https", "--retry", "1",
         "--max-time", "75", "--max-filesize", str(artifact.size),
         "--output", str(temporary), artifact.url],
        stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=160, check=False,
    )
    if result.returncode:
        raise RestoreError(f"Maven download returned {result.returncode}: {artifact.relative}")


def restore_one(root, artifact, fetch=curl_fetch):
    parent = root
    for part in artifact.relative.parts[:-1]:
        parent /= part
        parent.mkdir(exist_ok=True)
        if not stat.S_ISDIR(parent.lstat().st_mode):
            raise RestoreError(f"Unsafe Maven directory: {artifact.relative}")
    target = parent / artifact.relative.name
    if target.exists() or target.is_symlink():
        verify_file(target, artifact)
        return False
    fd, temp = tempfile.mkstemp(prefix=".maven-", dir=parent)
    os.close(fd)
    temporary = Path(temp)
    try:
        fetch(artifact, temporary)
        verify_file(temporary, artifact)
        try:
            os.link(temporary, target)
            return True
        except FileExistsError:
            verify_file(target, artifact)
            return False
    finally:
        temporary.unlink(missing_ok=True)


def restore(receipt, path, jobs):
    artifacts = read_receipt(receipt)
    path.mkdir(parents=True, exist_ok=True)
    if not stat.S_ISDIR(path.lstat().st_mode):
        raise RestoreError("Output must be a local directory, not a symlink")
    root = path.resolve(strict=True)
    errors = []
    downloaded = 0
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        for artifact, future in zip(artifacts, [pool.submit(restore_one, root, a) for a in artifacts]):
            try:
                downloaded += future.result()
            except (OSError, RestoreError, subprocess.SubprocessError) as error:
                errors.append(str(error) if type(error) is RestoreError else f"Could not restore: {artifact.relative}")
    report = {"status": "incomplete" if errors else "verified", "files": len(artifacts),
              "downloaded": downloaded, "reused": len(artifacts) - downloaded - len(errors),
              "failed": len(errors), "errors": errors[:10]}
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipt", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--jobs", default=16, type=int, choices=range(1, 25))
    args = parser.parse_args()
    try:
        report = restore(args.receipt, args.output, args.jobs)
    except (OSError, RestoreError, ValueError) as error:
        report = {"status": "rejected",
                  "reason": str(error) if type(error) is RestoreError else "Could not read receipt or repository"}
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "verified" else 2


if __name__ == "__main__":
    raise SystemExit(main())
