# Verified Linux NDK r27 and Android API 26 toolchain (2026-12-08)

WORK-0015, run `goal-android-linux-ndk-api26-20261208`, source parent
`5d7faa839a53e3914cf72faf0bddb2b53811a808`. The owner approved this exact
Linux archive under the previously checked Android SDK license text. No
other SDK packages or new terms were accepted.

## Observed

- Downloaded the [official Linux archive](https://dl.google.com/android/repository/android-ndk-r27-linux.zip).
  The [read-only verifier](../../tools/verify_linux_ndk_r27.py) accepted
  663,957,918 actual bytes against the pinned SHA-1 and SHA-256, with fresh
  vendor XML. Local archive SHA-256
  `2f17eb8bcbfdc40201c0b36e9a70826fcd2524ab7a2a235e2c71186c302da1dc`.
- Audited the ZIP before fresh extraction: 9,277 entries, 8,675 regular
  files, 35 contained relative symlinks, 2,053,747,538 member bytes total.
  The extracted source properties report `27.0.12077973` (r27).
  Actual `build/cmake/android.toolchain.cmake` SHA-256
  `22c1f80acd4a272be56b108b97320197046f407412757d3651c098327ea59a60`.
  NDK arm64 `libc++_shared.so` SHA-256
  `46b51d661454b9cfaf42c1dc90893b5ad601b7a7ffc2e09d44bb3cc9d20e7ae2`.
- The official NDK legacy CMake toolchain reports `CMAKE_SYSTEM_VERSION=1`
  although `ANDROID_PLATFORM_LEVEL=26` and the real driver targets
  `aarch64-none-linux-android26`. G108's guard rejected this correct
  platform. The guard now checks resolved `ANDROID_PLATFORM_LEVEL`.
  Against the real NDK, the actual product adapter passes that guard at
  arm64/API 26 then stops at the absent ExecuTorch inputs; arm64/API 24
  and x86_64/API 26 stop at the guard.
- An [independent smoke source](../../native/android-ndk-api26-smoke/CMakeLists.txt)
  requires the compiler's Android/AArch64/API-26 macros. The shared library
  linked using CMake 3.31.6 and NDK Clang 18.0.1. It is AArch64 ELF64 DYN,
  exposes `p2p_ndk_api26_canary`, needs `libm.so`, `libc++_shared.so`,
  `libdl.so`, `libc.so`, and has no RPATH/RUNPATH. No target code was run.
  Initial two build directories produced different debug paths and
  build IDs; after applying prefix maps to the fixture, two clean builds
  matched exactly: 109,704 bytes, SHA-256
  `a90eeaf0d3bee158526cbea94feb0bf0d6c47434ade4957c6c0beb3edaf2d9ec`.
  This is repeatability for that smoke target using the same installed
  toolchain, not reproducibility of app binaries.

## Reproduce the smoke, not the APK

Use the verified full NDK and the native Linux CMake 3.31.6. For each of
two fresh build directories (`B`), use:

```sh
"$CMAKE" -S native/android-ndk-api26-smoke -B "$B" -G 'Unix Makefiles' \
  -DCMAKE_BUILD_TYPE=Release -DCMAKE_TOOLCHAIN_FILE="$NDK/build/cmake/android.toolchain.cmake" \
  -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-26 -DANDROID_STL=c++_shared
"$CMAKE" --build "$B" --parallel 2
"$NDK/toolchains/llvm/prebuilt/linux-x86_64/bin/llvm-readelf" \
  -h -d --dyn-syms "$B/libndk_api26_canary.so"
```

The real `python3 tools/build_android.py` entry passed the NDK checks once
the full archive was extracted. With the existing native CMake copied into
the selected tool directory, the command stopped before JNI or Gradle with
`Linux Ninja missing or not executable`. Next stage the host build tools
and real pinned static ExecuTorch install; rehydrate the verified archive
if the cloud workspace does not retain it. No full JNI build, APK, model
execution, device/LAN test, or independent release review in this run.
