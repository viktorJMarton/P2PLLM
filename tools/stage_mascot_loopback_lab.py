#!/usr/bin/env python3
"""Stage two pinned MP-SPDZ networking sources for a synthetic local lab."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

REVISION = "113c4e47dd94bca9ecab029d2f0abe649bea5c52"
PATCHES = (
    (
        "Networking/ServerSocket.cpp",
        "9812f77b8ee53a0bfbefebee5d5e28fff1e07ea0ddc304885103334be97dfbd3",
        b"  serv.sin_addr.s_addr = INADDR_ANY; /* set our address to any interface */",
        b"  serv.sin_addr.s_addr = htonl(INADDR_LOOPBACK);",
    ),
    (
        "Networking/sockets.cpp",
        "0607d472de1d69ea1365c173683b94f863600d079f45e9059ac854c6d0417fd2",
        b"   hints.ai_flags = AI_CANONNAME;",
        b'   if (!hostname || strcmp(hostname, "127.0.0.1") != 0)\n'
        b'     exit_error("Synthetic lab: IPv4 destination must be 127.0.0.1");\n'
        b"   hints.ai_flags = AI_NUMERICHOST;",
    ),
)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def stage_sources(upstream: Path, output: Path) -> dict:
    upstream = upstream.resolve(strict=True)
    output = output.resolve()
    if output == upstream or upstream in output.parents:
        raise ValueError("the staging directory must be outside the source checkout")
    revision = subprocess.check_output(
        ["git", "-C", str(upstream), "rev-parse", "HEAD"], text=True
    ).strip()
    if revision != REVISION:
        raise ValueError("upstream revision does not match the lab pin")

    staged = {}
    for path, digest, old, new in PATCHES:
        source_path = upstream / path
        if source_path.is_symlink() or source_path.parent.is_symlink():
            raise ValueError(f"{path}: symlink not accepted")
        source = source_path.read_bytes()
        if sha256(source) != digest or source.count(old) != 1:
            raise ValueError(f"{path}: source bytes or unique patch anchor did not match")
        staged[path] = source.replace(old, new, 1)

    output.mkdir()
    (output / "Networking").mkdir()
    for path, patched in staged.items():
        (output / path).write_bytes(patched)
    return {
        "upstream_revision": revision,
        "staged_sha256": {path: sha256(data) for path, data in staged.items()},
        "scope": "synthetic lab sources only; no runtime isolation claim",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("upstream", type=Path)
    parser.add_argument("output", type=Path, help="new directory outside the source checkout")
    args = parser.parse_args()
    try:
        result = stage_sources(args.upstream, args.output)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"lab staging denied: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
