# Separate Android synthetic instrumentation

This is source for a **test-only APK with its own package**
(`org.p2pai.splitlab`), not an Android application module or a release.
No Android permissions, network, user prompts or model files are required.
The manifest instruments its own installed package. The harness stages
only four bounded fixture files to a fresh directory inside its app cache.
The [native lab](../../../work/WORK-0006-private-shared-learning/android-split-jni-lab-20261206.md)
validates exact bytes, executes three fixed vectors per valid load, and
rejects the other paths before parsing. It returns statuses only. The
instrumentation removes its own staged files and returns a count.

## Build inputs and next authorized handset run

Use an already authorized Android 35 SDK/Build Tools installation; do
not accept new terms silently. With the API 35 `android.jar` as the boot
classpath, compile both Java sources (the lab's existing `NativeFixture`
and this directory's `FixtureInstrumentation`) for Java 8 bytecode.
Use API 26 as the minimum for the DEX and package. Bundle only:

- This test-only manifest and those two classes in `classes.dex`.
- The existing ARM64 `libp2p_split_jni_lab.so` in
  `lib/arm64-v8a/`, built and verified using the isolated NDK recipe.
- `toy.pte`, `adapter-a.ptd`, `adapter-b.ptd`, `corrupt.ptd` under
  `assets/`, with the exact pins in `tools/check_android_split_device.py`.
  Do not include an adapter named `missing.ptd`.

Align and sign with a development key on that approved build machine.
Do not use the release key. Inspect the built APK for manifest package,
test-only flag, zero requested permissions, arm64 library and exact
fixture digests before touching the device.

On an explicitly authorized ARM64 API 26+ device, install the separate
test package with `adb -s SERIAL install -t FILE.apk`, then use
`adb -s SERIAL shell am instrument -w org.p2pai.splitlab/.FixtureInstrumentation`.
Require `status=verified`, `passed_cases=8` and instrumentation result OK
(`INSTRUMENTATION_CODE: -1`); the shell process exit alone is not proof.
Record device, APK hash and instrumentation result. Remove this separate
test app when finished. Do not select or uninstall the production app.
There is no app process restart, activation or rollback in this test.

## Observed compile checkpoint

The exact owner-approved `platform-35_r02.zip` matched the SHA-256 in
`config/development-windows.json`. Its cross-platform `android.jar`
(SHA-256 `4566663c3876e022b4fa4ced8c8697c4ab1688267f090114fd92d027b32e619b`)
compiled both Java classes on Linux, using
`-source 8 -target 8 -bootclasspath android.jar`; both outputs had class
major version 52. Static checks matched the self-targeted, test-only,
no-permissions manifest, the same eight-case order as the shell probe,
and exact sizes and SHA-256 pins of the four staged inputs.
No new license was accepted. No compatible approved APK build tools
or authorized handset were attached. No APK, DEX, installation, Android
library load, instrumentation invocation, or real app rollback was observed.

## Split APK option

For separate target and instrumentation packages, see the
[verified local APK build](../../../work/WORK-0006-private-shared-learning/android-split-apk-pair-20261206.md).
On an authorized handset only, use `adb -s SERIAL install -t` for the
two APKs, then run
`adb -s SERIAL shell am instrument -w org.p2pai.splitlab.test/org.p2pai.splitlab.FixtureInstrumentation`.
Do not use the single-APK component name for the split pair. Require the
same verified eight-case result and remove only the two lab packages.

## Named case reporting

Build a fresh pair from this revision to get `syntheticSplitFixture`, one
instrumentation case wrapping the same eight assertions. Require an
`INSTRUMENTATION_STATUS_CODE: 1` start followed by a matching code 0
completion with the advertised class and test name, then the original
final `status=verified`, `passed_cases=8` and `INSTRUMENTATION_CODE: -1`.
A result code alone, cached output, or a parser reporting zero tests is
not success. The mismatch branch emits case code -2; staging, linkage
and cleanup errors emit case code -1 even when eight assertions ran.

The custom instrumentation is **not** AndroidJUnitRunner. See the
[host-only reporting evidence](../../../work/WORK-0006-private-shared-learning/android-split-instrumentation-report-20261206.md)
before choosing a hosted execution environment.

## Verify one raw device report

On the specifically authorized device, after installing and recording
the exact pair, capture stdout of only one invocation:

    adb -s SERIAL shell am instrument -w -r org.p2pai.splitlab.test/org.p2pai.splitlab.FixtureInstrumentation > splitlab.raw.txt
    python tools/check_split_instrumentation_report.py splitlab.raw.txt

Keep the command exit, device identity (model/ABI/API), and installed APK
digests in a separate run receipt. A checker pass means the file contains
the exact ordered marker bundles. It does not authenticate the device,
APK, data provenance, service parser, or represent a production app test.
No unrecognized output is accepted; inspect unexpected device output
locally, without publishing private raw logs.
