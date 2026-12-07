#!/usr/bin/env bash
# Compile exactly one MP-SPDZ adapter translation unit. No Make/link/party run.
set -euo pipefail

if [[ $# != 5 || $(uname -sm) != 'Linux x86_64' ]]; then
    printf '%s\n' 'Usage: probe_mascot_matrix_object.sh MP_SPDZ SOURCE_ROOT CONFIGURED_SCRATCH PINNED_CMAKE NEW_SCRATCH' >&2
    exit 2
fi
project="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
mp="$(realpath -e -- "$1")"
ext="$(realpath -e -- "$2")"
b="$(realpath -e -- "$3")"
cmake="$(realpath -e -- "$4")"
scratch="$(realpath -m -- "$5")"
[[ "$mp" != / && "$ext" != / && "$b" != / && "$scratch" != / &&
    "$scratch/" != "$mp/"* && "$scratch/" != "$ext/"* &&
    "$scratch/" != "$b/"* && "$scratch/" != "$project/"* ]]
mpgit() { git -c core.fsmonitor=false -C "$mp" "$@"; }
[[ "$(mpgit rev-parse --show-toplevel)" == "$mp" ]]
[[ "$(mpgit rev-parse HEAD)" == 113c4e47dd94bca9ecab029d2f0abe649bea5c52 ]]
[[ "$(mpgit rev-parse 'HEAD^{tree}')" == 2b94edf774dce15d2d91654c94428ad5b090d169 ]]
[[ -z "$(mpgit status --porcelain --ignored=matching --untracked-files=all --ignore-submodules=all)" ]]
unit="$mp/OT/OTExtensionWithMatrix.cpp"
[[ "$(sha256sum -- "$unit" | cut -d ' ' -f1)" == 229e22315d8e002e9ce2fb216e8318e9e447fd5908ce32d7d51986a71979ce44 ]]
[[ "$(sha256sum -- "$cmake" | cut -d ' ' -f1)" == 57452fa01ed0f69552c06d3e25edd0d9375347b982dfb709393526cb45396d6b ]]
python3 "$project/tools/check_mascot_ot_sources.py" "$ext"
src="$ext/libOTe2"
nested="$src/cryptoTools"
[[ "$(git -C "$nested" rev-parse --show-toplevel)" == "$nested" ]]
[[ "$(git -C "$nested" rev-parse HEAD)" == f70175e0cbd36b808475c0c1bbf585304e43d3d0 ]]
[[ -z "$(git -C "$nested" status --porcelain --ignored=matching --untracked-files=all)" ]]
modules="$(realpath -e -- "$(dirname -- "$cmake")/../share/cmake-3.31/Modules")"
python3 "$project/tools/check_mascot_libote_config.py" "$b" "$src" "$modules"

umask 077
mkdir -- "$scratch"
cd -- "$scratch"
/usr/bin/cc -std=c17 -O2 -Wall -Wextra -Werror "$project/tools/socket_deny_build.c" -o socket-deny
ob="$b/libote-build"
lower="$b/lower"
stage="$b/sodium/stage/usr"
printf '%s\n' "510bd520da2545bc9cfe3060230f4dffb345f1e96ccf25b53e4b8a3d73d1984b  $stage/include/sodium.h" | sha256sum -c
timeout -k 2s 90s "$scratch/socket-deny" /usr/bin/c++ -std=c++20 -Wall -Wextra -Werror \
    -Wno-overloaded-virtual -O2 -march=haswell -pthread -DUSE_GF2N_LONG \
    '-DPREP_DIR="Player-Data/"' '-DSSL_DIR="Player-Data/"' \
    -I"$mp" -isystem "$ob" -isystem "$ob/cryptoTools" \
    -isystem "$src" -isystem "$nested" -isystem "$lower/coproto" -isystem "$ext/coproto" \
    -isystem "$lower/macoro" -isystem "$ext/macoro" -isystem "$lower/stage/include" \
    -isystem "$b/ld/include" -isystem "$stage/include" \
    -MD -MF matrix.d -c "$unit" -o matrix.o

for header in "$ob/libOTe/config.h" "$ob/cryptoTools/cryptoTools/Common/config.h" "$stage/include/sodium.h" \
              "$src/libOTe/TwoChooseOne/SoftSpokenOT/SoftSpokenMalOtExt.h" \
              "$src/libOTe/TwoChooseOne/Silent/SilentOtExtSender.h" \
              "$src/libOTe/TwoChooseOne/Silent/SilentOtExtReceiver.h"; do
    grep -Fq -- "$header" matrix.d
done
if grep -Fq -- "$mp/deps/" matrix.d ||
        grep -Eq '(^|[[:space:]])/usr/include/(boost/|sodium(\.h|/))' matrix.d; then
    printf '%s\n' 'Unexpected Boost, system Sodium or MP-SPDZ submodule header.' >&2
    exit 1
fi
readelf -h matrix.o > elf-header.txt
grep -Eq 'Type:[[:space:]]+REL \(Relocatable file\)' elf-header.txt
nm -C --undefined-only matrix.o > unresolved.txt
for symbol in SoftSpokenMalOtSender SoftSpokenMalOtReceiver SilentOtExtSender SilentOtExtReceiver; do
    grep -Eq "[[:space:]]U (vtable for osuCrypto::${symbol}$|osuCrypto::${symbol}::)" unresolved.txt
done
sha256sum -- matrix.o
printf '%s\n' 'MP_SPDZ_MATRIX_OBJECT_OK (compile only; unresolved symbols have not been linked)'
