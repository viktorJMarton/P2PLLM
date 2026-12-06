# Isolated Android-target JNI fixture bridge

WORK-0006, run `goal-android-toy-jni-20261206`, parent
`bde2aa232f56047a2e0b13838b93209750325d2f`. This is a build checkpoint,
not an app, handset, Qwen or privacy result.

## Boundary

The [pinned generic Module](https://github.com/pytorch/executorch/blob/3b60683923245cf472b7323426920e15623ba361/extension/module/module.h#L94-L111)
has a two-path constructor. The [pinned text runner](https://github.com/pytorch/executorch/blob/3b60683923245cf472b7323426920e15623ba361/examples/models/llama/runner/runner.h#L27-L41)
is different: it needs a model and tokenizer and can accept external
data files. The app's current [native adapter](../../native/executorch-adapter/inference.cpp)
still passes an empty data-file vector. Nothing changes in the app, its
existing JNI, Gradle, APK inputs or model assets.

The [separate probe](../../native/executorch-split-smoke) defaults to
no lab library. Its opt-in Android target links the same fixed toy probe
used by the CLI and exposes one JNI entry. It takes an absolute staging
root and numeric arm/scenario, not an arbitrary model filename. It checks
bounded arguments and serializes native lab calls. A wrong or altered
fixture never reaches the model parser: the paths loaded by Module are
fresh copies of compiled-in expected bytes after the staged files match
exactly. This caller is not currently wired to app-private storage.
Capabilities are limited to the public synthetic graph and two PTDs.
The probe returns 0 for an exact match, 2 for invalid arguments, 3 for
pre-load fixture rejection, 4 for staging failure, 5 for runtime/load or
output-type failure, and 6 for an incorrect output value. It never silently
tries another adapter.

## Reproduce

Follow the pins and fixture preparation in
[the standalone probe](android-split-native-smoke-20261206.md). For the
Android arm64 NDK r27.0.12077973 / API 26 cross configuration, add
`-DP2P_BUILD_SPLIT_JNI_LAB=ON`, then build:

    cmake --build "$ANDROID_BUILD" --target p2p_split_jni_lab p2p_split_smoke --parallel 7
    readelf -h -d --dyn-syms -W "$ANDROID_BUILD/libp2p_split_jni_lab.so"
    javac -h "$JNI_HEADERS" -d "$JAVA_CLASSES" \
      native/executorch-split-smoke/java/org/p2pai/splitlab/NativeFixture.java

The JVM-generated declaration must match the NDK C++ source and the ELF
must expose only `Java_org_p2pai_splitlab_NativeFixture_run` as a
defined global symbol. The entry descriptor is `(Ljava/lang/String;II)I`.
Use the independent host build and `tools/check_native_split_smoke.py`
from the standalone probe to rerun A/B/A and the five rejection cases.

## Observed in the lab

- Linux x86_64 rebuilt CLI, exact staged fixture: A/B/A verified with
  three rows per fresh process; all five negative cases rejected before
  load, no private copies left. Host binary SHA-256:
  `3c739bf6064516248ee47e7f0f8b9577d7d2461088dae237b32da5390ec4f1f3`.
- OpenJDK 21 compiler module generated a Java 8-target class and JNI
  header. NDK API-26 C++ compiled against that generated declaration
  with `-fsyntax-only -include`, exit 0. No JVM or ART loading was tested.
- The first cross-build omitted the pinned host Python and failed at
  upstream code generation with missing `torchgen`. Use the export
  environment and host `flatc` from the linked recipe.

- Corrected cross-build and link passed for both targets. JNI ELF64
  AArch64 `DYN`, SONAME `libp2p_split_jni_lab.so`; one defined global JNI
  symbol, with only `liblog.so`, `libm.so`, `libdl.so` and `libc.so` as
  dynamic dependencies. SHA-256:
  `79db0a2d3ce464a3a36b1b322b2426e38ee0cd523702e8e150403379c41e1e08`.
  Standalone Android PIE with `/system/bin/linker64` SHA-256:
  `1b5d6c192ac6c2ab926aeefd40b21a35344287fcc85e799b0023246e664de6c9`.
  No Android load or execution. Workflow profile: 228 tests, 4 skipped.

## Next gate, not executed here

On an approved physical arm64 handset, first run the pinned standalone
shell bundle. Separately install a debug-only test that copies known
fixtures to verified app-private storage and invokes the isolated JNI
library on Android ART. Check actual library loading, exact A/B/A
outputs and negative statuses. Connect durable activations only after
proof of a cold restart into B and explicit rollback to A, crash-stage
tests, and rejection of damaged or stale state without a silent fallback.
Real Qwen sidecars and held-out quality, authenticated peer interoperability,
a protected-compute/privacy profile and independent review remain separate.
