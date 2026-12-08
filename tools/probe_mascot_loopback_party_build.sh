#!/usr/bin/env bash
# Build the two patched MP-SPDZ lab ELFs offline. Does not launch a party.
set -euo pipefail

if [[ $# != 6 || "$(uname -sm)" != 'Linux x86_64' ]]; then
    echo "Usage: $0 PINNED_MP PINNED_OT_SOURCES CONFIGURED_OT REF10_BUILD STAGED_USR NEW_SCRATCH" >&2
    exit 2
fi
project="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
mp="$(realpath -e -- "$1")"
src="$(realpath -e -- "$2")"
ot="$(realpath -e -- "$3")"
ref="$(realpath -e -- "$4")"
stage="$(realpath -e -- "$5")"
out="$(realpath -m -- "$6")"
for path in "$mp" "$src" "$ot" "$ref" "$stage" "$out" "$project"; do
    [[ "$path" =~ ^/[A-Za-z0-9._/-]+$ ]]
done
for root in "$mp" "$src" "$ot" "$ref" "$stage" "$project"; do
    [[ "$out/" != "$root/"* && "$root/" != "$out/"* ]]
done
[[ "$(git -C "$mp" rev-parse --show-toplevel)" == "$mp" ]]
[[ "$(git -C "$mp" rev-parse HEAD)" == 113c4e47dd94bca9ecab029d2f0abe649bea5c52 ]]
[[ "$(git -C "$mp" rev-parse 'HEAD^{tree}')" == 2b94edf774dce15d2d91654c94428ad5b090d169 ]]
[[ -z "$(git -C "$mp" status --porcelain --ignored=matching --untracked-files=all --ignore-submodules=all)" ]]
ref_src="$mp/deps/SimplestOT_C"
[[ "$(realpath -e -- "$ref_src")" == "$ref_src" ]]
[[ "$(git -C "$ref_src" rev-parse --show-toplevel)" == "$ref_src" ]]
[[ "$(git -C "$ref_src" rev-parse HEAD)" == 7ef7666909e493a18c99efe56f97cc4d13723005 ]]
[[ "$(git -C "$ref_src" rev-parse 'HEAD^{tree}')" == 173ab2fe7e93a66a26a07e196728ea8972cc2c8f ]]
[[ -z "$(git -C "$ref_src" status --porcelain --ignored=matching --untracked-files=all)" ]]
python3 "$project/tools/check_mascot_ot_sources.py" "$src"
nested="$src/libOTe2/cryptoTools"
[[ "$(realpath -e -- "$nested")" == "$nested" ]]
[[ "$(git -C "$nested" rev-parse --show-toplevel)" == "$nested" ]]
[[ "$(git -C "$nested" rev-parse HEAD)" == f70175e0cbd36b808475c0c1bbf585304e43d3d0 ]]
[[ "$(git -C "$nested" rev-parse 'HEAD^{tree}')" == bea58bb169f6c628d2a1d012928de2c0d2408a35 ]]
[[ -z "$(git -C "$nested" status --porcelain --ignored=matching --untracked-files=all)" ]]
printf '%s  %s\n' 510bd520da2545bc9cfe3060230f4dffb345f1e96ccf25b53e4b8a3d73d1984b \
    "$stage/include/sodium.h" | sha256sum --status -c

umask 077
mkdir -- "$out"
python3 "$project/tools/stage_mascot_loopback_lab.py" "$mp" "$out/patch" >"$out/staged-sources.json"
build="$out/build"
mkdir -- "$build"
git -C "$mp" archive HEAD | tar -xf - -C "$build"
mkdir -p "$build/deps/SimplestOT_C" "$build/local/lib"
git -C "$ref_src" archive HEAD | tar -xf - -C "$build/deps/SimplestOT_C"
for unit in ServerSocket.cpp sockets.cpp; do
    cmp -s "$mp/Networking/$unit" "$build/Networking/$unit"
    cp -- "$out/patch/Networking/$unit" "$build/Networking/$unit"
    cmp -s "$out/patch/Networking/$unit" "$build/Networking/$unit"
done

ob="$ot/libote-build"
lower="$ot/lower"
stagedlib="$stage/lib/x86_64-linux-gnu"
archives=(
    "$ob/libOTe/liblibOTe.a"
    "$ob/cryptoTools/cryptoTools/libcryptoTools.a"
    "$lower/coproto/coproto/libcoproto.a"
    "$lower/macoro/macoro/libmacoro.a"
    "$ref/cmake/libSimplestOT.a"
)
for archive in "${archives[@]}"; do
    [[ -s "$archive" && ! -L "$archive" ]]
    /usr/bin/ar t "$archive" >/dev/null
done
sha256sum -- "${archives[@]}" >"$out/archive-inputs.sha256"
cp -- "${archives[@]:0:4}" "$build/local/lib/"
cp -- "${archives[4]}" "$build/deps/SimplestOT_C/ref10/"
cp -- "$ref/cmake/Makefile" "$build/deps/SimplestOT_C/ref10/"

includes=("$stage/include" "$ob" "$ob/cryptoTools" "$src/libOTe2" "$src/libOTe2/cryptoTools"
          "$lower/coproto" "$src/coproto" "$lower/macoro" "$src/macoro"
          "$lower/stage/include" "$ot/ld/include")
flags=''
for dir in "${includes[@]}"; do
    [[ -d "$dir" ]]
    flags+=" -isystem $dir"
done
/usr/bin/cc -std=c17 -O2 -Wall -Wextra -Werror "$project/tools/socket_deny_build.c" -o "$out/socket-deny"
cd -- "$build"
build_part() {
    local report="$1"; shift
    env -i PATH=/usr/bin:/bin LC_ALL=C HOME=/nonexistent         timeout -k 2s 320s "$out/socket-deny" /usr/bin/make --trace -j6         CXX=/usr/bin/c++ AR=/usr/bin/ar ARCH=-march=haswell OPTIM=-O1 GDEBUG=         AVX_OT=0 USE_LIBOTE2=1 USE_KOS=0 USE_TUNGSTEN=0 USE_SHARED_OTE=0         "MY_CFLAGS=$flags" "MY_LDLIBS=-L$stagedlib -Wl,-rpath,$stagedlib"         -o deps/SimplestOT_C/ref10/Makefile -o deps/SimplestOT_C/ref10/libSimplestOT.a         -o local/lib/liblibOTe.a -o local/lib/libcryptoTools.a         -o local/lib/libcoproto.a -o local/lib/libmacoro.a "$@" >"$out/$report.trace" 2>&1
    python3 "$project/tools/check_mascot_party_make_trace.py" "$out/$report.trace"
}
build_part core libSPDZ.so Machines/mascot-party.o Machines/SPDZ.o Machines/Tinier.o
build_part final mascot-party.x
for unit in ServerSocket sockets; do
    cmp -s "$out/patch/Networking/$unit.cpp" "Networking/$unit.cpp"
    grep -Eq "^Networking/$unit\.o: Networking/$unit\.cpp([[:space:]]|$)" "Networking/$unit.d"
done
sha256sum -c "$out/archive-inputs.sha256" >/dev/null
sha256sum -- mascot-party.x libSPDZ.so Networking/{ServerSocket,sockets}.o
exe_hash="$(sha256sum mascot-party.x | cut -d ' ' -f1)"
lib_hash="$(sha256sum libSPDZ.so | cut -d ' ' -f1)"
"$out/socket-deny" /usr/bin/python3 "$project/tools/check_mascot_party_loader.py"     "$build/mascot-party.x" "$stagedlib" "$exe_hash" "$lib_hash"
