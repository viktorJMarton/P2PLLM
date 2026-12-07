#!/usr/bin/env bash
# Configure only. Build-time package/source restoration stays separate.
set -euo pipefail
if [[ $# != 5 ]]; then
    echo "Usage: $0 SOURCE_ROOT PINNED_CMAKE LIBDIVIDE_CHECKOUT PINNED_SODIUM_DEB NEW_SCRATCH" >&2
    exit 2
fi
project="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
sources="$(realpath -e -- "$1")"
cm="$(realpath -e -- "$2")"
libdivide="$(realpath -e -- "$3")"
deb="$(realpath -e -- "$4")"
s="$(realpath -m -- "$5")"
[[ "$sources" != / && "$s" != / && "$sources/" != "$s/"* &&
    "$s/" != "$sources/"* && "$s/" != "$project/"* && "$s/" != "$libdivide/"* ]]
python3 "$project/tools/check_mascot_ot_sources.py" "$sources"
nested="$sources/libOTe2/cryptoTools"
[[ "$(git -C "$nested" rev-parse --show-toplevel)" == "$nested" ]]
[[ "$(git -C "$nested" rev-parse HEAD)" == f70175e0cbd36b808475c0c1bbf585304e43d3d0 ]]
[[ "$(git -C "$nested" rev-parse 'HEAD^{tree}')" == bea58bb169f6c628d2a1d012928de2c0d2408a35 ]]
[[ -z "$(git -C "$nested" status --porcelain --ignored=matching --untracked-files=all)" ]]
[[ "$(sha256sum -- "$nested/cmake/cryptoToolsDepHelper.cmake" | cut -d ' ' -f1)" == 694fe54862b6edb4b3656962a638e3785dd554aadd8abce5f2d4ebc68d145c76 ]]
[[ "$(sha256sum -- "$sources/libOTe2/cmake/libOTePreamble.cmake" | cut -d ' ' -f1)" == 45dfd150bc6cba105709284e74264ecde1e149bff7b3ca0266efc727273b3552 ]]
umask 077
mkdir -- "$s"
cd -- "$s"
bash "$project/tools/probe_mascot_sodium_static.sh" "$deb" "$s/sodium"
python3 "$project/tools/stage_mascot_libdivide.py" "$libdivide" "$s/ld"
bash "$project/tools/probe_mascot_ot_lower_build.sh" "$sources" "$cm" "$s/lower"
b="$s/libote-build"
sod="$s/sodium/stage/usr"
timeout -k 2s 50s "$s/lower/socket-deny" "$cm" --trace-expand --trace-format=json-v1 \
 --trace-redirect="$b.trace" -S "$sources/libOTe2" -B "$b" \
 -G 'Unix Makefiles' -DCMAKE_C_COMPILER=/usr/bin/cc -DCMAKE_CXX_COMPILER=/usr/bin/c++ \
 -DLIBOTE_BUILD_DIR="$b" -DCMAKE_MAKE_PROGRAM=/usr/bin/make -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=OFF \
 -DCMAKE_INSTALL_PREFIX="$s/stage" -DFETCHCONTENT_FULLY_DISCONNECTED=ON -DFETCHCONTENT_UPDATES_DISCONNECTED=ON \
 -DCMAKE_FIND_PACKAGE_NO_PACKAGE_REGISTRY=ON -DCMAKE_FIND_PACKAGE_NO_SYSTEM_PACKAGE_REGISTRY=ON \
 -DCMAKE_FIND_USE_CMAKE_ENVIRONMENT_PATH=OFF \
 -DFETCH_AUTO=OFF -DFETCH_LIBDIVIDE=OFF -DFETCH_COPROTO=OFF -DFETCH_SODIUM=OFF \
 -DFETCH_RELIC=OFF -DFETCH_GMP=OFF -DFETCH_BOOST=OFF -DFETCH_SPAN_LITE=OFF -DFETCH_BITPOLYMUL=OFF \
 -DENABLE_COPROTO=ON -DENABLE_SODIUM=ON -DSODIUM_MONTGOMERY=OFF -DENABLE_RELIC=OFF -DENABLE_GMP=OFF \
 -DENABLE_OPENSSL=OFF -DENABLE_BOOST=OFF -DENABLE_SPAN_LITE=OFF \
 -DENABLE_CIRCUITS=OFF -DENABLE_NET_LOG=OFF -DENABLE_WOLFSSL=OFF \
 -DENABLE_SSE=ON -DENABLE_AVX=OFF -DENABLE_AVX2=OFF -DENABLE_AVX512=OFF -DENABLE_BMI2=OFF \
 -DENABLE_PORTABLE_AES=ON -DLIBOTE_STD_VER=20 -DNO_SYSTEM_PATH=ON \
 -DENABLE_SOFTSPOKEN_OT=ON -DENABLE_SILENTOT=ON -DENABLE_BITPOLYMUL=OFF -DENABLE_SILENT_VOLE=OFF \
 -DENABLE_MRR_TWIST=OFF -DENABLE_MOCK_OT=OFF \
 -DCOPROTO_FETCH_AUTO=OFF -DCOPROTO_FETCH_MACORO=OFF -DCOPROTO_FETCH_FUNCTION2=OFF \
 -DCOPROTO_FETCH_BOOST=OFF -DCOPROTO_FETCH_SPAN=OFF -DCOPROTO_NO_SYSTEM_PATH=ON \
 -DMACORO_FETCH_AUTO=OFF -DMACORO_FETCH_OPTIONAL=OFF -DMACORO_FETCH_VARIANT=OFF -DMACORO_NO_SYSTEM_PATH=ON \
 -Dcoproto_DIR="$s/lower/coproto/coproto" -Dmacoro_DIR="$s/lower/macoro/macoro" \
 -Dfunction2_DIR="$s/lower/stage/lib/cmake/function2" \
 -DCMAKE_PREFIX_PATH="$s/lower/stage;$s/lower/macoro/macoro;$s/lower/coproto/coproto" \
 -DSODIUM_INCLUDE_DIRS:PATH="$sod/include" -DSODIUM_LIBRARIES:FILEPATH="$sod/lib/x86_64-linux-gnu/libsodium.a" \
 -DLIBDIVIDE_INCLUDE_DIRS:PATH="$s/ld/include" >"$b.log" 2>&1
modules="$(realpath -e -- "$(dirname -- "$cm")/../share/cmake-3.31/Modules")"
python3 "$project/tools/check_mascot_libote_config.py" "$s" "$sources/libOTe2" "$modules"
[[ -z "$(git -C "$nested" status --porcelain --ignored=matching --untracked-files=all)" ]]
python3 "$project/tools/check_mascot_ot_sources.py" "$sources"
