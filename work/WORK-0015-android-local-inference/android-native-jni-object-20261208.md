# Production JNI source cross-compile on the Linux host

WORK-0015, iteration 102, run `goal-android-jni-object-20261208`.
Parent `2225153f2d24054af7dae34e79e7c1bbefc8126d`. This compiles the app's
actual `inference.cpp`, not the separate synthetic PTD lab source.

The earlier lab cache provides the NDK r27.0.12077973 Linux compiler and the
exact ExecuTorch checkout, but its portable archives were built with the LLM
runner and XNNPACK disabled. The initial production-source compile lacked
tokenizer headers; then it lacked RE2, portable c10 and pthreadpool. Staged
the public tokenizer checkout and RE2, Abseil, JSON and pthreadpool Git
submodules at the exact parent gitlinks. Do not mix host wheel headers or
libraries into the Android build. No new Android SDK terms were accepted.

```sh
bash tools/compile_android_inference_object.sh \
  "$PINNED_NDK" "$PINNED_EXECUTORCH" "$PINNED_TOKENIZERS" NEW-output-dir
```

The script checks source and header versions, clean worktrees, and the NDK
metadata, then uses its API-26 AArch64 compiler. It verifies an AArch64 **relocatable**
object with the two defined app JNI entry points. The pinned compiler already
available in the lab is not a full SDK or a substitute for independent
toolchain attestation.

The recovered [model and tokenizer inputs](archived-model-input-recovery-20261208.md)
from the previous run were not present in this fresh workspace snapshot.
The recorded archive recovery route remains available; restage them in the
same environment as the eventual APK build. No model is needed for this
compile-only check. Next build the matching Android LLM runtime,
sentencepiece/tokenizers (including lookahead), XNNPACK/operator closure and
production shared library, then run the APK packaging guard. A linker result
still would not establish real ART/Qwen execution, A72 responsiveness,
rollback, LAN operation, or private processing.

## Observed

Two clean output directories produced byte-identical 33,480-byte objects,
SHA-256 `9e81b036a9729f50d9dc03a80f3f65985ceedc74a79bc2d0d0faacdd98d150d6`.
The compiler reported Android LLVM 18.0.1 with target
`aarch64-unknown-linux-android26`. Readelf observed both defined JNI
functions and the unresolved `create_llama_runner` dependency, as expected
for an object. Compilation emitted seven upstream API deprecation warnings.
Wrong NDK version and a deliberate dirty header checkout both ended before
creating output; a destination collision left the existing object unchanged.
The separate native host-boundary CTest passed 1/1. No shared library was
linked; no device or model was contacted.
