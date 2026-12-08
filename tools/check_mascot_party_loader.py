#!/usr/bin/env python3
"""Verify one fixed glibc process image with --list only (never enter main)."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import stat
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
HOST_LOCK = ROOT / "work/WORK-0003-privacy-primitive-selection/mascot-loader-host-20261208.json"
LOADER = "/lib64/ld-linux-x86-64.so.2"
HOST_ROOT = Path("/usr/lib/x86_64-linux-gnu")
MAX_LIBRARY = 128 * 1024**2
MAX_LIST = 65536
SHA = re.compile(r"[a-f0-9]{64}\Z")
NAME = r"[A-Za-z0-9._+-]+"
MAPPED = re.compile(rf"({NAME}) => (/[^\s]+) \(0x[0-9a-f]+\)\Z")
BARE = re.compile(rf"((?:/[^\s]+)|(?:{NAME})) \(0x[0-9a-f]+\)\Z")
STAGED = {
    "libsodium.so.23": ("libsodium.so.23.3.0", "85e2e494494f4f50c4b6d2b4ae90e885da1bfdefd52c4cc5767fd10abff62505"),
    "libboost_filesystem.so.1.83.0": ("libboost_filesystem.so.1.83.0", "2c7b57a0b57199accc88c1882db981a2181f313b2ad15e5a40a0e28914bf78fd"),
    "libboost_iostreams.so.1.83.0": ("libboost_iostreams.so.1.83.0", "c4d60b030e19d2874fda6b165944f6a45b3d0ffab8770a5b810b30659e7fafa4"),
}
SYSTEM = frozenset({
    "ld-linux-x86-64.so.2", "libgmpxx.so.4", "libgmp.so.10", "libssl.so.3",
    "libcrypto.so.3", "libstdc++.so.6", "libm.so.6", "libgcc_s.so.1",
    "libc.so.6", "libz.so.1", "libbz2.so.1.0", "liblzma.so.5", "libzstd.so.1",
})


def digest(path):
    if not stat.S_ISREG(path.stat().st_mode):
        raise ValueError("not a regular ELF input")
    with path.open("rb") as stream:
        if not 0 < stream.seek(0, 2) <= MAX_LIBRARY:
            raise ValueError("invalid ELF size")
        stream.seek(0)
        if stream.read(4) != b"\x7fELF":
            raise ValueError("input not ELF")
        stream.seek(0)
        return hashlib.file_digest(stream, "sha256").hexdigest()


def parse_listing(data):
    if not 0 < len(data) <= MAX_LIST:
        raise ValueError("loader listing outside bounds")
    resolved = {}
    vdso = False
    for raw in data.decode("ascii").splitlines():
        line = raw.strip()
        if match := MAPPED.fullmatch(line):
            name, path = match.groups()
        elif match := BARE.fullmatch(line):
            path = match[1]
            if path == "linux-vdso.so.1":
                if vdso:
                    raise ValueError("duplicate VDSO")
                vdso = True
                continue
            if path != LOADER:
                raise ValueError("unexpected loader entry")
            name = Path(path).name
        else:
            raise ValueError("unparsed loader entry")
        if name in resolved:
            raise ValueError("duplicate loader dependency")
        resolved[name] = Path(path)
    if not vdso or set(resolved) != SYSTEM | set(STAGED) | {"libSPDZ.so"}:
        raise ValueError("loader dependency set differs from fixed lab set")
    return resolved


def verify_listing(data, expected):
    resolved = parse_listing(data)
    for name, actual in resolved.items():
        path, pin = expected[name]
        if actual.resolve(strict=True) != path or digest(path) != pin:
            raise ValueError("loader picked an unexpected library")
    return sorted(resolved)


def layout(exe, stage, exe_sha, spdz_sha):
    exe = exe.resolve(strict=True)
    stage = stage.resolve(strict=True)
    if any(not re.fullmatch(r"/[A-Za-z0-9_./+-]+", str(path)) for path in (exe, stage)):
        raise ValueError("unsupported characters in exact loader paths")
    if exe.name != "mascot-party.x" or not all(SHA.fullmatch(x) for x in (exe_sha, spdz_sha)):
        raise ValueError("exact program identity is required")
    if digest(exe) != exe_sha:
        raise ValueError("program digest differs")
    spdz = exe.parent / "libSPDZ.so"
    if spdz.resolve(strict=True) != spdz or digest(spdz) != spdz_sha:
        raise ValueError("sibling libSPDZ digest differs")
    expected = {"libSPDZ.so": (spdz, spdz_sha)}
    for soname, (filename, pin) in STAGED.items():
        canonical = stage / filename
        if (stage / soname).resolve(strict=True) != canonical or canonical.resolve(strict=True) != canonical:
            raise ValueError("staged SONAME does not bind to the regular package file")
        if digest(canonical) != pin:
            raise ValueError("staged package file digest differs")
        expected[soname] = (canonical, pin)
    lock = json.loads(HOST_LOCK.read_bytes())
    if lock["schema_version"] != 1 or set(lock["objects"]) != SYSTEM:
        raise ValueError("incomplete host dependency lock")
    for soname, row in lock["objects"].items():
        name, pin = row["file"], row["sha256"]
        if not re.fullmatch(NAME, name) or not SHA.fullmatch(pin):
            raise ValueError("invalid host dependency lock")
        path = HOST_ROOT / name
        if path.resolve(strict=True) != path or digest(path) != pin:
            raise ValueError("host dependency digest differs")
        expected[soname] = (path, pin)
    return exe, stage, expected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path)
    parser.add_argument("staged_lib", type=Path)
    parser.add_argument("executable_sha256")
    parser.add_argument("libspdz_sha256")
    args = parser.parse_args()
    try:
        exe, stage, expected = layout(args.executable, args.staged_lib,
                                      args.executable_sha256, args.libspdz_sha256)
        if Path(LOADER).resolve(strict=True) != expected[Path(LOADER).name][0]:
            raise ValueError("unexpected ELF interpreter")
        result = subprocess.run(
            [LOADER, "--inhibit-cache", "--library-path", f"{exe.parent}:{stage}", "--list", str(exe)],
            capture_output=True, timeout=10, check=True,
            env={"PATH": "/usr/bin:/bin", "LC_ALL": "C", "HOME": "/nonexistent"},
        )
        if result.stderr:
            raise ValueError("unexpected loader diagnostics")
        names = verify_listing(result.stdout, expected)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        print("MP-SPDZ loader check rejected the fixed lab inputs", file=sys.stderr)
        return 2
    print(json.dumps({"dependencies": names, "host_objects": len(SYSTEM),
                      "staged_objects": len(STAGED), "program_main_executed": False,
                      "privacy_verified": False}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
