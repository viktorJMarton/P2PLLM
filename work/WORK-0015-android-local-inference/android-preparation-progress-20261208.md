# Android local model preparation progress (2026-12-08)

WORK-0015, G126, work-in-progress branch. Source inspection found that the
model cache hash, asset copy, and staged hash could each report from the same
base percentage. This could make "preparing" go backwards or report 100%
before the tokenizer was verified.

The Android controller now uses the production `LocalModelPreparation.kt`
file routine and its worker-local counter. Model and tokenizer reserve 96 and 3
points respectively; warm cache hash, copy, and staged readback have separate
slots inside each band. A valid warm cache completes the asset without a copy.
A corrupted same-size cache consumes the first slot and continues into repair.
Each integer point is posted at most once; queued percentages do not override
cancellation. Progress describes work, not trusted bytes or remaining time.
After both assets are ready, the controller can enter RUNNING; this is not
completion of inference.

The asset size and SHA-256 remain pinned. Cancellation, on-disk readback,
fsync, partial-file cleanup, and same-directory rename remain in place.
No native call or asset format changed. Only disposable test files were used;
this does not exercise an owner's APK/data or Android UI scheduling.

## Verification

Pinned Kotlin 2.0.21 and Temurin 17: both host checks exited 0.
Python regression suite: 425 total, 421 passed and 4 skipped.
Real app source compiled using Gradle 8.11.1 and AGP 8.9.0 with the verified
Linux SDK 35 / Build Tools 35.0.0, Temurin 17, and the 687+574 exact pinned
Maven files from G115–G116. Offline `:app:compileDebugKotlin` and
`:app:compileDebugJavaWithJavac` passed (all 17 actions executed, 88 seconds).
Platform-tools were absent and not downloaded; they were not required for
the observed compile.

Run the exact Android-independent production Kotlin with
`bash tools/check_local_inference_prompt_host.sh PINNED_MAVEN JAVA_HOME`.
The harness checks cold copy/readback, valid warm cache without opening
the bundled asset, repair of a bad same-size cache, truncated/overlong/
wrong-digest copies, cancellation during copy and verification, and
monotonic progress in both real-size bands over synthetic byte counts.

No new APK, phone run, latency/quality result, LAN, privacy or release
approval follows from this work. Independent latest-commit review remains open.
