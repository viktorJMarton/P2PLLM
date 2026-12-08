# Linux Android debug product assembly

WORK-0015, run `goal-android-linux-debug-product-20261208`, source parent
`e855b74a7bbad6535a3535554eeef62f6c3afc17`.

The [G116 result](android-linux-maven-restore-20261208.md) compiled the
actual Android Kotlin and generated Java twice from the tracked source.
This iteration separates the native preparation and Gradle packaging
phases to fit the temporary workspace and verifies packaged bytes instead
of relying on Gradle exit status alone.

## Native and packaging routes

- The previously approved official Linux NDK r27 is rehydrated after the
  archive verifier succeeds. The existing pinned CMake/ExecuTorch static
  build and JNI wrapper prepare the actual C++ runtime, exact Qwen
  model and tokenizer, and source notices. The archived APK is a source
  of pinned model bytes only, never a source of JNI or app code.
- The Linux wrapper `tools/build-android.sh --native-only` invokes pinned
  [cargo-ndk 3.5.4](https://docs.rs/crate/cargo-ndk/3.5.4) for Android
  arm64-v8a/API 26 using the same NDK, locked Cargo dependencies and
  `--lib`. It stages the Rust library, not the bindgen binary. The
  normal wrapper still assembles debug with automatic Android SDK
  downloads disabled.
- In an isolated checkout, preserve the staged APK inputs and native
  evidence before reclaiming this run's regenerable build trees. In
  particular the ExecuTorch install needs its installed
  `lib/objects-Release/` files until after the JNI link. Do not remove
  a user's SDK, NDK, caches, or tracked work. The separate debug Gradle
  phase tests the exact real app with verified prebuilts, the approved SDK
  Build Tools/Platform, no NDK in that temporary SDK, and Maven snapshots
  restored with the G116 verifier.
- Gradle runs offline, with SDK downloads disabled, against the same
  tracked app sources and Gradle locks. AOSP's
  [strip task source](https://android.googlesource.com/platform/tools/base/+/studio-master-dev/build-system/gradle-core/src/main/java/com/android/build/gradle/internal/tasks/StripDebugSymbolsTask.kt)
  describes an unchanged-copy branch when no strip tool is available,
  but that source branch alone is not proof of pinned AGP 8.9 behavior.

```sh
gradle --no-daemon --offline --no-build-cache \
  -Pandroid.builder.sdkDownload=false -Pkotlin.compiler.execution.strategy=in-process \
  -I "$PWD/tools/android-offline-maven.init.gradle" -Dp2p.android.mavenRepo=/absolute/staged-maven \
  -p android :app:assembleDebug

python3 tools/inspect_android_debug_apk.py \
  --apk android/app/build/outputs/apk/debug/app-debug.apk
```

The Python check compares the actual ZIP members against the verified
model pin, staging and merged native-library bytes. It rejects duplicate
members, compressed PTE, another ABI, inconsistent arm64 ELF or changed
native libraries. This is separate from checking the debug signature
with `apksigner`, alignment with `zipalign`, and the Android manifest
with `aapt2`. None of those checks installs the app or runs the model.

## Observed native staging

Actual CMake/JNI wrapper passed on the verified NDK and preserved all
installed paths during intermediate object cleanup. Staged PTE
(468633472 bytes) and tokenizer (11422654 bytes) match the active model
manifest. Staged notice inventory SHA-256:
`3d97e5aa822512054982383cb5ec6d70aecce85429d6c6d66c479df0338e2ed6`
(18 components). No native object from the archived APK was reused.

The real Rust library built offline with Rust 1.88.0 and cargo-ndk 3.5.4.
The ELF note identifies Android API 26 and NDK r27; the UniFFI contract
version symbol is exported. Its observed system dependencies are
`libdl.so`, `libm.so` and `libc.so`. The two-phase wrapper explicitly
uses the pinned toolchain instead of implicitly provisioning optional
lint components.

| Prepared native library | SHA-256 |
| --- | --- |
| `libp2p_inference.so` | `8b8993785e5646ff29f52a7f9e39bc2a1ec85e16dca39721b22571da38395900` |
| `libc++_shared.so` | `46b51d661454b9cfaf42c1dc90893b5ad601b7a7ffc2e09d44bb3cc9d20e7ae2` |
| `libp2p_android_bridge.so` | `619d9c26f498c4f6761f02e9ebe81e7a7d98d67353a3ae8f426349ede1d328f5` |

Use the absolute init script path when also passing `-p android`: Gradle
resolved the unqualified path from the Android project directory and
stopped before the build. The quoted path above selects the exact
project-owned script.

Both prior Maven snapshots restored successfully. Packaging has an
additional runtime dependency need beyond compilation: the initial
`checkDebugDuplicateClasses` had pinned metadata but was missing four JAR
bodies. Retrieved the same pinned versions from Google Maven or Maven
Central, checked the publisher SHA-1 sidecars and recorded measured
SHA-256s in the
[packaging supplement](android-linux-gradle-debug-package-maven-20261208.json).
Restore it into the same Maven directory after G115/G116. No source
dependency version or Gradle lock changed.

## Observed actual debug APK

`:app:assembleDebug` succeeded (38 actionable tasks) after the four missing
runtime JARs were restored, with no NDK in the packaging SDK. In this exact
run AGP 8.9.0 ran `:app:stripDebugDebugSymbols`, reported that the ABI strip
tool was absent, and passed the libraries through. The final package
contains only arm64-v8a native members. Their bytes equal the merged inputs:
the three product/staged libraries also match the native hashes above.
The other two members independently match the exact arm64 bytes in
JNA 5.13.0 and AndroidX graphics-path 1.0.1 AARs. The APK contains the
uncompressed, exact pinned Qwen PTE, tokenizer, Qwen license and runtime
notices (50 model/notice files total). No altered or lab-only JNI library
was used.

The actual APK is **501491449 bytes**, SHA-256
`10f0ef9217b5386e8c682ce19447fc90ca4422c9f245afeebd7de20d010e3dbf`.
The [artifact receipt](android-linux-debug-product-receipt-20261208.json)
records the packaged bytes. The SDK verifier separately confirmed
`org.p2pai.app` version 0.3.0/code 3, min API 26, target API 35,
debuggable arm64-v8a, and no INTERNET permission in the packaged manifest.
`apksigner` verified one Android Debug signer using v2; `zipalign -c 4`
passed. The SDK license and platform-tools paths are still absent. The
artifact is an Android local inference/debug build, not a Play release
or a validated P2P connection.

The APK was not installed or executed. No measured model quality,
physical LAN, privacy profile, independent security review, or release
readiness is established by this packaging result.
