"""Build and verify two local, synthetic-only Android test APKs; no ADB or upload."""
import argparse
import hashlib
import json
import re
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.check_android_split_device import FILES, PROBE

SOURCE = ROOT / "native/executorch-split-smoke"
TEST = SOURCE / "android-instrumentation"
PACKAGE = "org.p2pai.splitlab"
LIB = "libp2p_split_jni_lab.so"
JNI_SHA256 = "79db0a2d3ce464a3a36b1b322b2426e38ee0cd523702e8e150403379c41e1e08"
TOOL_PINS = {
    "aapt2": "9fa58e0125a111756f1c26acfe75a95a4fc273513bc2588781ced7b4ee1d2081",
    "android.jar": "4566663c3876e022b4fa4ced8c8697c4ab1688267f090114fd92d027b32e619b",
    "d8.jar": "305622ad00535684534eb8f742cbf5e628a9abc09d8ea4d39d1babb95bf0cee5",
    "apksigner.jar": "00ef9948f843fe395d2440ae3ef41405b8040a6d5d46493bd1902ac0ee6deae7",
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def verified(path, digest, size=None):
    if path.is_symlink() or not path.is_file() or (size is not None and path.stat().st_size != size):
        raise ValueError(f"unapproved build input: {path.name}")
    data = path.read_bytes()
    if sha(data) != digest:
        raise ValueError(f"unapproved build input: {path.name}")
    return data


def run(*command):
    result = subprocess.run(command, check=True, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True, timeout=90)
    return result.stdout


def pack_assets(bundle, library):
    assets = {"assets/" + name: verified(bundle / name, digest, length)
              for name, (length, digest) in FILES.items() if name != PROBE}
    assets["lib/arm64-v8a/" + LIB] = verified(library, JNI_SHA256)
    return assets


def build(tool_dir, bundle, library, output):
    if output.exists():
        raise ValueError("use a new empty output path")
    tools = {name: tool_dir / name for name in TOOL_PINS}
    for name, path in tools.items():
        verified(path, TOOL_PINS[name])
    assets = pack_assets(bundle, library)
    sdk = tools["android.jar"]
    java = "java"
    with tempfile.TemporaryDirectory(prefix="p2p-split-apks-") as work:
        work = Path(work)
        classes = work / "classes"
        classes.mkdir()
        relative = Path("org/p2pai/splitlab")
        run(java, "-m", "jdk.compiler/com.sun.tools.javac.Main", "-source", "8",
            "-target", "8", "-bootclasspath", sdk, "-d", classes,
            SOURCE / "java" / relative / "NativeFixture.java",
            TEST / "java" / relative / "FixtureInstrumentation.java")
        unsigned = {}
        for role, name in (("app", "NativeFixture"), ("test", "FixtureInstrumentation")):
            dex = work / role
            dex.mkdir()
            run(java, "-cp", tools["d8.jar"], "com.android.tools.r8.D8",
                "--min-api", "26", "--lib", sdk, "--output", dex, classes / relative / (name + ".class"))
            path = unsigned[role] = work / (role + "-unsigned.apk")
            manifest = TEST / ("AndroidTargetManifest.xml" if role == "app" else "AndroidTestManifest.xml")
            run(tools["aapt2"], "link", "-I", sdk, "--manifest", manifest, "-o", path)
            # All added entries are compressed; native lib is extracted by the lab app.
            with zipfile.ZipFile(path, "a", compression=zipfile.ZIP_DEFLATED) as archive:
                archive.write(dex / "classes.dex", "classes.dex")
                if role == "app":
                    for entry, payload in assets.items():
                        archive.writestr(entry, payload)
        # Disposable lab certificate, never a production/release credential.
        key = work / "ephemeral.p12"
        run("keytool", "-genkeypair", "-noprompt", "-storetype", "PKCS12", "-keystore", key,
            "-storepass", "android", "-keypass", "android", "-alias", "splitlab",
            "-keyalg", "RSA", "-keysize", "2048", "-validity", "30",
            "-dname", "CN=P2PLLM isolated synthetic test")
        signed, docs, certificates = {}, {}, []
        for role, path in unsigned.items():
            apk = signed[role] = work / ("splitlab-" + role + ".apk")
            run(java, "-jar", tools["apksigner.jar"], "sign", "--min-sdk-version", "26",
                "--v1-signing-enabled", "false", "--v2-signing-enabled", "true",
                "--v3-signing-enabled", "false", "--v4-signing-enabled", "false",
                "--ks", key, "--ks-pass", "pass:android", "--key-pass", "pass:android", "--out", apk, path)
            result = run(java, "-jar", tools["apksigner.jar"], "verify", "--verbose", "--print-certs", apk)
            certs = [x.rsplit(" ", 1)[-1] for x in result.splitlines()
                     if "certificate SHA-256 digest:" in x]
            if len(certs) != 1:
                raise ValueError("expected one verified APK certificate")
            certificates += certs
            package = PACKAGE + (".test" if role == "test" else "")
            manifest = run(tools["aapt2"], "dump", "badging", apk)
            xml = run(tools["aapt2"], "dump", "xmltree", apk, "--file", "AndroidManifest.xml")
            if (f"package: name='{package}' " not in manifest or "uses-permission" in manifest
                    or "minSdkVersion:'26'" not in manifest or "targetSdkVersion:'35'" not in manifest
                    or not re.search(r":testOnly\(0x[0-9a-f]+\)=true", xml)
                    or not re.search(r":allowBackup\(0x[0-9a-f]+\)=false", xml)):
                raise ValueError("APK isolation contract differs")
            if role == "test":
                if not re.search(r':targetPackage\(0x[0-9a-f]+\)="org\.p2pai\.splitlab"', xml):
                    raise ValueError("APK instrumentation target differs")
            elif "E: instrumentation" in xml:
                raise ValueError("unexpected instrumentation in target APK")
            with zipfile.ZipFile(apk) as parsed:
                expected = {"AndroidManifest.xml", "resources.arsc", "classes.dex"}
                if role == "app":
                    expected.update(assets)
                if set(parsed.namelist()) != expected or len(parsed.namelist()) != len(expected):
                    raise ValueError("unexpected packaged payload")
                if role == "app":
                    for entry, payload in assets.items():
                        if parsed.read(entry) != payload:
                            raise ValueError("packaged fixture differs")
            docs[role] = {"package": package, "sha256": sha(apk.read_bytes())}
        if len(set(certificates)) != 1:
            raise ValueError("target and test APKs must have matching signing keys")
        output.mkdir()
        for role, apk in signed.items():
            (output / apk.name).write_bytes(apk.read_bytes())
        (output / "build-receipt.json").write_text(json.dumps({
            "schema_version": 1, "scope": "verified_local_build_only", "android_run": False,
            "firebase_run": False, "debug_certificate_sha256": certificates[0], "apks": docs,
        }, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("tools", "fixture", "jni", "output"):
        parser.add_argument(argument, type=Path)
    args = parser.parse_args()
    build(args.tools.resolve(), args.fixture.resolve(), args.jni.absolute(), args.output.absolute())


if __name__ == "__main__":
    main()
