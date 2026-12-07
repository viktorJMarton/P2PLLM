#!/usr/bin/env bash
# Exact fetch-off Linux configure and archive build of the lower OT dependency subset.
set -euo pipefail

if [[ $# != 3 ]]; then
    echo "Usage: bash tools/probe_mascot_ot_lower_build.sh <verified checkout root> <pinned cmake> <new scratch directory>" >&2
    exit 2
fi
project="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
sources="$(realpath -e -- "$1")"
cmake="$(realpath -e -- "$2")"
scratch="$(realpath -m -- "$3")"
[[ "$sources" != / && "$scratch" != / && "$scratch/" != "$sources/"* &&
    "$sources/" != "$scratch/"* && "$scratch/" != "$project/"* ]]
[[ -f "$cmake" && -x "$cmake" ]]
cmake_sha=57452fa01ed0f69552c06d3e25edd0d9375347b982dfb709393526cb45396d6b
[[ "$(sha256sum -- "$cmake" | cut -d ' ' -f1)" == "$cmake_sha" ]]
python3 "$project/tools/check_mascot_ot_sources.py" "$sources"
umask 077
mkdir -- "$scratch"
cd -- "$scratch"
timeout -k 2s 20s /usr/bin/cc -std=c17 -O2 -Wall -Wextra -Werror \
    "$project/tools/socket_deny_build.c" -o "$scratch/socket-deny"

base=(-G "Unix Makefiles" -DCMAKE_C_COMPILER=/usr/bin/cc -DCMAKE_CXX_COMPILER=/usr/bin/c++
      -DCMAKE_MAKE_PROGRAM=/usr/bin/make -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=OFF
      -DFETCHCONTENT_FULLY_DISCONNECTED=ON -DFETCHCONTENT_UPDATES_DISCONNECTED=ON
      -DCMAKE_FIND_PACKAGE_NO_PACKAGE_REGISTRY=ON -DCMAKE_FIND_PACKAGE_NO_SYSTEM_PACKAGE_REGISTRY=ON
      -DCMAKE_FIND_USE_CMAKE_ENVIRONMENT_PATH=OFF -DCMAKE_INSTALL_PREFIX="$scratch/stage")

configure() {
    local phase=$1; shift
    timeout -k 2s 45s "$scratch/socket-deny" "$cmake" --trace-expand --trace-format=json-v1 \
        --trace-redirect="$scratch/$phase.trace" "$@" >"$scratch/$phase.log" 2>&1
    python3 "$project/tools/check_mascot_ot_trace.py" "$scratch/$phase.trace" "$scratch" "$phase"
}
configure function-config -S "$sources/function2" -B "$scratch/function2" "${base[@]}"
# Explicit, scratch-only header/config staging. Keep the staging script traceable.
configure function-stage -P "$scratch/function2/cmake_install.cmake"
configure macoro-config -S "$sources/macoro" -B "$scratch/macoro" "${base[@]}" \
    -DMACORO_FETCH_AUTO=OFF -DMACORO_FETCH_OPTIONAL=OFF -DMACORO_FETCH_VARIANT=OFF \
    -DMACORO_OPTIONAL_LITE=OFF -DMACORO_VARIANT_LITE=OFF -DMACORO_CPP_VER=20 \
    -DMACORO_TESTS=OFF -DMACORO_INSTALL_THIRDPARTY=OFF -DMACORO_NO_SYSTEM_PATH=ON
configure coproto-config -S "$sources/coproto" -B "$scratch/coproto" "${base[@]}" \
    -DCOPROTO_FETCH_AUTO=OFF -DCOPROTO_FETCH_SPAN=OFF -DCOPROTO_FETCH_MACORO=OFF \
    -DCOPROTO_FETCH_FUNCTION2=OFF -DCOPROTO_FETCH_BOOST=OFF -DCOPROTO_ENABLE_BOOST=OFF \
    -DCOPROTO_ENABLE_SPAN=OFF -DCOPROTO_ENABLE_OPENSSL=OFF -DCOPROTO_NO_SYSTEM_PATH=ON \
    -DCOPROTO_CPP_VER=20 -DCOPROTO_BUILD_DIR="$scratch/coproto" -DCOPROTO_STAGE="$scratch/stage" \
    -Dmacoro_DIR="$scratch/macoro/macoro" -Dfunction2_DIR="$scratch/stage/lib/cmake/function2" \
    -DCMAKE_PREFIX_PATH="$scratch/stage;$scratch/macoro/macoro"

for target in macoro coproto; do
    timeout -k 2s 120s "$scratch/socket-deny" "$cmake" --build "$scratch/$target" \
        --target "$target" --parallel 2 --verbose >"$scratch/$target-build.log" 2>&1
    archive="$scratch/$target/$target/lib$target.a"
    [[ -s "$archive" ]]
    /usr/bin/ar t "$archive"
    sha256sum -- "$archive"
done
python3 "$project/tools/check_mascot_ot_sources.py" "$sources"
printf '%s\n' 'Static archives only: no libOTe, MP-SPDZ, protocol run or privacy evidence.'
