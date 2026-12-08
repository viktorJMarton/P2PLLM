# Link the Android app JNI with the pinned optimized runtime in the lab

WORK-0015, iteration 106, run `goal-android-optimized-jni-link-20261208`.
Parent `e7968b697344be345754abcebdd685fd1a7c350e`. This joins the app JNI
and optimized runtime, rather than substituting the prior
[portable JNI link](android-portable-jni-link-20261208.md) or
[standalone delegate probe](android-xnnpack-delegate-link-20261208.md).

## Reproduce the build check

Use a fresh build directory. Stage the exact Git links from pinned ExecuTorch
`3b60683923245cf472b7323426920e15623ba361`: the baseline submodules,
FP16/XNNPACK, Eigen, torchao, pocketfft and the tokenizer's nested links.
Use the upstream-pinned
[KleidiAI ZIP](https://gitlab.arm.com/kleidi/kleidiai/-/archive/b87ef9c94f45f11c81a6b1fdaed1b2b45ea58c0c/kleidiai-b87ef9c94f45f11c81a6b1fdaed1b2b45ea58c0c.zip);
configure hashes and extracts it before the source is used. The pinned host
Python/torch installation supplies codegen and Torch **headers**, not a
target library.

```sh
export P2P_ANDROID_NDK_ROOT="$PINNED_NDK"
"$CMAKE" -S native/executorch-android-link-check -B NEW-build-dir \
  -G 'Unix Makefiles' -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_TOOLCHAIN_FILE="$CHECKOUT/native/executorch-split-smoke/android-r27.cmake" \
  -DEXECUTORCH_SOURCE="$PINNED_EXECUTORCH" \
  -DPYTHON_EXECUTABLE="$PINNED_EXPORT_PYTHON" -DFLATC_EXECUTABLE="$PINNED_FLATC" \
  -DP2P_OPTIMIZED_JNI_LINK_CHECK=ON -DP2P_KLEIDIAI_ARCHIVE="$PINNED_KLEIDIAI_ZIP"
"$CMAKE" --build NEW-build-dir --target check_p2p_inference_optimized_link --parallel 10
```

The check uses an AArch64 link map and defined JNI exports. It requires actual
initializer contributions from the merged optimized/fallback operator
registry, quantized registry, LLM custom ops, and the XNNPACK backend. It
requires linked KleidiAI text, rejects unexpected ELF dependencies/runtime
search paths, and does not execute any code from the generated shared object.
The portable fallback registry is not separately registered: the merged
optimized registry already provides its fallback operators.

## Scope

This artifact is **not the Android delivery library**. The CMake adapter
uses Bionic Clang but labels the build Linux, explicitly stages Android cpuinfo
properties, and uses the POSIX PAL. Full Android SDK/Gradle packaging, physical
installation and execution, and correspondence against the real PTE's
operator and delegate inventory remain separate checks. No mobile latency,
backend dispatch, model quality, persistence, P2P or privacy claim follows.
The upstream custom-op target uses `-march=armv8.2-a+dotprod`; the
presence of an arm64 ELF does not establish support across arm64 phones.
KleidiAI and SME2 were configured for this link check, not forced at runtime.
Before distributing an APK, verify the supported device's instruction set
and backend initialization with the real model.
The generated JNI compile command inherits that ISA flag. Do not treat this
as a portable ARMv8 baseline or load it on phones with an unknown feature set.

## Build findings

The first link failed on `-lportable_kernels`: the upstream portable build
flag controls both implementations and a separate registration library.
The corrected configuration builds the fallback implementations and selects
them via the merged optimized registry, without adding the separate portable
registry. Link-command inspection also found redundant retention for the
optimized registry. Its upstream target already retains it; only the LLM
custom archive needs explicit retention in this probe.

The corrected Android API-26 link and verifier passed. The linked binary is
12,825,880 bytes, and relinking the same objects reproduced the bytes.
The [receipt](android-optimized-jni-link-20261208.json) records the artifact,
loader dependencies and a retained KleidiAI 8-bit/4-bit NEON dot-product
assembly object. The actual app JNI entry points and text-runner factory
were defined. Wrong ZIP bytes were rejected before extraction; an x86-64
host executable was rejected by the ELF checker. In a separate negative
control, linking without whole-archive retention of the custom ops succeeded,
but the verifier rejected the missing LLM initializers.

Next compare the exact archived PTE and tokenizer against the native operator
registrations and delegate format; then use the real APK packaging pathway
and test on an authorized supported handset. Keep the saved hosted P2PLLM
work on this development branch; no release or device test is implied.
