#!/usr/bin/env python3
"""Check an already-populated local MP-SPDZ source lock; never build or fetch."""

import argparse
import json
from pathlib import Path, PurePosixPath
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / "work" / "WORK-0003-privacy-primitive-selection" / "mascot-native-source-lock-20261207.json"
ROOT_COMMIT = "113c4e47dd94bca9ecab029d2f0abe649bea5c52"
ROOT_TREE = "2b94edf774dce15d2d91654c94428ad5b090d169"
MAX_TREES = 32
MAX_DEPTH = 6
SHA = re.compile(r"[a-f0-9]{40}")
PATH_PART = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*")


def git(path, *args):
    return subprocess.run(
        ["git", "-c", "core.fsmonitor=false", "-C", str(path), *args],
        check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20,
    ).stdout


def gitlinks(path):
    for entry in git(path, "ls-tree", "-r", "-z", "HEAD").split(b"\0"):
        if not entry.startswith(b"160000 "):
            continue
        meta, name = entry.split(b"\t", 1)
        mode, kind, oid = meta.decode("ascii").split()
        relative = name.decode("ascii")
        parts = relative.split("/")
        if (mode != "160000" or kind != "commit" or not SHA.fullmatch(oid)
                or len(relative) > 160 or not all(PATH_PART.fullmatch(x) for x in parts)):
            raise ValueError("unapproved Gitlink path or object format")
        yield relative, oid


def scan(root, commit, *, limit=MAX_TREES):
    root = root.resolve(strict=True)
    records = {}

    def visit(path, label, expected_commit, depth):
        if depth > MAX_DEPTH or len(records) >= limit or label in records:
            raise ValueError("recursive source closure exceeds its reviewed bounds")
        if not path.is_dir() or path.resolve(strict=True) != path:
            raise ValueError("missing or redirected Gitlink checkout")
        top = Path(git(path, "rev-parse", "--show-toplevel").decode().rstrip("\n"))
        if top != path:
            raise ValueError("missing standalone Gitlink checkout")
        oid, tree = git(path, "rev-parse", "HEAD", "HEAD^{tree}").decode("ascii").splitlines()
        if oid != expected_commit or not SHA.fullmatch(tree):
            raise ValueError("checkout commit differs from parent Gitlink")
        records[label] = {"commit": oid, "tree": tree}
        data = git(path, "status", "--porcelain=v1", "-z", "--untracked-files=all",
                   "--ignored=matching", "--ignore-submodules=all")
        if data:
            raise ValueError("checkout is not pristine; use an isolated source tree")
        for relative, link in gitlinks(path):
            sub = PurePosixPath(label) / relative
            visit(root.joinpath(*sub.parts), sub.as_posix(), link, depth + 1)

    visit(root, ".", commit, 0)
    return dict(sorted(records.items()))


def verify(root, lock):
    if (lock.get("schema_version") != 1
            or lock.get("checkouts", {}).get(".") != {"commit": ROOT_COMMIT, "tree": ROOT_TREE}):
        raise ValueError("invalid root pin")
    observed = scan(root, ROOT_COMMIT)
    if observed != lock["checkouts"]:
        raise ValueError("recursive source tree differs from lock")
    return {"status": "source_only_verified", "root_commit": ROOT_COMMIT,
            "root_tree": ROOT_TREE, "submodules": len(observed)-1,
            "native_executable_built": False, "runtime_executed": False,
            "privacy_verified": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("upstream_checkout", type=Path)
    try:
        lock = json.loads(LOCK.read_bytes())
        print(json.dumps(verify(parser.parse_args().upstream_checkout, lock), indent=2))
    except (OSError, ValueError, subprocess.SubprocessError):
        parser.exit(2, "pinned source verification failed; check commit, Gitlinks and clean worktrees\n")


if __name__ == "__main__":
    main()
