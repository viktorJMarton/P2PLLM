#!/usr/bin/env bash
# Standalone Android API-26/AArch64 tokenizer archives, not product JNI linkage.
set -euo pipefail

fail() { printf '%s\n' "$1" >&2; exit 2; }
[[ $# = 4 ]] || fail "Usage: $0 PINNED_NDK PINNED_TOKENIZERS CMAKE NEW_OUTPUT_DIR"
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
export P2P_ANDROID_NDK_ROOT="$(realpath -e -- "$1")"
source="$(realpath -e -- "$2")"
cmake="$(realpath -e -- "$3")"
output="$4"
[[ -d "$source/.git" || -f "$source/.git" ]] || fail "Missing tokenizer checkout."
[[ "$(git -C "$source" rev-parse HEAD)" = 61a10ac61245a68374ace4900e49cd2aba65fb39 ]] \
  || fail "Unexpected tokenizer revision."
[[ "$(git -C "$source" status --porcelain --untracked-files=normal)" = "" ]] \
  || fail "Tokenizer source has local changes."
for dep in abseil-cpp json pcre2 re2 sentencepiece; do
  dir="$source/third-party/$dep"
  [[ -f "$dir/.git" || -d "$dir/.git" ]] || fail "Missing tokenizer submodule."
  link="$(git -C "$source" ls-tree HEAD -- "third-party/$dep")"
  [[ "$link" = '160000 commit '* ]] || fail "Expected exact tokenizer gitlink."
  link="${link#160000 commit }"
  [[ "$(git -C "$dir" rev-parse HEAD)" = "${link%%[[:space:]]*}" ]] \
    || fail "Tokenizer dependency does not match the gitlink."
  [[ "$(git -C "$dir" status --porcelain --untracked-files=normal)" = "" ]] \
    || fail "Tokenizer dependency has local changes."
done
bin="$P2P_ANDROID_NDK_ROOT/toolchains/llvm/prebuilt/linux-x86_64/bin"
[[ -x "$bin/aarch64-linux-android26-clang" && -x "$bin/llvm-readelf" && -x "$bin/llvm-nm" && -x "$cmake" ]] \
  || fail "Missing Android-native toolchain or CMake."
[[ "$("$bin/aarch64-linux-android26-clang" -dumpmachine)" = aarch64-unknown-linux-android26 ]] \
  || fail "Expected Android API-26 target."
mkdir -- "$output"
output="$(realpath -e -- "$output")"
"$cmake" -S "$source" -B "$output/build" -G 'Unix Makefiles' \
  -DCMAKE_TOOLCHAIN_FILE="$root/native/executorch-split-smoke/android-r27.cmake" \
  -DCMAKE_BUILD_TYPE=Release -DCMAKE_POSITION_INDEPENDENT_CODE=ON \
  -DCMAKE_CXX_STANDARD=17 -DBUILD_TESTING=OFF -DBUILD_SHARED_LIBS=OFF \
  -DRE2_BUILD_TESTING=OFF -DSPM_BUILD_TEST=OFF -DSPM_ENABLE_SHARED=OFF \
  -DTOKENIZERS_BUILD_TEST=OFF -DTOKENIZERS_BUILD_TOOLS=OFF -DTOKENIZERS_BUILD_PYTHON=OFF \
  -DTOKENIZERS_ENABLE_LOGGING=OFF -DSUPPORT_REGEX_LOOKAHEAD=ON > "$output/configure.log" 2>&1
"$cmake" --build "$output/build" --target tokenizers --parallel 4 > "$output/build.log" 2>&1
archives=(
  libtokenizers.a
  libregex_lookahead.a
  third-party/pcre2/libpcre2-8.a
  third-party/re2/libre2.a
  sp-build/src/libsentencepiece.a
)
for rel in "${archives[@]}"; do
  report="$output/${rel##*/}.elf.txt"
  LC_ALL=C "$bin/llvm-readelf" -h "$output/build/$rel" > "$report"
  awk '/Machine:/ { seen++; if ($NF != "AArch64") bad=1 }
       /Type:/ { types++; if ($2 != "REL") bad=1 }
       END { exit !(seen && seen==types && !bad) }' "$report" \
    || fail "Archive has an unexpected ELF member."
done
"$bin/llvm-nm" --defined-only "$output/build/third-party/pcre2/libpcre2-8.a" > "$output/pcre2.symbols.txt"
grep -Eq '[[:space:]]T[[:space:]]+pcre2_compile_8$' "$output/pcre2.symbols.txt" \
  || fail "Expected PCRE2 8-bit compiler symbol."
(cd -- "$output/build" && sha256sum -- "${archives[@]}")
