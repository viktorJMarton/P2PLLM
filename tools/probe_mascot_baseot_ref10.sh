#!/usr/bin/env bash
# Build the pinned ref10 base-OT archive and bind it to MP-SPDZ's actual caller.
# The result is a partial ELF object; do not execute any OT or open a socket.
set -euo pipefail

if [[ $# != 4 || $(uname -sm) != 'Linux x86_64' ]]; then
    printf '%s\n' 'Usage: probe_mascot_baseot_ref10.sh PRISTINE_MP_SPDZ PINNED_CMAKE PINNED_SODIUM_DEB NEW_SCRATCH' >&2
    exit 2
fi
project="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
mp="$(realpath -e -- "$1")"
cmake="$(realpath -e -- "$2")"
deb="$(realpath -e -- "$3")"
scratch="$(realpath -m -- "$4")"
[[ "$mp" != / && "$scratch" != / && "$scratch/" != "$mp/"* && "$scratch/" != "$project/"* ]]
mpgit() { git -c core.fsmonitor=false -C "$mp" "$@"; }
[[ "$(mpgit rev-parse --show-toplevel)" == "$mp" ]]
[[ "$(mpgit rev-parse HEAD)" == 113c4e47dd94bca9ecab029d2f0abe649bea5c52 ]]
[[ "$(mpgit rev-parse 'HEAD^{tree}')" == 2b94edf774dce15d2d91654c94428ad5b090d169 ]]
[[ -z "$(mpgit status --porcelain --ignored=matching --untracked-files=all --ignore-submodules=all)" ]]
[[ "$(mpgit ls-tree HEAD deps/SimplestOT_C)" == $'160000 commit 7ef7666909e493a18c99efe56f97cc4d13723005\tdeps/SimplestOT_C' ]]
ref="$mp/deps/SimplestOT_C"
[[ "$(realpath -e -- "$ref")" == "$ref" ]]
refgit() { git -c core.fsmonitor=false -C "$ref" "$@"; }
[[ "$(refgit rev-parse --show-toplevel)" == "$ref" ]]
[[ "$(refgit rev-parse HEAD)" == 7ef7666909e493a18c99efe56f97cc4d13723005 ]]
[[ "$(refgit rev-parse 'HEAD^{tree}')" == 173ab2fe7e93a66a26a07e196728ea8972cc2c8f ]]
[[ -z "$(refgit status --porcelain --ignored=matching --untracked-files=all)" ]]
[[ "$(sha256sum -- "$ref/ref10/CMakeLists.txt" | cut -d ' ' -f1)" == 45955722ab946a87d4f1a66ca1791ff998ed06cf32d5464c42e53b35b62ffa7d ]]
[[ "$(sha256sum -- "$mp/OT/BaseOT.cpp" | cut -d ' ' -f1)" == a5c8dde6a916ba26a65057fd965cebcddac568e18b48351cea257de0f8604f14 ]]
[[ "$(sha256sum -- "$cmake" | cut -d ' ' -f1)" == 57452fa01ed0f69552c06d3e25edd0d9375347b982dfb709393526cb45396d6b ]]

umask 077
mkdir -- "$scratch"
cd -- "$scratch"
bash "$project/tools/probe_mascot_sodium_static.sh" "$deb" "$scratch/sodium"
stage="$scratch/sodium/stage/usr"
sodium="$stage/lib/x86_64-linux-gnu/libsodium.a"
/usr/bin/cc -std=c17 -O2 -Wall -Wextra -Werror "$project/tools/socket_deny_build.c" -o socket-deny
run() { timeout -k 2s "$1" "$scratch/socket-deny" "${@:2}"; }

run 35s "$cmake" --trace-expand --trace-format=json-v1 --trace-redirect="$scratch/ref10.trace" \
    -S "$ref/ref10" -B "$scratch/cmake" -G 'Unix Makefiles' \
    -DCMAKE_C_COMPILER=/usr/bin/cc -DCMAKE_MAKE_PROGRAM=/usr/bin/make -DCMAKE_BUILD_TYPE=Release \
    -DFETCHCONTENT_FULLY_DISCONNECTED=ON -DCMAKE_FIND_PACKAGE_NO_PACKAGE_REGISTRY=ON \
    -DCMAKE_FIND_PACKAGE_NO_SYSTEM_PACKAGE_REGISTRY=ON \
    -DSODIUM_INCLUDE_DIRS:PATH="$stage/include" -DSODIUM_LIBRARIES:FILEPATH="$sodium" \
    -DSODIUM_MONTGOMERY=OFF > ref10-config.log 2>&1
python3 - "$project" "$scratch" "$ref/ref10/CMakeLists.txt" "$stage/include" "$sodium" <<'PY'
from pathlib import Path
import sys
project, scratch, recipe, include, sodium = map(Path, sys.argv[1:])
sys.path.insert(0, str(project / "tools"))
from check_mascot_libote_config import check_sodium_trace
from check_mascot_ot_trace import gate
trace = scratch / "ref10.trace"
receipt = gate(trace, scratch, "function-config")
check_sodium_trace(trace, recipe, include, sodium)
print("ref10 scoped CMake trace events:", receipt["lines"])
PY
run 75s "$cmake" --build "$scratch/cmake" --target SimplestOT --parallel 3 > ref10-build.log 2>&1
archive="$scratch/cmake/libSimplestOT.a"
[[ -s "$archive" ]]
find "$scratch/cmake/CMakeFiles/SimplestOT.dir" -type f -name 'randombytes.c.o.d' \
    -exec grep -Fl -- "$stage/include/sodium.h" {} + > ref10-sodium-depfile
[[ -s ref10-sodium-depfile ]]

run 65s /usr/bin/c++ -std=c++20 -Wall -Wextra -Werror -Wno-overloaded-virtual \
    -O2 -march=haswell -pthread -DNO_AVX_OT -DUSE_GF2N_LONG \
    '-DPREP_DIR="Player-Data/"' '-DSSL_DIR="Player-Data/"' \
    -I"$mp" -I"$mp/deps" -isystem "$stage/include" \
    -MD -MF baseot.d -c "$mp/OT/BaseOT.cpp" -o baseot.o
for header in ot_sender.h ot_receiver.h; do
    grep -Fq -- "$ref/ref10/$header" baseot.d
done
if grep -Fq -- "$mp/deps/SimpleOT/" baseot.d; then
    printf '%s\n' 'Unexpected assembler SimpleOT input to ref10-only probe.' >&2
    exit 1
fi

run 20s /usr/bin/ld -r -Map=ref10.map baseot.o "$archive" "$sodium" -o baseot-ref10.o
run 20s /usr/bin/ld -r baseot.o "$sodium" -o baseot-no-ref10.o
nm --undefined-only baseot-no-ref10.o > absent-symbols.txt
nm --undefined-only baseot-ref10.o > unresolved.txt
nm --defined-only baseot-ref10.o > defined.txt
for name in ref10_sender_genS ref10_sender_keygen ref10_receiver_maketable \
            ref10_receiver_procS ref10_receiver_rsgen ref10_receiver_keygen; do
    grep -Eq "[[:space:]]U ${name}$" absent-symbols.txt
    grep -Eq "[[:space:]]T ${name}$" defined.txt
    if grep -Eq "[[:space:]]U ${name}$" unresolved.txt; then exit 1; fi
done
grep -Fq -- "$archive(" ref10.map
grep -Fq -- "$sodium(" ref10.map
readelf -h baseot-ref10.o > elf-header.txt
grep -Eq 'Type:[[:space:]]+REL \(Relocatable file\)' elf-header.txt
[[ -z "$(refgit status --porcelain --ignored=matching --untracked-files=all)" ]]
ar t "$archive" | wc -l
sha256sum -- "$archive" baseot.o baseot-ref10.o
printf '%s\n' 'MP_SPDZ_REF10_PARTIAL_LINK_OK (no executable, party or privacy evidence)'
