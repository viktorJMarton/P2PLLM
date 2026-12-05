#!/usr/bin/env bash
# Build the isolated command-line probe, not the application APK.
set -euo pipefail

if [[ $# != 1 ]]; then
    echo "Usage: bash build-android.sh <installed-linux-ndk-r27-directory>" >&2
    exit 2
fi
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
ndk="$(cd -- "$1" && pwd)"
toolchain="$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin"
clang="$toolchain/aarch64-linux-android26-clang"
if ! grep -Eq '^Pkg\.Revision[[:space:]]*=[[:space:]]*27\.0\.12077973[[:space:]]*$' "$ndk/source.properties" ||
    [[ ! -x "$clang" || ! -x "$toolchain/llvm-ar" || ! -x "$toolchain/llvm-readelf" ]]; then
    echo "Expected Android NDK 27.0.12077973 (Linux x86_64) with API 26 arm64 tools." >&2
    exit 2
fi

export CARGO_TARGET_AARCH64_LINUX_ANDROID_LINKER="$clang"
export CC_aarch64_linux_android="$clang"
export AR_aarch64_linux_android="$toolchain/llvm-ar"
# Use a dedicated output so the artifact inspected below is the one just built.
binary="$root/target/android-probe/aarch64-linux-android/release/p2p-noise-host"
cargo +1.88.0 build --locked --release --target aarch64-linux-android \
    --manifest-path "$root/Cargo.toml" --target-dir "$root/target/android-probe"
header="$("$toolchain/llvm-readelf" --file-header --program-headers "$binary")"
grep -Eq 'Machine:[[:space:]]+AArch64' <<< "$header"
grep -Fq 'Requesting program interpreter: /system/bin/linker64' <<< "$header"
sha256sum "$binary"
printf '%s\n' 'Verified Android arm64 ELF linkage; not a device execution result.'
