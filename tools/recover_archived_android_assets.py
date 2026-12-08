"""Restore the two pinned offline inputs from the exact archived WORK-0015 APK."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import zipfile

try:
    from prepare_android_inference import ROOT, CheckError, load_model_manifest
except ModuleNotFoundError:
    from tools.prepare_android_inference import ROOT, CheckError, load_model_manifest

ARCHIVED_APK = (509885353, "f91a77d23774228a48b3f827fce536297b3d3bae3aba843e9118270091ee6a19")
ARCHIVED_INPUTS = {
    "model.pte": (468633472, "07786b553d9661d36431426d06c268f385d453314f6722ca79f66c7e79653b48"),
    "tokenizer.json": (11422654, "aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4"),
}
PREFIX = "assets/local-model/"
CHUNK = 1024 * 1024


def digest_sized(source, expected_size, target=None):
    digest = hashlib.sha256()
    remaining = expected_size
    while remaining > 0:
        data = source.read(min(CHUNK, remaining))
        if not data:
            raise CheckError("Archive or asset truncated")
        digest.update(data)
        if target is not None:
            target.write(data)
        remaining -= len(data)
    if source.read(1):
        raise CheckError("Archive or asset longer than expected")
    return digest.hexdigest()


def recover(apk, output, archive_pin, input_pins):
    if not apk.is_file() or apk.is_symlink():
        raise CheckError("Expected a local regular APK")
    with apk.open("rb") as source:
        st = os.fstat(source.fileno())
        if (not stat.S_ISREG(st.st_mode) or st.st_size != archive_pin[0]
                or digest_sized(source, archive_pin[0]) != archive_pin[1]):
            raise CheckError("APK does not match the archived byte identity")
        source.seek(0)
        with zipfile.ZipFile(source) as bundle:
            members = {}
            for name, (size, _) in input_pins.items():
                matches = [item for item in bundle.infolist() if item.filename == PREFIX + name]
                if (len(matches) != 1 or matches[0].file_size != size or matches[0].is_dir()
                        or matches[0].compress_type != zipfile.ZIP_STORED
                        or stat.S_ISLNK(matches[0].external_attr >> 16)):
                    raise CheckError("Missing or unexpected archived model asset")
                members[name] = matches[0]
            output.mkdir(mode=0o700, exist_ok=False)
            try:
                for name, item in members.items():
                    size, expected = input_pins[name]
                    with bundle.open(item) as asset, (output / name).open("xb") as target:
                        actual = digest_sized(asset, size, target)
                    if actual != expected:
                        raise CheckError("Archived model asset hash mismatch")
            except BaseException:
                shutil.rmtree(output)
                raise
    return {"status": "verified_archived_inputs_only",
            "apk_sha256": archive_pin[1],
            "files": {name: {"bytes": pin[0], "sha256": pin[1]} for name, pin in input_pins.items()},
            "apk_installed_or_executed": False, "native_libraries_recovered": False}


def current_input_pins(root):
    manifest = load_model_manifest(root)
    pins = {"model.pte": (manifest["model_bytes"], manifest["model_sha256"]),
            "tokenizer.json": (manifest["tokenizer_bytes"], manifest["tokenizer_sha256"])}
    if manifest["quantization"] != "8da4w" or pins != ARCHIVED_INPUTS:
        raise CheckError("Current build pins differ from the 8da4w archived inputs")
    return pins


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archived_apk", type=Path)
    parser.add_argument("new_output_directory", type=Path)
    args = parser.parse_args()
    try:
        result = recover(args.archived_apk, args.new_output_directory,
                         ARCHIVED_APK, current_input_pins(ROOT))
    except (OSError, CheckError, zipfile.BadZipFile, ValueError):
        parser.exit(2, "Archived Android asset recovery rejected.\n")
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
