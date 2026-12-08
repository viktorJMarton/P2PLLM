"""Verify packaged debug-app bytes against staged and merged inputs; no install or signing."""

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import stat
from zipfile import BadZipFile, ZipFile, ZIP_STORED

try:
    from prepare_android_inference import CheckError, LICENSE, load_model_manifest, safe_path
except ModuleNotFoundError:
    from tools.prepare_android_inference import CheckError, LICENSE, load_model_manifest, safe_path


ROOT = Path(__file__).resolve().parents[1]
ASSET = "assets/local-model/"
NATIVE = "lib/arm64-v8a/"
CORE = {"libp2p_inference.so", "libc++_shared.so", "libp2p_android_bridge.so"}


def file_record(path):
    if not stat.S_ISREG(path.lstat().st_mode):
        raise CheckError("Expected a regular staged file")
    with path.open("rb") as stream:
        return path.stat().st_size, hashlib.file_digest(stream, "sha256").hexdigest()


def member_record(apk, entry, expected_size):
    if entry.file_size != expected_size:
        raise CheckError(f"APK member size mismatch: {entry.filename}")
    with apk.open(entry) as stream:
        return entry.file_size, hashlib.file_digest(stream, "sha256").hexdigest()


def map_files(root):
    if not root.is_dir() or root.is_symlink():
        raise CheckError("Missing or linked staging directory")
    result = {}
    for path in root.rglob("*"):
        if path.is_symlink():
            raise CheckError("Linked staging input")
        if not path.is_dir():
            result[path.relative_to(root).as_posix()] = path
    return result


def inspect(apk_path, assets_dir, libs_dir, merged_dir, manifest):
    apk_size, apk_hash = file_record(apk_path)
    assets = map_files(assets_dir)
    native = map_files(libs_dir)
    merged = map_files(merged_dir)
    mandatory = {
        "model.pte": (manifest["model_bytes"], manifest["model_sha256"]),
        "tokenizer.json": (manifest["tokenizer_bytes"], manifest["tokenizer_sha256"]),
        "LICENSE": LICENSE,
    }
    if not (set(mandatory) | {"runtime-notices/inventory.json"}) <= assets.keys():
        raise CheckError("Required staged model or notices missing")
    if set(native) != CORE or not CORE <= merged.keys():
        raise CheckError("Required staged native libraries missing or unexpected")
    for name in sorted(CORE):
        if file_record(native[name]) != file_record(merged[name]):
            raise CheckError(f"Merged library differs from staged library: {name}")
    with ZipFile(apk_path) as apk:
        entries = {}
        for entry in apk.infolist():
            name = entry.filename
            p = PurePosixPath(name.rstrip("/") if entry.is_dir() else name)
            if (not name or p.is_absolute() or "\\" in name or p.as_posix() != name.rstrip("/")
                    or ".." in p.parts or name != entry.orig_filename or name in entries):
                raise CheckError("Duplicate or noncanonical APK member")
            entries[name] = entry
        for required in ("AndroidManifest.xml", "classes.dex", "resources.arsc"):
            if required not in entries or entries[required].file_size == 0:
                raise CheckError(f"Missing APK entry: {required}")
        if {n[len(ASSET):] for n, e in entries.items() if n.startswith(ASSET) and not e.is_dir()} != assets.keys():
            raise CheckError("APK model asset inventory differs from staging")
        if {n for n, e in entries.items() if n.startswith("lib/") and not e.is_dir()} != {
            NATIVE + name for name in merged
        }:
            raise CheckError("Unexpected ABI or native library inventory")
        if entries[ASSET + "model.pte"].compress_type != ZIP_STORED:
            raise CheckError("Qwen model must be stored uncompressed")
        result = {}
        for name, path in sorted(assets.items()):
            expected = file_record(path)
            if name in mandatory and expected != mandatory[name]:
                raise CheckError(f"Staged model asset differs from the pin: {name}")
            actual = member_record(apk, entries[ASSET + name], expected[0])
            if actual != expected:
                raise CheckError(f"APK asset differs from staging: {name}")
            result[name] = {"bytes": actual[0], "sha256": actual[1]}
        libraries = {}
        for name, path in sorted(merged.items()):
            if "/" in name or not name.endswith(".so"):
                raise CheckError("Unexpected merged native file")
            entry = entries[NATIVE + name]
            expected = file_record(path)
            with apk.open(entry) as stream:
                header = stream.read(20)
            if (len(header) != 20 or header[:7] != b"\x7fELF\x02\x01\x01"
                    or header[16:20] != b"\x03\x00\xb7\x00"):
                raise CheckError(f"Packaged library is not a little-endian AArch64 shared ELF: {name}")
            if member_record(apk, entry, expected[0]) != expected:
                raise CheckError(f"APK native library differs from merged bytes: {name}")
            libraries[name] = {"bytes": expected[0], "sha256": expected[1]}
    return {"status": "verified_contents", "apk_bytes": apk_size, "apk_sha256": apk_hash,
            "asset_count": len(result), "model": result["model.pte"], "tokenizer": result["tokenizer.json"],
            "notices_inventory": result["runtime-notices/inventory.json"], "libraries": libraries,
            "signature_checked": False, "installed_or_executed": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apk", required=True, type=Path)
    args = parser.parse_args()
    base = ROOT / "android/app"
    try:
        # Files must come from the same product build; no old APK/lab library fallback.
        merged = safe_path(ROOT, base / "build/intermediates/merged_native_libs/debug/mergeDebugNativeLibs/out/lib/arm64-v8a")
        report = inspect(args.apk, safe_path(ROOT, base / "build/generated/localModelAssets/local-model"),
                         safe_path(ROOT, base / "src/main/jniLibs/arm64-v8a"), merged, load_model_manifest(ROOT))
    except (OSError, CheckError, BadZipFile, ValueError, KeyError) as error:
        print(json.dumps({"status": "rejected",
                          "reason": str(error) if type(error) is CheckError else "Could not read the app archive or staging"}))
        return 2
    print(json.dumps(report, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
