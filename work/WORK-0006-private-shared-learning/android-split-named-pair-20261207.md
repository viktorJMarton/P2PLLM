# Named Android synthetic result: raw parser and APK pair

Run `goal-android-split-raw-check-20261207` on parent
`904eb7df77b48e41d9f0a187afa9186f066920b1`. Follows the scoped
G57-Q1 evidence gate and extends the [named reporting build](android-split-instrumentation-report-20261206.md).

The host checker accepts only one named start, the matching named success,
then exactly `status=verified`, `passed_cases=8` and final code -1.
Duplicate keys/runs, missing status, a fixture or cleanup error,
oversized and unexpected output never pass. Raw stdout is modeled on the
[AOSP raw instrumentation reporter](https://android.googlesource.com/platform/frameworks/base/+/a966d584f168/cmds/am/src/com/android/commands/am/Instrument.java).
The JSON deliberately makes no provenance claim. Record the separate
trusted invocation, device identity, signed APKs and cleanup. An output
file is not independently authenticated and no result is inferred from
an ADB or hosted job exit alone.

## Local verification

Five parser tests and four JVM wrapper tests passed. The JVM test directly
feeds the actual Java wrapper's emitted callback bundles, formatted by a
host stub, into the parser; eight assertions followed by cleanup failure
are rejected. This exercises the cross-language contract, not ART, JNI
execution or Firebase's parser.

## Refreshed signed test pair

Rebuilt the isolated ExecuTorch JNI with the pinned API-26 ARM64 recipe
and confirmed byte identity with the prior lab ELF. Verified both
existing SDK archive digests and used the pinned AAPT2/D8/apksigner.
Ran the [local packaging command](android-split-apk-pair-20261206.md)
on the exact fixture and ELF: exit 0. Both v2 signatures verify with
one disposable certificate. Both APKs remain test-only and request
no permissions. AAPT2 showed the exact named runner and target;
the test APK contains the identical DEX from iteration 56. Exact APK
and DEX hashes are in the [build receipt](android-split-named-pair-20261207.json).

Only local files were staged for the eventual authorized run. No APK
installation, Android or Firebase execution, release, network peer or
independent review occurred. An approved physical target and separate
Android–Linux interop still need separate receipts.
