# Prevent stale prompt submission after an oversized text edit

WORK-0015, G122, run `goal-android-local-prompt-limit-20261208`, source
parent `1bfb8cec263f97f19b5c9c347667001fd9650b01`.

The [quality review](../WORK-0002-model-accelerator-baseline/quality-review-20261024.md)
identified that a rejected edit used to leave the last accepted question
without feedback. The previous text remained eligible for submission.
That is an independent usability problem, not an explanation for the
reported greeting repetition.

The local AI screen now explains the rejected edit and disables its ask
button until the user edits or replaces the field with a valid-size value.
The controller checks the same submission state before starting any
worker request. The input stays bounded at 1024 UTF-8 bytes; oversize
text is not retained and there is no truncation or hidden submission.
Blank edited text cannot be submitted. Existing native validation,
controls for reserved tokens, worker lifecycle, model, and offline
scope are unchanged.

The independent host check compiles the actual pure Kotlin production
prompt state and verifies exactly-at-limit ASCII, Hungarian multibyte
text and four-byte emoji; one unit above each limit is rejected.
It also checks retained previous text plus disabled submit, recovery
after an edit or clear, and rejection of edits during preparation/generation.

```sh
bash tools/check_local_inference_prompt_host.sh "$VERIFIED_MAVEN_SNAPSHOT" "$PINNED_JAVA_HOME"
```

The snapshot comes from the existing package and compiler dependency
receipts; see the [offline Gradle preparation](android-linux-maven-restore-20261208.md).
No device observations were made. The already delivered December APK
predates this change; no replacement APK was installed or delivered.

For the next authorized build that contains this change, type a short
synthetic prompt, attempt to paste 513 copies of `ő`, verify the visible
warning and disabled ask button, then replace the text and verify submit
is available. Do not expect this behavior from the previous APK.

## Observed verification

The pinned Kotlin 2.0.21/Temurin 17 host check exited 0 with
`local_inference_prompt_host_check_passed`. The real Android debug
`:app:compileDebugKotlin :app:compileDebugJavaWithJavac` invocation
also exited 0 under Gradle 8.11.1, AGP 8.9.0, Kotlin 2.0.21, the
approved Linux Build Tools 35.0.0, Platform 35 r02 and the file-only
verified Maven snapshot. Gradle ran offline with SDK auto-download
disabled, 17 tasks executed in 53 s. No application APK was assembled,
and no Android runtime or UI interaction was verified.
