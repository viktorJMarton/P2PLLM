#!/usr/bin/env python3
"""Verify one local libdivide source pin and stage its unchanged header and notice."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import check_mascot_source_tree as source

COMMIT = "66190e9daa603cabe95d99f09fb79b5c186d0417"
TREE = "3de0f26c19032eda69f125c077c18e4de6d61efd"
FILES = {
    "libdivide.h": "4accff7eb5f817c63c7cfe340bf53bcd3aa12012ca1490cd079c51b3d23ec903",
    "LICENSE.txt": "524ffe6eed9d379255605a01076282517f8a41657c137fe00073e2c5659f4584",
}
LIMIT = 256 * 1024


def checked_bytes(path, expected):
    if path.is_symlink() or not path.is_file():
        raise ValueError("not a regular pinned file")
    with path.open("rb") as stream:
        raw = stream.read(LIMIT + 1)
    if not raw or len(raw) > LIMIT or hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError("pinned file bytes differ")
    return raw


def stage(checkout, destination):
    checkout = checkout.resolve(strict=True)
    identity = source.git(checkout, "rev-parse", "--show-toplevel", "HEAD", "HEAD^{tree}")
    if identity.decode().splitlines() != [str(checkout), COMMIT, TREE]:
        raise ValueError("unexpected libdivide checkout identity")
    if source.git(checkout, "status", "--porcelain=v1", "--ignored=matching", "--untracked-files=all"):
        raise ValueError("libdivide checkout is not pristine")
    contents = {name: checked_bytes(checkout / name, digest) for name, digest in FILES.items()}

    # Leave existing directories untouched. The build rechecks the digest on
    # every staged file and never installs outside the private scratch root.
    if not destination.is_absolute() or destination != destination.resolve(strict=False):
        raise ValueError("stage destination must be an absolute unredirected path")
    destination.mkdir(mode=0o700, exist_ok=False)
    include = destination / "include"
    include.mkdir(mode=0o700)
    for name, payload in contents.items():
        p = (include if name == "libdivide.h" else destination) / name
        with p.open("xb") as stream:
            stream.write(payload)
        checked_bytes(p, FILES[name])
    return {"commit": COMMIT, "tree": TREE, "staged_sha256": FILES, "license_selected": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(stage(args.checkout, args.destination), sort_keys=True))
    except (OSError, ValueError, subprocess.SubprocessError):
        parser.exit(2, "pinned libdivide staging rejected\n")


if __name__ == "__main__":
    main()
