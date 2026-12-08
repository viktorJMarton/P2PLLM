"""Read-only checks for the pinned Linux APK packaging prerequisites."""

import argparse
import json
from pathlib import Path
import re
import stat

try:
    from prepare_android_inference import CheckError, NDK_RELATIVE, digest, require_elf, safe_path
    from verify_linux_ndk_r27 import (
        MAX_METADATA_BYTES, VerificationError, one, parse_sdk_metadata, verify_sdk_license,
    )
except ModuleNotFoundError:
    from tools.prepare_android_inference import CheckError, NDK_RELATIVE, digest, require_elf, safe_path
    from tools.verify_linux_ndk_r27 import (
        MAX_METADATA_BYTES, VerificationError, one, parse_sdk_metadata, verify_sdk_license,
    )

ROOT = Path(__file__).resolve().parents[1]
SDK_RELATIVE = NDK_RELATIVE.parent.parent
BUILD_TOOLS = "35.0.0"
ARCHIVE = "build-tools_r35_linux.zip"
BYTES = 61_958_799
SHA1 = "2cfaa0bbb2336e9ec18ed3ecea84fa2e2af607bc"
SHA256 = "bd3a4966912eb8b30ed0d00b0cda6b6543b949d5ffe00bea54c04c81e1561d88"
ANDROID_JAR_BYTES = 27_092_450
ANDROID_JAR_SHA256 = "4566663c3876e022b4fa4ced8c8697c4ab1688267f090114fd92d027b32e619b"


def verify_metadata(raw, windows_license):
    """Match vendor metadata only; this does not verify or authorize archive bytes."""
    root = parse_sdk_metadata(raw)
    package = one(root, f"./remotePackage[@path='build-tools;{BUILD_TOOLS}']", "pinned Build Tools package")
    revision = one(package, "revision", "Build Tools revision")
    if ([one(revision, key, key).text for key in ("major", "minor", "micro")]
            != BUILD_TOOLS.split(".") or revision.findall("preview")):
        raise VerificationError("Build Tools revision mismatch")
    linux = one(package, "archives/archive[host-os='linux']", "Linux Build Tools archive")
    if one(linux, "host-os", "archive host").text != "linux":
        raise VerificationError("Build Tools host mismatch")
    complete = one(linux, "complete", "complete package record")
    checksum = one(complete, "checksum", "archive SHA-1")
    if (one(complete, "url", "archive filename").text != ARCHIVE
            or one(complete, "size", "archive size").text != str(BYTES)
            or checksum.text != SHA1 or checksum.get("type", "sha1") != "sha1"):
        raise VerificationError("Linux Build Tools archive record mismatch")
    return {"package": f"build-tools;{BUILD_TOOLS}", "host": "linux", "archive": ARCHIVE,
            "expected_bytes": BYTES, "expected_sha1": SHA1,
            **verify_sdk_license(root, package, windows_license)}


def require_properties(root, package, expected, label):
    path = safe_path(root, package / "source.properties")
    if not path.is_file() or not 0 < path.stat().st_size <= 8192:
        raise CheckError(f"Missing {label}; stage the verified local SDK package before building")
    data = path.read_text(encoding="utf-8")
    for key, wanted in expected.items():
        values = re.findall(r"^[ \t]*" + re.escape(key) + r"[ \t]*=[ \t]*(.*)$",
                            data, flags=re.MULTILINE)
        if [value.strip() for value in values] != [wanted]:
            raise CheckError(f"{label} metadata mismatch: {key}")


def preflight(root):
    """Use one local SDK; never let Android Studio properties select a second one."""
    override = safe_path(root, "android/local.properties")
    if override.exists():
        raise CheckError("Managed Linux build requires android/local.properties to be absent; use the pinned SDK root")
    sdk = safe_path(root, SDK_RELATIVE)
    check_sdk_packages(root, sdk)
    return sdk


def check_sdk_packages(root, sdk):
    """Check package layout in the installed or as-yet-unpublished SDK prefix."""
    build_tools = safe_path(root, sdk / "build-tools" / BUILD_TOOLS)
    require_properties(root, build_tools, {"Pkg.Revision": BUILD_TOOLS},
                       f"Linux Android SDK Build Tools {BUILD_TOOLS}")
    for name in ("aapt2", "zipalign"):
        require_elf(safe_path(root, build_tools / name), 62, f"SDK Build Tools {name}", executable=True)
    platform = safe_path(root, sdk / "platforms/android-35")
    require_properties(root, platform, {"Pkg.Revision": "2", "AndroidVersion.ApiLevel": "35"},
                       "Android SDK Platform 35 revision 2")
    jar = safe_path(root, platform / "android.jar")
    if (not jar.is_file() or jar.stat().st_size != ANDROID_JAR_BYTES
            or digest(jar) != ANDROID_JAR_SHA256):
        raise CheckError("Android SDK Platform 35 android.jar hash mismatch")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metadata", required=True, type=Path, help="Local Google repository XML snapshot")
    args = parser.parse_args()
    try:
        lock = json.loads((ROOT / "config/development-windows.json").read_text(encoding="utf-8"))
        if not stat.S_ISREG(args.metadata.lstat().st_mode):
            raise VerificationError("Metadata input must be a regular file")
        with args.metadata.open("rb") as stream:
            result = verify_metadata(stream.read(MAX_METADATA_BYTES + 1), lock["android_license"])
        print(json.dumps({"schema_version": 1, "status": "metadata_verified_only",
                          "authorization_checked": False, "terms_accepted": False,
                          "installed": False, **result}, sort_keys=True))
    except (OSError, KeyError, ValueError) as error:
        reason = str(error) if isinstance(error, VerificationError) else "verification_input_or_io_failed"
        print(json.dumps({"status": "rejected", "reason": reason}))
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
