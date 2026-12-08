# Link the pinned XNNPACK delegate and an ARM64 8-bit/4-bit kernel

WORK-0015, iteration 105, run `goal-android-xnnpack-delegate-link-20261208`.
Parent `a712786dac1068f0bff7351c4cce9064cb7e593e`. Independent of the
[portable JNI link](android-portable-jni-link-20261208.md).

This build selects pinned XNNPACK and its production microkernel archive in
a **non-product** Android arm64/API-26 link probe. The checker requires
defined text symbols for the consumer, delegate registration constructor,
runtime creation, and one concrete qd8/qb4w Arm NEON dot-product kernel.
The link map associates the constructor's `.init_array` entry with
`XNNPACKBackend.cpp.o` and the kernel with the pinned microkernel archive.
No native symbol was invoked.

```sh
export P2P_ANDROID_NDK_ROOT="$PINNED_NDK"
"$CMAKE" -S native/executorch-android-link-check -B NEW-build-dir \
  -G 'Unix Makefiles' -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_TOOLCHAIN_FILE="$CHECKOUT/native/executorch-split-smoke/android-r27.cmake" \
  -DEXECUTORCH_SOURCE="$PINNED_EXECUTORCH" \
  -DPYTHON_EXECUTABLE="$PINNED_EXPORT_PYTHON" -DFLATC_EXECUTABLE="$PINNED_FLATC" \
  -DP2P_XNNPACK_LINK_CHECK=ON
"$CMAKE" --build NEW-build-dir --target check_p2p_xnnpack_delegate_link --parallel 8
```

The [receipt](android-xnnpack-delegate-link-20261208.json) records the source
revisions, effective settings and ELF. Relinking the same objects was
byte-identical. Configuration with the wrong Git checkout failed. In a separate
negative control, removing only the XNNPACK backend's whole-archive retention
still linked but lost the registration constructor; the symbol checker rejected
that shared object. The default configuration still selects the separate
portable JNI target, not this probe. No changes were made to Android packaging.

## Boundary and next check

The scoped build uses the pinned NDK r27 Bionic clang, not host artifacts.
It disables optional KleidiAI and SME2 and does not include app JNI, the text
runner, or the ExecuTorch optimized/quantized/LLM operator libraries. Presence of
one qd8/qb4w kernel does not prove that the real model's delegate can initialize or
that a particular phone selects that kernel. No PTE/tokenizer was used, no APK
was built, and no Android device ran this artifact. Never package it as the app
library.

Next combine the real JNI/text runner with the full audited operator and
delegate closure. Compare the exact PTE's non-delegated operators and delegate
payload against registrations and the final pre-strip link map. The pinned
XNNPACK downloader names KleidiAI revision
`b87ef9c94f45f11c81a6b1fdaed1b2b45ea58c0c` and ZIP SHA-256
`b147799b94c51f5e57492930bfd9e5294fb7ffe44fee1dbcd3f8048adeedd5e3`; no
claim is made that it was downloaded or tested. Then run the exact model and
APK on an authorized physical handset, observing backend use and comparing
fixed forced-token logits to a same-quantization baseline with separately
frozen tolerances. An FP32 comparison measures a different effect.
