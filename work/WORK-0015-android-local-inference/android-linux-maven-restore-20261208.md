# Rehydrate the pinned Linux Android Maven inputs

WORK-0015, run `goal-android-linux-maven-restore-20261208`, source parent
`c3b54dd2c73d6db88959d032bff83c4a3740742e`.

The [G115 canary](android-linux-gradle-offline-20261208.md) established
offline Gradle/AGP packaging with an explicit local Maven repository.
Its file inventory now has a repeatable restore entry point:

```sh
python3 tools/restore_android_maven.py \
  --receipt work/WORK-0015-android-local-inference/android-linux-gradle-canary-maven-20261208.json \
  --output /absolute/staged-maven --jobs 24
```

This separate network-enabled restore accepts only the dated receipt schema
and known public Maven origins. Files must have canonical Maven paths,
bounded exact sizes and SHA-256 values. A download is staged in a temporary
file and published only after those checks; existing files are revalidated
and a mismatch is never overwritten. The receipt is input provenance, not
a license decision or endorsement of arbitrary local artifacts. Run Gradle
with the explicit offline init script after a verified restore, not in this
step.

The real G115 receipt restored all **687 files** in a fresh local Maven
directory with no failures. A second invocation rehashed and reused all
687 without downloads. Fixture tests cover wrong paths and origins,
duplicate rows, linked directories, incomplete downloads and corrupted
cached files. No SDK package or license acceptance was added.

## Actual P2PLLM debug compilation

The real repository, with its Android source and Gradle lockfile unchanged,
resolved the pinned Kotlin Android and Compose plugins (2.0.21), linked its
debug resources, and ran `:app:compileDebugKotlin` offline using the
explicit local Maven repository. The task compiled the app Kotlin sources
and UniFFI binding and produced 152 class files, including
`MainActivity.class` and `LocalInferenceNative.class`. The real
`:app:compileDebugJavaWithJavac` also passed and emitted the generated
`BuildConfig.class`.

The app requires the AAR variant of JNA 5.13.0, not just its default JAR.
The fixed input set also includes the locked Kotlin build-tools/Compose
compiler artifacts. No Gradle lock or SDK package revisions changed.

The [product compile supplement](android-linux-gradle-product-compile-maven-20261208.json)
requires the original G115 receipt first (base SHA-256
`e2ccfbcaeb887a32bf7188f836dfe7f02c66e63e877efb856595e30cca89ce2c`).
It adds 574 files (127543758 bytes) to the same Maven directory, for
1261 files in the tested copy. Run the same restore command with the
supplement as `--receipt` and the same output. Artifact hashes were measured
on staged bytes from the listed public Maven origins. This is a staged
compilation snapshot, not an exhaustive dependency or license review.

With the explicit local Maven init script, the real build command is
`gradle --offline -Pandroid.builder.sdkDownload=false -Pkotlin.compiler.execution.strategy=in-process -p android :app:compileDebugKotlin :app:compileDebugJavaWithJavac`
with `JAVA_HOME`, managed `ANDROID_HOME` and `ANDROID_SDK_ROOT`,
`-I "$PWD/tools/android-offline-maven.init.gradle"` and
`-Dp2p.android.mavenRepo=/absolute/staged-maven` set as in G115.

A second build of the exact source exported into a separate directory,
using an empty Gradle cache and only the recorded base plus supplement,
ran both compile tasks successfully. It produced 153 class files (152
Kotlin, one generated Java); 153/153 class paths had identical bytes
to the first build. Replay class-path/SHA-256 inventory digest:
`2e193a800c8ad3c88ea58c5ab70cb4b28bfffa93d74bc2a583f03371da0fee02`. This is a same-host compile replay, not an APK or cross-device
reproducibility claim.

The actual `:app:verifyLocalInferencePayload` correctly failed with
`Missing or invalid bundled model.pte` before packaging. The Kotlin and Java
results do not prove a P2PLLM APK or device execution. Rehydrate the approved
NDK, rebuilt JNI, model payload and Rust bridge, then run the real packaging
and verify the APK. No product APK, on-device, LAN, privacy or release result
is claimed.
