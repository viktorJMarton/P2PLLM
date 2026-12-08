#!/usr/bin/env python3
"""Stage two pinned WORK-0004 probe binaries locally; never invoke ADB or a peer."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import tempfile
import zipfile

if __package__:
    from .plan_noise_android_pair import V2_ANDROID_SHA, V2_LAB_REVISION, V2_LINUX_SHA
else:
    from plan_noise_android_pair import V2_ANDROID_SHA, V2_LAB_REVISION, V2_LINUX_SHA


MAX_BINARY_BYTES = 64 * 1024**2
STAMP = (1980, 1, 1, 0, 0, 0)


class StageError(ValueError):
    """Invalid source artifact."""


def read_artifact(path, expected, endpoint):
    if not stat.S_ISREG(path.stat().st_mode):
        raise StageError(f"{endpoint} input is not a regular file")
    with path.open("rb") as stream:
        data = stream.read(MAX_BINARY_BYTES + 1)
    if not 0 < len(data) <= MAX_BINARY_BYTES:
        raise StageError(f"{endpoint} input exceeds bounds or is empty")
    if hashlib.sha256(data).hexdigest() != expected:
        raise StageError(f"{endpoint} binary does not match marker-v2 SHA-256")
    return data


def write_member(archive, name, data, mode):
    info = zipfile.ZipInfo(name, STAMP)
    info.create_system = 3
    info.external_attr = (stat.S_IFREG | mode) << 16
    archive.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)


def stage(linux, android, output):
    pins = {
        "linux-x86_64/p2p-noise-host": (linux, V2_LINUX_SHA, "Linux"),
        "android-arm64/p2p-noise-host": (android, V2_ANDROID_SHA, "Android"),
    }
    # The exact buffers verified here are the only bytes written to the archive.
    artifacts = {
        name: read_artifact(path, digest, endpoint)
        for name, (path, digest, endpoint) in pins.items()
    }
    manifest = {
        "profile": "marker-v2",
        "lab_revision": V2_LAB_REVISION,
        "scope": "synthetic-only binary staging; not an observation or device result",
        "artifacts": {
            name: {"bytes": len(data), "sha256": pins[name][1]}
            for name, data in artifacts.items()
        },
    }
    # Build privately beside the destination, then publish only a complete ZIP.
    # Hard-link creation fails rather than overwriting any existing path.
    with tempfile.NamedTemporaryFile(dir=output.parent, prefix=".noise-pair-") as stream:
        with zipfile.ZipFile(stream, "w") as archive:
            for name, data in artifacts.items():
                write_member(archive, name, data, 0o700)
            encoded = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("utf-8")
            write_member(archive, "manifest.json", encoded, 0o600)
        stream.flush()
        os.link(stream.name, output)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--linux-binary", type=Path, required=True)
    parser.add_argument("--android-binary", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True, help="new local ZIP path")
    args = parser.parse_args()
    try:
        manifest = stage(args.linux_binary, args.android_binary, args.output)
    except StageError as error:
        parser.error(str(error))
    except FileExistsError:
        parser.error("output already exists; choose an unused path")
    except OSError:
        parser.error("unable to read the selected inputs or write the local ZIP")
    print(json.dumps(manifest, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
