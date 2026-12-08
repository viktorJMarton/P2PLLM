# Linux x86-64 APK preparation preflight (2026-12-08)

WORK-0015, run `goal-android-linux-build-preflight-20261208`, source parent
`cfb151b35e83cc1ad5f77aa90357af2d3028fe49`. Status: implementation and
negative/fixture verification only. No APK, device, model load, LAN run, or
release review.

The public entry point `python3 tools/build_android.py` already chose a final
POSIX or Windows build, but its mandatory first step unconditionally used
Windows CMake, schema compiler and NDK paths. It now selects native inputs
before configure. The Linux APK route will give the Rust bridge the same
NDK directory as JNI preparation. A failed preparation still stops the build.
Windows keeps the existing VS and locked wheel verification route.

## Required local Linux inputs

All paths are relative to the repository; no symlinks/junctions or PATH
fallback for the chosen native tools. The preflight does not provision them.

| Input | Path or identity |
| --- | --- |
| Full Android NDK | `.artifacts/toolchains/android-sdk/ndk/27.0.12077973` (including `build/cmake/android.toolchain.cmake`) |
| Native compiler orchestration | `.artifacts/toolchains/linux-x86_64/cmake/bin/cmake` and `.artifacts/toolchains/linux-x86_64/ninja/ninja` |
| Native Python/runtime codegen | `.artifacts/venvs/qwen-export-linux-x86_64/bin/python` (copied interpreter) and `lib/python3.12/site-packages/executorch/data/bin/flatc` in that venv |
| Pinned source/host flatcc | `.artifacts/native/executorch`, revision `3b60683923245cf472b7323426920e15623ba361`; native `third-party/flatcc/bin/flatcc` under that source root |
| Static install | `.artifacts/native/android-1.5.1-linux-x86_64` with actual installed ExecuTorch CMake package, gflags and existing notice closure |
| Native output | `.artifacts/native/p2p-inference-1-linux-x86_64` (separate from the Windows CMake cache) |

Checks include the NDK revision declaration, NDK AArch64 `libc++_shared.so`
ELF architecture, native x86-64 executable architecture and the established
Linux flatc SHA-256. ELF headers/revision text do not authenticate installed
tools or prove the static package's architecture/registration closure.
CMake additionally rejects a host, wrong ABI or wrong API configuration when
invoked by the APK preparation script. The model, tokenizer, candidate
provenance, notices and Gradle payload checks were not relaxed. Do not copy
a G104–G107 lab library into the real install.

## Observed

- Existing Linux NDK cache has r27 revision metadata and its target
  toolchain subtree but **no official NDK CMake toolchain file**.
- Actual build entry with that missing file: exit 1,
  `Full pinned Android NDK CMake toolchain missing`; report host
  `linux-x86_64`, no build commands, no staged JNI or APK.
- Actual CMake 3.31.6 native configure with APK requirement: exit 1,
  `APK preparation requires an Android arm64-v8a/API 26 toolchain`.
  Unchanged native boundary configuration built and passed CTest 1/1.
- `python3 -m unittest discover -s tests -p test_prepare_android_inference.py -v`:
  12/12 passed. New fixtures cover host/target mix, wrong/duplicate NDK
  revisions, incomplete NDK, changed flatc, and stop/same-NDK behavior at the
  APK entry point. They are not positive Android builds.

Next: validate vendor Linux archives/version hashes and scope independently
of the Windows lock. Then stage the full NDK and host compilers, build and
install the revision-pinned Android static package with the official NDK
CMake toolchain, and verify its actual target ABI and registration closure
through the product JNI link. APK provenance/signature and device/runtime
acceptance follow separately. No archive downloaded or new terms accepted
in this run. See the [coordination notes](../agent-journals/glados.md#meeting-after-iteration-108---linux-apk-path-and-separate-device-gates).
