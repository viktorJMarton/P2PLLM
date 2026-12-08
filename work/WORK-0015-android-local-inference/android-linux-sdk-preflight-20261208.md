# Linux APK packaging prerequisites (2026-12-08)

WORK-0015, run `goal-android-linux-sdk-preflight-20261208`, source parent
`d4c355f0d2865c45ae3d114ed100d3ac171401af`.

The [G112 run](android-linux-wrapper-20261208.md) staged the actual Android JNI
and pinned Qwen payload. This run adds a Linux x86-64 SDK preflight before
that expensive staging. Missing or inconsistent inputs stop the normal
`python3 tools/build_android.py` entry point before CMake, Rust or Gradle.
The wrapper uses the pinned local SDK root for both SDK environment
variables, rejects an Android `local.properties` override for this managed
route, and uses the same pinned NDK for Rust and JNI. The Windows wrapper
route is unchanged. The Bash packaging path passes
`-Pandroid.builder.sdkDownload=false` to Gradle; see the
[official SDK setup guidance](https://developer.android.com/studio/intro/update#download-with-gradle).
This controls SDK package installation, not general Gradle dependency resolution.

## Observed package metadata

AGP 8.9 requires Build Tools 35.0.0, according to its
[compatibility table](https://developer.android.com/build/releases/agp-8-9-0-release-notes#compatibility).
The read-only checker accepted two bounded vendor metadata responses,
[`repository2-1.xml`](https://dl.google.com/android/repository/repository2-1.xml)
and [`repository2-3.xml`](https://dl.google.com/android/repository/repository2-3.xml).
Both contain exactly the expected stable Linux Build Tools record:

- Package `build-tools;35.0.0`, archive `build-tools_r35_linux.zip`,
  **61,958,799 bytes**, vendor SHA-1
  `2cfaa0bbb2336e9ec18ed3ecea84fa2e2af607bc`.
- License `android-sdk-license`, LF SHA-256
  `1f8729233617b193fd619213792ae16a41b95d2bbbf525dfe66998252ba68b16`;
  exact Windows-newline form SHA-256
  `00eceefbf21af958ba76722fdf3330143d7176e4626f341c3d8925a6e40726ea`,
  matching the existing license lock. These hashes are for the terms, not
  the Linux archive. The Linux archive was not downloaded, approved,
  installed or executed by this check. A shared license text does not
  extend the approval for the Windows archive or Linux NDK.

The already approved, host-independent Platform 35 revision 2 archive
`platform-35_r02.zip` was retrieved over HTTPS. Its 64,273,788 bytes,
locked SHA-1 and locked SHA-256 all matched. It contains a single
`android-35/source.properties` with `Pkg.Revision=2` and
`AndroidVersion.ApiLevel=35`. Its `android.jar` entry has 27,092,450 bytes
and SHA-256 `4566663c3876e022b4fa4ced8c8697c4ab1688267f090114fd92d027b32e619b`.
The SDK preflight checks those on-disk Platform 35 fields and JAR, and
checks the 35.0.0 Build Tools revision and x86-64 ELF headers for `aapt2`
and `zipalign`. This is a prerequisite check, not a complete audit of the
installed SDK and not a substitute for verified package provisioning.

```sh
python3 tools/linux_android_sdk.py --metadata /path/to/repository2-1.xml
python3 -m unittest discover -s tests -p test_linux_android_sdk.py -v
python3 tools/build_android.py
```

With the real Linux Build Tools absent, the third command returned exit 2
with the specific missing-package error before creating a JNI build report.
Fixture tests verified the positive layout and rejected mismatched metadata,
a wrong tool architecture, an altered platform JAR and local SDK override.
A shell fixture separately verified the exact Gradle arguments without
running Gradle. No APK, model load, phone run, LAN result or release review.

Next: if the owner extends authorization to the exact Linux archive under
the verified terms, verify the downloaded bytes before extracting and
continue the pinned Rust/Gradle debug build. Otherwise continue work on
independent model and interop gates without provisioning that archive.
