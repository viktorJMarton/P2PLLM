# Separate signed Android lab APK pair

Run `goal-android-split-apk-pair-20261206` on parent
`026497d55156559ab0fa4f758fb51b16e93fcd6e`. Built two local test-only,
zero-permission APKs: `org.p2pai.splitlab` with the fixed ARM64 JNI and
four fixture files, and `org.p2pai.splitlab.test` with the separate
instrumentation class targeting the former. Production source and
manifest are unchanged. The pair is not an Android release.

## Reproduce

Use the exact API 35 platform archive and the D8 and apksigner Java
jars from the already approved Build Tools 35.0.0 Windows archive;
the three JARs were used from Linux without Windows executables. The
Linux AAPT2 executable came from Google's public Maven artifact
[`8.9.0-12782657`](https://dl.google.com/dl/android/maven2/com/android/tools/build/aapt2/8.9.0-12782657/aapt2-8.9.0-12782657-linux.jar),
matching the repository's existing AGP version. The vendor-published
archive SHA-1 was checked; the build tool pins the executable by SHA-256.
No new terms accepted, no app account or paid testing provisioned.

Build the JNI library from the [pinned recipe](android-split-jni-lab-20261206.md).
Its rebuilt digest matched the previous ARM64 artifact exactly. Run:

    python tools/build_split_android_apks.py TOOL_DIR FIXTURE_DIR PINNED_JNI_SO NEW_OUTPUT_DIR

The tool folder contains `aapt2`, `android.jar`, `d8.jar` and
`apksigner.jar`. Use a Java runtime with the JDK compiler module and
`keytool`. Packaging checks input digests before running local tools,
verifies both v2 signatures share an ephemeral development certificate,
and allowlists exactly the contents of each APK. Different certificates
and resulting APK hashes are expected across builds. The synthetic JNI
bytes and fixture payloads are pinned, not rewritten. The signing key
is discarded; do not use new builds to update an earlier installed
copy under a different certificate without first removing that lab app.

## Observed and gate

Both APKs were signed and signatures verified offline. Package IDs,
instrumentation target, no requested permissions, rules for backups,
API bounds, exact entries and assets matched their contracts. The
[first conservative layout check](../../tools/build_split_android_apks.py)
initially refused AAPT2's generated resource table; the fixed allowlist
includes only that expected metadata, not unspecified extra content.
See the [build receipt](android-split-apk-pair-20261206.json).

No install, device, Firebase upload/run, app-private restart or
rollback was attempted. On an authorized handset, install this pair
separately as test packages and require the exact eight-case result.
A cloud device service such as Firebase still needs authorized project
access, supported device and runner/result compatibility checks.
