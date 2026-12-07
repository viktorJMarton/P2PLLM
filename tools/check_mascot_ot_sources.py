#!/usr/bin/env python3
"""Verify the audited local libOTe2 build-time source subset; never configure."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import check_mascot_source_tree as source

LOCK = source.LOCK.with_name("mascot-ot-build-sources-20261207.json")
NAMES = {"libOTe2", "cryptoTools", "coproto", "macoro", "function2"}


def verified_digest(root, relative):
    file = root / relative
    if not file.is_relative_to(root) or file.resolve(strict=True) != file or not file.is_file():
        raise ValueError("reviewed recipe is not a regular file in its source tree")
    with file.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify(root, lock):
    root = root.resolve(strict=True)
    records = lock.get("sources", {})
    if lock.get("schema_version") != 1 or set(records) != NAMES:
        raise ValueError("incomplete reviewed declaration")
    for name, approved in records.items():
        path = root / name
        top = Path(source.git(path, "rev-parse", "--show-toplevel").decode().rstrip("\n"))
        if path.resolve(strict=True) != path or top != path:
            raise ValueError("missing or redirected standalone checkout")
        commit, tree = source.git(path, "rev-parse", "HEAD", "HEAD^{tree}").decode("ascii").splitlines()
        if (commit, tree) != (approved["commit"], approved["tree"]):
            raise ValueError("build-time source identity changed")
        if source.git(path, "status", "--porcelain=v1", "--ignored=matching", "--untracked-files=all",
                      "--ignore-submodules=all"):
            raise ValueError("build-time source path has local changes")
        if dict(source.gitlinks(path)) != approved["direct_gitlinks"]:
            raise ValueError("declared Gitlink inventory changed")
        for file, digest in approved["reviewed_files"].items():
            if verified_digest(path, file) != digest:
                raise ValueError("reviewed CMake source bytes changed")
    topo = {"cryptoTools": {"coproto"}, "coproto": {"macoro", "function2"}}
    edges = lock["reviewed_fetch_subset"]
    if {a: set(b) for a, b in edges.items()} != topo:
        raise ValueError("required reviewed fetch edges missing")
    result = source.git(root / "coproto", "cat-file", "-t", records["coproto"]["commit"])
    if result != b"commit\n":
        raise ValueError("pinned coproto commit object is missing")
    tag = subprocess.run(
        ["git", "-C", str(root / "coproto"), "show-ref", "--tags", records["coproto"]["commit"], "--quiet"],
        capture_output=True, timeout=20, check=False,
    )
    if tag.returncode != 1:
        raise ValueError("unexpected tag-probe status; do not treat as offline ready")
    return {"status": "reviewed_build_time_subset_verified", "source_count": len(records),
            "reviewed_edges": 3, "coproto_local_commit_available": True,
            "upstream_tag_probe_exit": 1, "raw_fetch_recipe_is_offline_ready": False,
            "full_native_closure_verified": False, "native_build_executed": False,
            "runtime_executed": False, "privacy_verified": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_root", type=Path)
    try:
        result = verify(parser.parse_args().source_root, json.loads(LOCK.read_bytes()))
    except (OSError, ValueError, subprocess.SubprocessError):
        parser.exit(2, "reviewed build-time source subset verification failed\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
