#!/usr/bin/env bash
# Single-process Linux consumer of the same-run static OT build. No protocol.
set -euo pipefail

if [[ $# != 4 || $(uname -sm) != 'Linux x86_64' ]]; then
    printf '%s\n' 'Usage: probe_mascot_libote_consumer.sh SOURCE_ROOT CONFIGURED_AND_BUILT_SCRATCH PINNED_CMAKE NEW_LINK_SCRATCH' >&2
    exit 2
fi
project="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
sources="$(realpath -e -- "$1")"
build="$(realpath -e -- "$2")"
cmake="$(realpath -e -- "$3")"
scratch="$(realpath -m -- "$4")"
[[ "$sources" != / && "$build" != / && "$scratch" != / &&
    "$scratch/" != "$sources/"* && "$scratch/" != "$build/"* && "$scratch/" != "$project/"* ]]
[[ "$(sha256sum -- "$cmake" | cut -d ' ' -f1)" == 57452fa01ed0f69552c06d3e25edd0d9375347b982dfb709393526cb45396d6b ]]
python3 "$project/tools/check_mascot_ot_sources.py" "$sources"
src="$sources/libOTe2"
nested="$src/cryptoTools"
[[ "$(git -C "$nested" rev-parse --show-toplevel)" == "$nested" ]]
[[ "$(git -C "$nested" rev-parse HEAD)" == f70175e0cbd36b808475c0c1bbf585304e43d3d0 ]]
[[ -z "$(git -C "$nested" status --porcelain --ignored=matching --untracked-files=all)" ]]
modules="$(realpath -e -- "$(dirname -- "$cmake")/../share/cmake-3.31/Modules")"
python3 "$project/tools/check_mascot_libote_config.py" "$build" "$src" "$modules"
stage="$build/sodium/stage/usr"
sodium="$stage/lib/x86_64-linux-gnu/libsodium.a"
printf '%s\n' \
    "510bd520da2545bc9cfe3060230f4dffb345f1e96ccf25b53e4b8a3d73d1984b  $stage/include/sodium.h" \
    "833a51696619af739e0c22f130bcdb7240bf2287f28d921c720a275c977d6eb6  $sodium" | sha256sum -c
ote_build="$build/libote-build"
lower="$build/lower"
ote="$ote_build/libOTe/liblibOTe.a"
crypto="$ote_build/cryptoTools/cryptoTools/libcryptoTools.a"
coproto="$lower/coproto/coproto/libcoproto.a"
macoro="$lower/macoro/macoro/libmacoro.a"
for archive in "$ote" "$crypto" "$coproto" "$macoro" "$sodium"; do
    [[ -s "$archive" && "$(realpath -e -- "$archive")" == "$archive" ]]
done

umask 077
mkdir -- "$scratch"
cd -- "$scratch"
/usr/bin/cc -std=c17 -O2 -Wall -Wextra -Werror "$project/tools/socket_deny_build.c" -o socket-deny
run() { timeout -k 2s "$1" "$scratch/socket-deny" "${@:2}"; }

run 35s /usr/bin/c++ -std=c++20 -msse4.1 -maes -mpclmul -pthread \
    -I"$ote_build" -I"$ote_build/cryptoTools" -I"$src" -I"$nested" \
    -I"$lower/coproto" -I"$sources/coproto" -I"$lower/macoro" -I"$sources/macoro" \
    -I"$lower/stage/include" -I"$build/ld/include" -I"$stage/include" \
    -MMD -MF consumer.d -c "$project/tools/mascot_libote_consumer.cpp" -o consumer.o
for header in "$ote_build/libOTe/config.h" "$ote_build/cryptoTools/cryptoTools/Common/config.h" \
              "$stage/include/sodium.h"; do
    grep -Fq -- "$header" consumer.d
done

link() {
    local output=$1; shift
    run 30s /usr/bin/c++ -pthread -Wl,--no-undefined -Wl,-Map,"$output.map" consumer.o \
        -Wl,--start-group "$@" -Wl,--end-group -o "$output"
}
link consumer "$ote" "$crypto" "$coproto" "$macoro" "$sodium"
for archive in "$ote" "$crypto" "$coproto" "$sodium"; do
    grep -Fq -- "$archive(" consumer.map
done
# Macoro's used coroutine machinery may reside entirely in its headers.
grep -Fqx -- "LOAD $macoro" consumer.map
grep -Fq -- "$sources/macoro/macoro/" consumer.d
readelf -d consumer > dynamic.txt
if grep -q 'Shared library: \[libsodium' dynamic.txt; then
    printf '%s\n' 'Unexpected dynamically loaded Sodium.' >&2
    exit 1
fi
[[ "$(run 10s "$scratch/consumer")" == LIBOTE_CONSUMER_OK ]]
if link no-sodium "$ote" "$crypto" "$coproto" "$macoro" > no-sodium.log 2>&1; then
    printf '%s\n' 'Unexpected link success without the staged Sodium archive.' >&2
    exit 1
fi
grep -Eq 'undefined reference to .*crypto_scalarmult_ristretto255_base' no-sodium.log
sha256sum -- "$ote" "$crypto" "$coproto" "$macoro" "$sodium" consumer
printf '%s\n' 'LIBOTE_CONSUMER_OK (no peer, OT exchange, MP-SPDZ or privacy evidence)'
