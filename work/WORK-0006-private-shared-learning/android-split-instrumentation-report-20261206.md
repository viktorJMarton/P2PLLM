# Named result for the synthetic Android APK pair

Run `goal-android-split-report-20261206` on parent
`afbadde28532cdee4e17a15f4d6333c842c1f287`. This is the next
bounded step from the G54-Q1 Research answer. The previous build receipt
still applies only to its old APK bytes.

FixtureInstrumentation now reports one named case surrounding the same
eight assertions. The start/complete messages carry the same class,
case name, current index and total. Fixture mismatches and wrapper
exceptions use distinct negative case statuses. Completion is sent
after the cleanup block, so `passed_cases=8` plus failed cleanup
cannot be misread as successful. The final Activity result code is a
different channel from the case status. No permissions, Gradle runtime
dependency, production package or fixture bytes changed.

The format is based on the [AOSP instrumentation runner statuses](https://android.googlesource.com/platform/frameworks/base/+/18123e4e1692d7074f9035b3a2ef78b158b681ea/test-runner/src/android/test/InstrumentationTestRunner.java).
[Firebase troubleshooting](https://firebase.google.com/docs/test-lab/troubleshooting?platform=android)
describes missing test markers as a parsing failure and usually expects
AndroidJUnitRunner. The wrapper is not AndroidJUnitRunner and advertised
compatibility with the Android shell stream does not establish Firebase
logcat parsing or orchestrator support. On an approved hosted run, retain
the service-recognized case result and the exact raw case/count/final
result, not just the overall job exit. If Firebase reports no tests,
verify the parser/run configuration or use a genuine supported runner;
do not infer a JNI defect or a passing test.

## Observed locally

- `python -m unittest discover -s tests -p test_android_split_instrumentation_report.py -v`,
  exit 0. Three JVM test methods exercised the actual Java wrapper with
  stubs for Android and JNI: success with empty cache; fixture mismatch;
  native linkage failure; and cleanup failure after all eight assertions.
  The latter preserved the unowned test marker and emitted no success.
- Compiled both real Java classes against the API 35 `android.jar`
  pinned by `tools/build_split_android_apks.py` with OpenJDK
  21.0.13.1 on Linux. Used `-source 8 -target 8 -bootclasspath android.jar`.
  Verified the SHA-256 of both previously approved SDK archives and
  the two consumed SDK JARs before using them. No new terms accepted.
  The host JDK lacked `--release 8` symbol files; the explicit target
  and boot classpath are the existing build recipe.
- With the pinned `d8.jar`, ran
  `com.android.tools.r8.D8 --min-api 26 --lib android.jar --output dex FixtureInstrumentation.class`.
  Two outputs agreed byte-for-byte, DEX 038, SHA-256
  `6a736f69c13f83221207a5a0617049f8dc0e208fa5b8bf9c0422210a855801c2`.
  This was a build result, not a package install or native runtime check.

No new signed pair was produced, no physical or virtual Android device
was run, and no APK was uploaded. Actual loader/marker/hosted parser
behavior and independent exact-revision review remain open.
