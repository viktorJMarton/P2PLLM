"""Recreate the reviewed Windows Qwen wheel lock offline, without installing anything."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import export_qwen as export
from tools.run_checks import CheckError, safe_path

LOCK = ".artifacts/venvs/qwen-export/requirements.lock"
PLATFORM = "Windows x86_64 CPython3.12"


def render_lock(resolution):
    if resolution["platform"] != PLATFORM:
        raise CheckError("unexpected_lock_platform")
    expected = {}
    lines = []
    for package in resolution["packages"]:
        name, version, digest = (package[k] for k in ("name", "version", "sha256"))
        if (not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name) or name in expected or
                not re.fullmatch(r"[a-zA-Z0-9_.+!-]+", version) or
                not re.fullmatch(r"[a-f0-9]{64}", digest)):
            raise CheckError("invalid_wheel_lock_entry")
        expected[name] = version
        lines.append(f"{name}=={version} --hash=sha256:{digest}\n")
    if len(expected) != resolution["installed_closure_count"] or any(
        expected.get(name) != version for name, version in export.PACKAGES.items()
    ):
        raise CheckError("incomplete_wheel_lock")
    raw = "".join(lines).encode("ascii")
    if hashlib.sha256(raw).hexdigest() != resolution["lock_sha256"]:
        raise CheckError("restored_wheel_lock_hash_mismatch")
    return raw


def restore(root=ROOT):
    source = safe_path(root, "config/model-baselines.json")
    resolution = json.loads(source.read_text(encoding="utf-8"))["runtime"]["dependency_resolution"]
    raw = render_lock(resolution)
    target = safe_path(root, LOCK)
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        with target.open("xb") as stream:
            stream.write(raw)
    except FileExistsError:
        # At most the expected length plus one byte; never overwrite a local lock.
        with target.open("rb") as stream:
            if stream.read(len(raw) + 1) != raw:
                raise CheckError("existing_wheel_lock_differs") from None
        return "already_verified"
    return "restored"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    try:
        status = restore()
    except (OSError, ValueError, TypeError, KeyError, CheckError):
        print("qwen_wheel_lock_restore_failed", file=sys.stderr)
        return 1
    print(json.dumps({"status": status, "lock": LOCK, "scope": "exact_lock_bytes_only"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
