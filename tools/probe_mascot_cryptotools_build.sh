#!/usr/bin/env bash
# Build the pinned cryptoTools static target, not a libOTe or MPC profile.
set -euo pipefail

if [[ $# != 4 ]]; then
    echo "Usage: bash tools/probe_mascot_cryptotools_build.sh <verified checkout root> <libdivide checkout> <pinned cmake> <new scratch directory>" >&2
    exit 2
fi
project="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
sources="$(realpath -e -- "$1")"
libdivide="$(realpath -e -- "$2")"
cmake="$(realpath -e -- "$3")"
scratch="$(realpath -m -- "$4")"
[[ "$sources" != / && "$libdivide" != / && "$scratch" != / &&
    "$scratch/" != "$sources/"* && "$scratch/" != "$libdivide/"* &&
    "$scratch/" != "$project/"* ]]
[[ "$(sha256sum -- "$sources/cryptoTools/thirdparty/getLibDivide.cmake" | cut -d ' ' -f1)" == 83e2b1cb3731831223712a00f405396ab3cbbe6c994bcd88d8ea3e457cea7c9b ]]
umask 077
mkdir -- "$scratch"
cd -- "$scratch"
python3 "$project/tools/stage_mascot_libdivide.py" "$libdivide" "$scratch/libdivide"
lower="$scratch/lower"
bash "$project/tools/probe_mascot_ot_lower_build.sh" "$sources" "$cmake" "$lower"

# The five reviewed fixed ISA checks are permitted within the guarded native
# configure. This host build disables optional OT dependencies such as Sodium.
timeout -k 2s 50s "$lower/socket-deny" "$cmake" --trace-expand --trace-format=json-v1 \
    --trace-redirect="$scratch/crypto.trace" -S "$sources/cryptoTools" -B "$scratch/cryptoTools" \
    -G 'Unix Makefiles' -DCMAKE_C_COMPILER=/usr/bin/cc -DCMAKE_CXX_COMPILER=/usr/bin/c++ \
    -DCMAKE_MAKE_PROGRAM=/usr/bin/make -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_INSTALL_PREFIX="$scratch/stage" -DFETCHCONTENT_FULLY_DISCONNECTED=ON \
    -DCMAKE_FIND_PACKAGE_NO_PACKAGE_REGISTRY=ON -DCMAKE_FIND_PACKAGE_NO_SYSTEM_PACKAGE_REGISTRY=ON \
    -DCMAKE_FIND_USE_CMAKE_ENVIRONMENT_PATH=OFF \
    -DFETCH_AUTO=OFF -DFETCH_LIBDIVIDE=OFF -DFETCH_COPROTO=OFF -DFETCH_SODIUM=OFF \
    -DFETCH_RELIC=OFF -DFETCH_GMP=OFF -DFETCH_BOOST=OFF -DFETCH_SPAN_LITE=OFF \
    -DENABLE_COPROTO=ON -DENABLE_SODIUM=OFF -DENABLE_RELIC=OFF -DENABLE_GMP=OFF \
    -DENABLE_OPENSSL=OFF -DENABLE_BOOST=OFF -DENABLE_SPAN_LITE=OFF \
    -DENABLE_CIRCUITS=OFF -DENABLE_NET_LOG=OFF -DENABLE_WOLFSSL=OFF \
    -DENABLE_SSE=ON -DENABLE_AVX=OFF -DENABLE_AVX2=OFF -DENABLE_AVX512=OFF -DENABLE_BMI2=OFF \
    -DCRYPTO_TOOLS_STD_VER=20 -DNO_SYSTEM_PATH=ON \
    -DCOPROTO_FETCH_AUTO=OFF -DCOPROTO_FETCH_MACORO=OFF -DCOPROTO_FETCH_FUNCTION2=OFF \
    -DCOPROTO_FETCH_BOOST=OFF -DCOPROTO_FETCH_SPAN=OFF -DCOPROTO_NO_SYSTEM_PATH=ON \
    -DMACORO_FETCH_AUTO=OFF -DMACORO_FETCH_OPTIONAL=OFF -DMACORO_FETCH_VARIANT=OFF -DMACORO_NO_SYSTEM_PATH=ON \
    -Dcoproto_DIR="$lower/coproto/coproto" -Dmacoro_DIR="$lower/macoro/macoro" \
    -Dfunction2_DIR="$lower/stage/lib/cmake/function2" \
    -DCMAKE_PREFIX_PATH="$lower/stage;$lower/macoro/macoro;$lower/coproto/coproto" \
    -DLIBDIVIDE_INCLUDE_DIRS:PATH="$scratch/libdivide/include" >"$scratch/crypto-config.log" 2>&1
modules="$(realpath -e -- "$(dirname -- "$cmake")/../share/cmake-3.31/Modules")"
python3 "$project/tools/check_mascot_ot_trace.py" "$scratch/crypto.trace" "$lower" crypto-config \
    --cmake-modules "$modules" --libdivide-include "$scratch/libdivide/include"
timeout -k 2s 120s "$lower/socket-deny" "$cmake" --build "$scratch/cryptoTools" \
    --target cryptoTools --parallel 2 --verbose >"$scratch/crypto-build.log" 2>&1
archive="$scratch/cryptoTools/cryptoTools/libcryptoTools.a"
[[ -s "$archive" ]]
find "$scratch/cryptoTools/cryptoTools/CMakeFiles/cryptoTools.dir" -type f -name '*.o.d' \
    -exec grep -Fl -- "$scratch/libdivide/include/libdivide.h" {} + >"$scratch/libdivide-depfiles"
[[ -s "$scratch/libdivide-depfiles" ]]
[[ "$(sha256sum -- "$scratch/libdivide/include/libdivide.h" | cut -d ' ' -f1)" == 4accff7eb5f817c63c7cfe340bf53bcd3aa12012ca1490cd079c51b3d23ec903 ]]
/usr/bin/ar t "$archive" | wc -l
sha256sum -- "$archive"
python3 "$project/tools/check_mascot_ot_sources.py" "$sources"
printf '%s\n' 'Scoped static archive only; no OT protocol/runtime or privacy evidence.'
