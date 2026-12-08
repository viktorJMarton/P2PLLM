# Link the production JNI source against the portable Android text runner

WORK-0015, iteration 104, run `goal-android-portable-jni-link-20261208`.
Parent `861cf4b0598a1854953927f4c93c43624628eb78`. This extends the
[JNI source compile](android-native-jni-object-20261208.md) and
[tokenizer archive](android-tokenizer-archives-20261208.md) steps.

The link target includes the app's unchanged C++ JNI source, the pinned
upstream text-runner factory, tokenizers with lookahead, and Android
threadpool support. It selects portable kernels and deliberately excludes the
XNNPACK delegate and optimized/quantized/LLM kernels. This is a link control,
not a valid replacement library for the bundled 8da4w model. It has a
distinct filename and no Android packaging or staging hook.

```sh
export P2P_ANDROID_NDK_ROOT="$PINNED_NDK"
"$CMAKE" -S native/executorch-android-link-check -B NEW-build-dir \
  -G 'Unix Makefiles' -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_TOOLCHAIN_FILE="$CHECKOUT/native/executorch-split-smoke/android-r27.cmake" \
  -DEXECUTORCH_SOURCE="$PINNED_EXECUTORCH" \
  -DPYTHON_EXECUTABLE="$PINNED_EXPORT_PYTHON" -DFLATC_EXECUTABLE="$PINNED_FLATC"
"$CMAKE" --build NEW-build-dir --target p2p_inference_portable_link_check --parallel 4
```

All required source Git links must be present at their exact commits and
clean. The source supplies the Android static text-runner target and the
Bionic compiler links the library. Model, APK, ART/JNA, app timing, physical
device, P2P, privacy, and numerical acceptance remain separate gates.

## Observed

The first link rejected two missing symbols: the Android log function was
not supplied by the Abseil target also named `log`, and the cached NDK's
minimal Linux CMake adapter did not select cpuinfo's Android properties
file even though Bionic Clang defines `__ANDROID__`. The control now
selects the exact API-26 `liblog.so` linker stub and adds the actual pinned
Android cpuinfo source under that minimal toolchain. It does not patch
upstream sources or substitute a dummy function. A wrong ExecuTorch
checkout was rejected at configuration.

The corrected link completed with `--no-undefined`, and relinking the
same objects reproduced the bytes. The
[artifact receipt](android-portable-jni-link-20261208.json) records the
6,760,760-byte ARM64 shared object, exact size/digest and library dependencies.
The two JNI entry points were defined; the real text-runner factory was
defined locally from the pinned archive. There was no RPATH/RUNPATH.
No APK, phone, bundled model or private operation was run. Next verify the
actual optimized/quantized/XNNPACK runtime and product linker inputs rather
than staging this control in the app.
