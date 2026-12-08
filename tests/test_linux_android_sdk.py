"""Public SDK metadata and local preflight tests; no installation or tool execution."""

import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools import linux_android_sdk as sdk


TERMS = "fixture\nnot vendor terms\n"
LOCK = {"id": "android-sdk-license",
        "sha256": hashlib.sha256(TERMS.replace("\n", "\r\n").encode()).hexdigest()}
PACKAGE = f"""<remotePackage path="build-tools;{sdk.BUILD_TOOLS}">
<revision><major>35</major><minor>0</minor><micro>0</micro></revision>
<uses-license ref="android-sdk-license"/>
<archives><archive><host-os>linux</host-os><complete><url>{sdk.ARCHIVE}</url>
<size>{sdk.BYTES}</size><checksum type="sha1">{sdk.SHA1}</checksum></complete></archive>
<archive><host-os>windows</host-os></archive></archives></remotePackage>"""
FIXTURE = f'<root><license id="android-sdk-license">{TERMS}</license>{PACKAGE}</root>'


class LinuxSdkMetadataTests(unittest.TestCase):
    def test_metadata_does_not_claim_user_authorization(self):
        for xml in (FIXTURE, FIXTURE.replace(' type="sha1"', '').replace('\n', '\r\n')):
            receipt = sdk.verify_metadata(xml.encode(), LOCK)
            self.assertEqual(receipt["archive"], sdk.ARCHIVE)
            self.assertEqual(receipt["expected_bytes"], sdk.BYTES)
            self.assertEqual(receipt["expected_sha1"], sdk.SHA1)
            self.assertEqual(receipt["license_windows_crlf_sha256"], LOCK["sha256"])
            self.assertNotIn("terms_accepted", receipt)
            self.assertNotIn("installed", receipt)

    def test_rejects_drift_wrong_host_duplicates_and_entity_markup(self):
        mutations = (
            ("linux</host-os>", "macosx</host-os>"),
            ("windows</host-os>", "linux</host-os>"),
            ("<micro>0", "<micro>1"),
            ("</revision>", "<preview>1</preview></revision>"),
            (str(sdk.BYTES), str(sdk.BYTES - 1)),
            (sdk.SHA1, "b" * 40),
            ('type="sha1"', 'type="sha256"'),
            (sdk.ARCHIVE, "https://example.invalid/" + sdk.ARCHIVE),
            ('ref="android-sdk-license"', 'ref="changed"'),
            ("not vendor terms", "changed terms"),
            ("</root>", PACKAGE + "</root>"),
            ("<root>", '<!DOCTYPE root [<!ENTITY x "x">]><root>'),
        )
        for before, after in mutations:
            with self.subTest(field=before), self.assertRaises(sdk.VerificationError):
                sdk.verify_metadata(FIXTURE.replace(before, after).encode(), LOCK)


class LinuxSdkPreflightTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.sdk = self.root / sdk.SDK_RELATIVE
        self.build_tools = self.sdk / "build-tools/35.0.0"
        self.platform = self.sdk / "platforms/android-35"
        self.write(self.build_tools / "source.properties", b"Pkg.Revision=35.0.0\n")
        self.write(self.platform / "source.properties", b"Pkg.Revision=2\nAndroidVersion.ApiLevel=35\n")
        self.jar = self.platform / "android.jar"
        self.write(self.jar, b"not a platform jar")
        for name in ("aapt2", "zipalign"):
            self.elf(self.build_tools / name, 62)
        patcher = patch.multiple(sdk, ANDROID_JAR_BYTES=self.jar.stat().st_size,
                                 ANDROID_JAR_SHA256=hashlib.sha256(self.jar.read_bytes()).hexdigest())
        patcher.start()
        self.addCleanup(patcher.stop)

    def write(self, path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def elf(self, path, machine):
        # Header fixture only, never executed.
        self.write(path, b"\x7fELF\x02\x01\x01" + bytes(11) + machine.to_bytes(2, "little"))
        path.chmod(0o755)

    def test_selects_only_managed_root_and_rejects_local_properties_override(self):
        self.assertEqual(sdk.preflight(self.root), self.sdk)
        self.write(self.root / "android/local.properties", b"sdk.dir=/wrong-sdk")
        with self.assertRaisesRegex(sdk.CheckError, r"local\.properties"):
            sdk.preflight(self.root)

    def test_rejects_partial_sdk_wrong_architecture_and_revisions(self):
        self.elf(self.build_tools / "aapt2", 183)
        with self.assertRaisesRegex(sdk.CheckError, "aapt2 ELF architecture mismatch"):
            sdk.preflight(self.root)
        self.elf(self.build_tools / "aapt2", 62)
        (self.build_tools / "zipalign").unlink()
        with self.assertRaisesRegex(sdk.CheckError, "zipalign missing"):
            sdk.preflight(self.root)
        self.elf(self.build_tools / "zipalign", 62)
        self.write(self.platform / "source.properties", b"Pkg.Revision=1\nAndroidVersion.ApiLevel=35\n")
        with self.assertRaisesRegex(sdk.CheckError, "metadata mismatch: Pkg.Revision"):
            sdk.preflight(self.root)
        self.write(self.platform / "source.properties", b"Pkg.Revision=2\nAndroidVersion.ApiLevel=35\n")
        self.write(self.build_tools / "source.properties", b"Pkg.Revision=35.0.0\nPkg.Revision=35.0.0\n")
        with self.assertRaisesRegex(sdk.CheckError, "metadata mismatch: Pkg.Revision"):
            sdk.preflight(self.root)

    def test_same_size_platform_substitution_is_rejected(self):
        self.jar.write_bytes(b"x" * self.jar.stat().st_size)
        with self.assertRaisesRegex(sdk.CheckError, "android.jar hash mismatch"):
            sdk.preflight(self.root)

    @unittest.skipUnless(sys.platform == "linux", "Tests the Linux Bash build route")
    def test_shell_can_stage_the_api26_library_separately_and_disables_gradle_sdk_auto_install(self):
        build = self.root / "tools/build-android.sh"
        build.parent.mkdir()
        shutil.copyfile(Path(__file__).resolve().parents[1] / "tools/build-android.sh", build)
        ndk = self.root / sdk.NDK_RELATIVE
        ndk.mkdir(parents=True)
        for filename, body in (
            ("bin/cargo-ndk", "#!/bin/sh\nexit 0\n"),
            ("bin/cargo", "#!/bin/sh\nif [ \"$2\" = --version ]; then echo cargo-ndk 3.5.4; "
                          "else printf '%s\\n' \"$@\" > \"$CARGO_TRACE\"; fi\n"),
            ("android/gradlew", "#!/bin/sh\nprintf '%s\\n' \"$@\" > \"$TRACE\"\n"),
        ):
            target = self.root / filename
            self.write(target, body.encode())
            target.chmod(0o755)
        trace = self.root / "gradle-argv.txt"
        cargo_trace = self.root / "cargo-argv.txt"
        env = {**os.environ, "PATH": f"{self.root / 'bin'}:{os.environ['PATH']}",
               "ANDROID_NDK_HOME": str(ndk), "TRACE": str(trace), "CARGO_TRACE": str(cargo_trace)}
        args = ["bash", str(build)]
        subprocess.run(args, check=True, timeout=10, env=env)
        self.assertEqual(trace.read_text().splitlines(),
                         ["--no-daemon", "-Pandroid.builder.sdkDownload=false", ":app:assembleDebug"])
        expected = ["ndk", "-t", "arm64-v8a", "--platform", "26", "-o",
                    "android/app/src/main/jniLibs", "build", "--release", "--locked",
                    "--lib", "-p", "p2p-android-bridge"]
        self.assertEqual(cargo_trace.read_text().splitlines(), expected)
        trace.unlink()
        (self.root / "android/gradlew").unlink()
        subprocess.run(args + ["--native-only"], check=True, timeout=10, env=env)
        self.assertEqual(cargo_trace.read_text().splitlines(), expected)
        self.assertFalse(trace.exists())
        self.assertEqual(subprocess.run(args + ["--unknown"], capture_output=True,
                                        timeout=10, env=env).returncode, 2)
