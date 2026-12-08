#!/usr/bin/env bash
# Build the pinned Android static runtime package from explicitly staged inputs.
# No SDK download, terms acceptance, model execution or APK assembly.
set -euo pipefail

if [[ $# != 6 ]]; then
    echo "Usage: $0 EXECUTORCH_SOURCE NEW_INSTALL_DIR FULL_NDK HOST_TOOLS EXPORT_VENV KLEIDIAI_ZIP" >&2
    exit 2
fi
if [[ "$(uname -s -m)" != "Linux x86_64" ]]; then
    echo "Linux x86_64 host required" >&2
    exit 2
fi
src="$(realpath -e -- "$1")"
out="$(realpath -m -- "$2")"
ndk="$(realpath -e -- "$3")"
host="$(realpath -e -- "$4")"
venv="$(realpath -e -- "$5")"
kleidi="$(realpath -e -- "$6")"
cmake="$host/cmake/bin/cmake"
ninja="$host/ninja/ninja"
python="$venv/bin/python"
flatc="$venv/lib/python3.12/site-packages/executorch/data/bin/flatc"
flatcc="$src/third-party/flatcc/bin/flatcc"
ndk_toolchain="$ndk/build/cmake/android.toolchain.cmake"

reject() { echo "$1" >&2; exit 2; }
verify_hash() {
    local expected="$1" file="$2" found
    [[ -f "$file" ]] || reject "Required pinned build input missing"
    found="$(sha256sum -- "$file")"
    [[ "${found%% *}" == "$expected" ]] || reject "Pinned build input hash mismatch"
}
[[ ! -e "$2" && ! -L "$2" && ! -e "$out" ]] || reject "Install directory must be new"
case "$out/" in
    "$src/"*) reject "Install directory must not be inside the source checkout";;
esac
[[ "$(git -C "$src" rev-parse HEAD)" == 3b60683923245cf472b7323426920e15623ba361 ]] || reject "ExecuTorch revision mismatch"
[[ -z "$(git -C "$src" status --porcelain --untracked-files=normal)" ]] || reject "ExecuTorch checkout is not clean"
links="$(git -C "$src" submodule status --recursive)"
if grep -Eq '^[+U]' <<< "$links"; then
    reject "ExecuTorch submodule revision mismatch"
fi
required=(
    third-party/gflags third-party/json third-party/flatbuffers third-party/flatcc third-party/ao third-party/pocketfft
    kernels/optimized/third-party/eigen
    backends/xnnpack/third-party/{FP16,FXdiv,XNNPACK,cpuinfo,pthreadpool}
    extension/llm/tokenizers
    extension/llm/tokenizers/third-party/{abseil-cpp,json,pcre2,re2,sentencepiece}
)
for submodule in "${required[@]}"; do
    grep -Eq "^ [0-9a-f]{40} $submodule( |$)" <<< "$links" || reject "Required ExecuTorch submodule not initialized"
done
for tool in "$cmake" "$ninja" "$python" "$flatc" "$flatcc"; do
    [[ -x "$tool" && -f "$tool" ]] || reject "Required Linux host build tool missing"
done
verify_hash 22c1f80acd4a272be56b108b97320197046f407412757d3651c098327ea59a60 "$ndk_toolchain"
verify_hash e4bbd573da16ee5dd5ba35f352f26af517457bab8ce7fe4a0880980143d081a2 "$flatc"
verify_hash b147799b94c51f5e57492930bfd9e5294fb7ffe44fee1dbcd3f8048adeedd5e3 "$kleidi"
[[ "$(grep -E '^Pkg\.Revision[[:space:]]*=' "$ndk/source.properties")" == "Pkg.Revision = 27.0.12077973" ]] || reject "NDK revision mismatch"

jobs="${P2P_BUILD_JOBS:-2}"
[[ "$jobs" =~ ^([1-9]|1[0-6])$ ]] || reject "P2P_BUILD_JOBS must be 1 through 16"
mkdir -p -- "$(dirname -- "$out")"
mkdir -- "$out"
# Verify the entire upstream ZIP first; no dynamic dependency download.
unzip -q "$kleidi" -d "$out"
mv -- "$out/kleidiai-b87ef9c94f45f11c81a6b1fdaed1b2b45ea58c0c" "$out/kleidiai-source"
export PATH="${ninja%/*}:${cmake%/*}:$PATH"
"$cmake" -S "$src" -B "$out" -G Ninja "-DCMAKE_MAKE_PROGRAM=$ninja" \
    -DCMAKE_BUILD_TYPE=Release "-DCMAKE_INSTALL_PREFIX=$out" "-DCMAKE_TOOLCHAIN_FILE=$ndk_toolchain" \
    -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-26 -DANDROID_STL=c++_shared \
    -DCMAKE_POSITION_INDEPENDENT_CODE=ON -DEXECUTORCH_BUILD_SHARED=OFF -DBUILD_SHARED_LIBS=OFF -DBUILD_TESTING=OFF \
    -DFETCHCONTENT_FULLY_DISCONNECTED=ON -DEXECUTORCH_BUILD_EXECUTOR_RUNNER=OFF -DEXECUTORCH_BUILD_ANDROID_JNI=OFF -DEXECUTORCH_BUILD_DEVTOOLS=OFF \
    -DEXECUTORCH_PAL_DEFAULT=android -DEXECUTORCH_ENABLE_LOGGING=ON -DEXECUTORCH_LOG_LEVEL=Error \
    "-DPYTHON_EXECUTABLE=$python" "-DFLATC_EXECUTABLE=$flatc" "-DFLATCC_EXECUTABLE=$flatcc" \
    -DEXECUTORCH_BUILD_EXTENSION_DATA_LOADER=ON -DEXECUTORCH_BUILD_EXTENSION_FLAT_TENSOR=ON \
    -DEXECUTORCH_BUILD_EXTENSION_MODULE=ON -DEXECUTORCH_BUILD_EXTENSION_TENSOR=ON \
    -DEXECUTORCH_BUILD_EXTENSION_NAMED_DATA_MAP=ON -DEXECUTORCH_BUILD_EXTENSION_LLM=ON \
    -DEXECUTORCH_BUILD_EXTENSION_LLM_RUNNER=ON -DEXECUTORCH_BUILD_XNNPACK=ON \
    -DEXECUTORCH_BUILD_CPUINFO=ON -DEXECUTORCH_BUILD_PTHREADPOOL=ON \
    -DEXECUTORCH_XNNPACK_ENABLE_KLEIDI=ON -DEXECUTORCH_BUILD_PORTABLE_OPS=ON \
    -DEXECUTORCH_BUILD_KERNELS_OPTIMIZED=ON -DEXECUTORCH_BUILD_KERNELS_QUANTIZED=ON \
    -DEXECUTORCH_BUILD_KERNELS_LLM=ON "-DKLEIDIAI_SOURCE_DIR=$out/kleidiai-source" \
    -DSUPPORT_REGEX_LOOKAHEAD=ON
"$cmake" --build "$out" --target install --parallel "$jobs"
[[ -f "$out/lib/cmake/ExecuTorch/executorch-config.cmake" ]] || reject "ExecuTorch package config missing after install"
[[ -s "$out/lib/cmake/tokenizers/tokenizers-config.cmake" ]] || reject "Target tokenizer package config missing"
[[ -f "$out/third-party/gflags/gflags-config.cmake" ]] || reject "Target gflags package config missing"
