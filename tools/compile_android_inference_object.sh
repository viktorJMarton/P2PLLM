#!/usr/bin/env bash
# Compile the production JNI translation unit; never link, package or run it.
set -euo pipefail

fail() { printf '%s\n' "$1" >&2; exit 2; }
[[ $# = 4 ]] || fail "Usage: $0 PINNED_NDK PINNED_EXECUTORCH PINNED_TOKENIZERS NEW_OUTPUT_DIR"
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
ndk="$(realpath -e -- "$1")"
et="$(realpath -e -- "$2")"
tokenizers="$(realpath -e -- "$3")"
output="$4"
[[ "${et##*/}" = executorch ]] || fail "ExecuTorch checkout must be named executorch."
[[ -d "$et/.git" || -f "$et/.git" ]] || fail "Missing ExecuTorch checkout."
[[ -d "$tokenizers/.git" || -f "$tokenizers/.git" ]] || fail "Missing tokenizer checkout."
[[ -f "$ndk/source.properties" ]] || fail "Missing NDK version metadata."
grep -Eq '^Pkg.Revision[[:blank:]]*=[[:blank:]]*27\.0\.12077973[[:space:]]*$' "$ndk/source.properties" \
  || fail "Expected NDK r27.0.12077973."
[[ "$(git -C "$et" rev-parse HEAD)" = 3b60683923245cf472b7323426920e15623ba361 ]] \
  || fail "Unexpected ExecuTorch revision."
[[ "$(git -C "$et" status --porcelain --untracked-files=normal)" = "" ]] \
  || fail "ExecuTorch source has local changes."
check_gitlink() {
  local outer="$1" inner="$2" relative="$3" link
  [[ -f "$inner/.git" || -d "$inner/.git" ]] || fail "Required Git checkout is missing."
  link="$(git -C "$outer" ls-tree HEAD -- "$relative")"
  [[ "$link" = '160000 commit '* ]] || fail "Expected a committed gitlink."
  link="${link#160000 commit }"
  [[ "$(git -C "$inner" rev-parse HEAD)" = "${link%%[[:space:]]*}" ]] \
    || fail "A header checkout differs from the parent gitlink."
  [[ "$(git -C "$inner" status --porcelain --untracked-files=normal)" = "" ]] \
    || fail "A header checkout has local changes."
}
check_gitlink "$et" "$tokenizers" extension/llm/tokenizers
check_gitlink "$et" "$et/backends/xnnpack/third-party/pthreadpool" backends/xnnpack/third-party/pthreadpool
for dep in re2 abseil-cpp json; do
  check_gitlink "$tokenizers" "$tokenizers/third-party/$dep" "third-party/$dep"
done

bin="$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin"
clang="$bin/aarch64-linux-android26-clang++"
readelf="$bin/llvm-readelf"
[[ -x "$clang" && -x "$readelf" ]] || fail "Missing required NDK compiler or readelf."
mkdir -- "$output"
"$clang" -std=c++17 -fPIC -O2 -Werror=return-type -DC10_USING_CUSTOM_GENERATED_MACROS \
  -I "$(dirname -- "$et")" -I "$et/runtime/core/portable_type/c10" \
  -I "$et/backends/xnnpack/third-party/pthreadpool/include" \
  -I "$tokenizers/include" -I "$tokenizers/third-party/re2" \
  -I "$tokenizers/third-party/abseil-cpp" -I "$tokenizers/third-party/json/include" \
  -c "$root/native/executorch-adapter/inference.cpp" -o "$output/inference.o"

LC_ALL=C "$readelf" -h -sW "$output/inference.o" > "$output/readelf.txt"
grep -Eq 'Type:[[:blank:]]+REL \(' "$output/readelf.txt" || fail "Expected relocatable object."
grep -Eq 'Machine:[[:blank:]]+AArch64' "$output/readelf.txt" || fail "Expected AArch64."
for entry in generate cancel; do
  grep -Eq "[[:blank:]]FUNC[[:blank:]]+GLOBAL[[:blank:]]+DEFAULT[[:blank:]]+[0-9]+[[:blank:]]+Java_org_p2pai_app_LocalInferenceNative_${entry}$" "$output/readelf.txt" \
    || fail "Expected defined JNI entry point."
done
sha256sum -- "$output/inference.o"
