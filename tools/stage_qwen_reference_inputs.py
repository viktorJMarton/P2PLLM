#!/usr/bin/env python3
"""Stage and hash-check the pinned 0.6B safetensors input set; never load it."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile
from urllib.request import urlopen

REVISION = "c1899de289a04d12100db370d81485cdf75e47ca"
MODEL_ID = "Qwen/Qwen3-0.6B"
ROOT = Path(__file__).resolve().parents[1]
FILE_NAMES = {
    "config.json", "generation_config.json", "tokenizer.json",
    "tokenizer_config.json", "merges.txt", "vocab.json", "LICENSE", "model.safetensors",
}


def pinned_entries(manifest):
    models = [m for m in manifest["models"] if m["repo_id"] == MODEL_ID]
    if len(models) != 1 or models[0]["revision"] != REVISION:
        raise ValueError("unexpected Qwen model pin")
    model = models[0]
    entries = model["files"] + model["weight_artifacts"]
    if len(entries) != len(FILE_NAMES) or {e["path"] for e in entries} != FILE_NAMES:
        raise ValueError("unexpected model artifact inventory")
    for entry in entries:
        name = entry["path"]
        if entry["url"] != f"https://huggingface.co/{MODEL_ID}/resolve/{REVISION}/{name}":
            raise ValueError("model artifact URL must use the exact official revision")
        digest = entry["sha256"]
        if (len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest)
                or type(entry["size_bytes"]) is not int or entry["size_bytes"] <= 0):
            raise ValueError("invalid pinned artifact metadata")
    return entries


def inspect(stream, entry, output=None):
    observed, sha = 0, hashlib.sha256()
    for block in iter(lambda: stream.read(1024 * 1024), b""):
        observed += len(block)
        if observed > entry["size_bytes"]:
            raise ValueError(f"{entry['path']}: larger than pinned size")
        sha.update(block)
        if output is not None:
            output.write(block)
    if observed != entry["size_bytes"] or sha.hexdigest() != entry["sha256"]:
        raise ValueError(f"{entry['path']}: pinned size or digest does not match")
    return {"size_bytes": observed, "sha256": sha.hexdigest()}


def stage(destination, entry, fetch):
    path = destination / entry["path"]
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise ValueError(f"{entry['path']}: expected a regular local file")
    if path.exists():
        with path.open("rb") as stream:
            return inspect(stream, entry)
    if not fetch:
        raise ValueError(f"{entry['path']}: missing (use --fetch to stage pins)")
    # A bad download never appears under the expected filename. Install
    # without replacing bytes added by another process during the download.
    fd, name = tempfile.mkstemp(prefix=".qwen-stage-", dir=destination)
    staging = Path(name)
    try:
        with os.fdopen(fd, "wb") as target, urlopen(entry["url"], timeout=45) as source:
            receipt = inspect(source, entry, target)
        os.link(staging, path)
        return receipt
    finally:
        staging.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--fetch", action="store_true", help="download missing official inputs")
    args = parser.parse_args()
    try:
        entries = pinned_entries(json.loads((ROOT / "config/model-baselines.json").read_text(encoding="utf-8")))
        if args.fetch:
            args.destination.mkdir(parents=True, exist_ok=True)
        if args.destination.is_symlink() or not args.destination.is_dir():
            raise ValueError("expected a local staging directory")
        files = {e["path"]: stage(args.destination, e, args.fetch) for e in entries}
    except (OSError, ValueError) as error:
        parser.exit(2, f"staging failed: {error}\n")
    print(json.dumps({"model": MODEL_ID, "revision": REVISION, "verified": files}, indent=2))


if __name__ == "__main__":
    main()
