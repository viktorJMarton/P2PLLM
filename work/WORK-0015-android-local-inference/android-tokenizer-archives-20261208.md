# Build the pinned Android text tokenizer and lookahead archives

WORK-0015, iteration 103, run `goal-android-tokenizer-archives-20261208`.
Parent `0a2a0128e74f04777d165364226a23b804ea20f6`. The app's real JNI object
[compiled in the preceding run](android-native-jni-object-20261208.md), but
still needs the production Android text runner and its dependency closure.

Build the tokenizer as a separate static dependency, with regex lookahead
enabled as in the existing product build. Use the existing Linux-host NDK
r27.0.12077973 AArch64 API-26 compilers, not libraries from the host wheel.
The Git revision is the current ExecuTorch tokenizer gitlink
`61a10ac61245a68374ace4900e49cd2aba65fb39`, with exactly its Abseil, JSON,
PCRE2, RE2 and SentencePiece gitlinks. Do not select or accept new SDK terms.
No APK, repo dependency pin, native UI code or user data is changed.

```sh
bash tools/build_android_tokenizer_archives.sh \
  "$PINNED_NDK" "$PINNED_TOKENIZERS" "$PINNED_CMAKE" NEW-output-dir
```

The build only uses staged source. It verifies clean pinned repos and refuses
a preexisting output directory. The audit inspects ELF member architecture
and type for the tokenizer, regex lookahead, PCRE2, RE2 and SentencePiece
archives, and checks the PCRE2 8-bit compiler symbol. No archive is a
standalone runtime. This cannot establish the full ExecuTorch/XNNPACK/native
link, APK, working tokenizer output, Qwen quality, physical phone behavior,
or private P2P operation.

## Scoped link control

The following command links the actual regex lookahead and PCRE2 archives
into a standalone ARM64 control library. `$BUILD` is the CMake build
subdirectory above; `$ANDROID_CXX` is the API-26 NDK C++ compiler. The fixture
is not referenced by app CMake or included in the APK.

```sh
"$ANDROID_CXX" -std=c++17 -O2 -shared -fPIC -Wl,--no-undefined \
  -Wl,--exclude-libs,ALL -I "$PINNED_TOKENIZERS/include" \
  -I "$BUILD/third-party/pcre2" native/executorch-adapter/tokenizer_lookahead_link_probe.cpp \
  "$BUILD/libregex_lookahead.a" "$BUILD/third-party/pcre2/libpcre2-8.a" \
  -o tokenizer-lookahead-link-probe.so
```

This link passed. Readelf found the probe's defined entry point and
only Bionic/`libc++_shared.so` dependencies (no external PCRE2 shared
library). The 386,568-byte ARM64 control SHA-256 was
`d1587e6a74d5fb31d31abbdb49ca9f849ab41681e48b23b7acd1e82eaf95eeb5`.
The fixed lookahead expression in the control was **not run** on any
device. PCRE2 JIT was off in this build. The control does not link the
product JNI.

## Observed archive check

The cross build exited 0 with CMake 3.31.6 and all five requested archives.
Every inspected ELF member was AArch64 and relocatable; the PCRE2 compiler
symbol was defined. See the [archive sizes, counts and hashes](android-tokenizer-archives-20261208.json).
Wrong source revision and dirty RE2 were rejected before output creation.
A destination collision was rejected. The native runtime, XNNPACK and
operator registration still need their own Android build and combined link.
