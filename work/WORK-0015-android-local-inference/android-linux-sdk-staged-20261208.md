# Approved Linux Android packaging SDK staged (2026-12-08)

WORK-0015, run `goal-android-linux-sdk-staged-20261208`, source parent
`7b4db58d5b95dc3ab38c2c0ed0734ace920cd616`.

The owner approved only Google's Linux Build Tools 35.0.0 ZIP under the
[verified terms](android-linux-sdk-preflight-20261208.md). The existing
approval for the exact cross-host Platform 35 revision 2 ZIP covers the
second input. No command-line tools, platform-tools, emulator or SDK
license file was created or installed. The NDK approval remains separate.

| Package | Archive bytes | Vendor SHA-1 | SHA-256 |
| --- | ---: | --- | --- |
| Linux Build Tools 35.0.0 | 61958799 | `2cfaa0bbb2336e9ec18ed3ecea84fa2e2af607bc` | `bd3a4966912eb8b30ed0d00b0cda6b6543b949d5ffe00bea54c04c81e1561d88` |
| Platform 35 revision 2 | 64273788 | `0bb560a90a7a2cbd0dd8348224d518b638fe7949` | `0988cacad01b38a18a47bac14a0695f246bc76c1b06c0eeb8eb0dc825ab0c8e0` |

Both bytesets were obtained from the official Google repository over HTTPS
and matched the exact sizes and SHA-1 pins before extraction. The Build
Tools SHA-256 is measured on the verified download, not a separately
published Google checksum. The Platform SHA-256 matches the existing lock.
The official metadata check again matched the exact approved terms.

```sh
python3 tools/stage_linux_apk_sdk.py --metadata /verified/repository2-1.xml \
  --build-tools /verified/build-tools_r35_linux.zip \
  --platform /verified/platform-35_r02.zip
```

The installer stages only those already obtained ZIPs, verifies SHA-1 and
SHA-256 before extraction, and checks regular paths, the archive member
counts and expanded byte totals: Build Tools 168 / 153245182, Platform
11162 / 102589879. It validates both packages before publishing them into the
managed SDK directory, refuses to overwrite an existing package and does
not edit an existing NDK or write a license. The final installer and
managed SDK preflight passed in a second clean scratch prefix; an immediate
restage to the same prefix was rejected. Fixtures cover wrong digests,
sizes, duplicate names, traversal, symlinks and wrong member totals.

## Observed tool test and remaining product gates

- Actual stage passed the project SDK preflight. Executed Android AAPT2
  `2.19-11948202`, D8 `8.6.2-dev` and apksigner `0.9`.
- Used those binaries to package one synthetic Java class and an Android
  manifest/resources into an **8,615-byte SDK canary**, package
  `org.p2pai.sdkcanary`, min/API target 26/35. D8 produced `classes.dex`.
  Zipalign's verification passed. A disposable local key signed the fixture;
  apksigner verified one signer and v2/v3. The key was discarded. No fixture
  was installed or shared. The container lacks the standalone javac binary;
  the observed canary used the installed Java 21 `jdk.compiler` module with
  `-source 8 -target 8`, not the complete release JDK environment.
- The P2PLLM entry point now passed this SDK preflight and reached JNI
  setup. In this fresh turn it stopped before issuing a CMake command with
  `Full pinned Android NDK CMake toolchain missing`. Rehydrate the already
  approved exact NDK archive and the [production Qwen JNI/assets](android-linux-wrapper-20261208.md)
  before the product APK build. No new NDK permission is needed.
- This direct SDK canary did not run Gradle or prove that AGP 8.9 accepts
  the raw local `source.properties` package layout. Historical
  [AOSP legacy SDK discovery tests](https://android.googlesource.com/platform/tools/base/+/9bb80dcd51e8e953590473a469a67b3ec8f2b736/sdklib/src/test/java/com/android/sdklib/repository/legacy/LegacyLocalRepoTest.java)
  are a lead, not proof at the pinned version. Verify exact AGP/Gradle
  package discovery with SDK auto-download disabled before claiming any
  product APK. No P2PLLM APK, device run, LAN or independent release review.
