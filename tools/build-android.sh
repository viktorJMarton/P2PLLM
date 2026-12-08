#!/usr/bin/env bash
set -euo pipefail

repo_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$repo_dir"

native_only=false
case "${1:-}" in
  --native-only) native_only=true; shift ;;
  "") ;;
esac
if (( $# != 0 )); then
  echo "Usage: tools/build-android.sh [--native-only]" >&2
  exit 2
fi

if [[ -z "${ANDROID_NDK_HOME:-}" || ! -d "$ANDROID_NDK_HOME" ]]; then
  echo "ANDROID_NDK_HOME must point to a local Android NDK installation" >&2
  exit 2
fi
if ! command -v cargo-ndk >/dev/null 2>&1; then
  echo "Install cargo-ndk 3.5.4 before building Android" >&2
  exit 2
fi
# Match rust-toolchain.toml without provisioning optional lint components at build time.
export RUSTUP_TOOLCHAIN=1.88.0
if [[ "$(cargo ndk --version)" != *"3.5.4"* ]]; then
  echo "Expected cargo-ndk 3.5.4" >&2
  exit 2
fi
if [[ "$native_only" == false && ! -x android/gradlew ]]; then
  echo "Android Gradle wrapper is missing or not executable" >&2
  exit 2
fi

# Match minSdk and the ExecuTorch JNI toolchain. Package the library only.
cargo ndk -t arm64-v8a --platform 26 -o android/app/src/main/jniLibs \
  build --release --locked --lib -p p2p-android-bridge
if [[ "$native_only" == true ]]; then
  exit 0
fi
cd android
# The SDK must be provisioned explicitly; Gradle must not install missing SDK packages.
./gradlew --no-daemon -Pandroid.builder.sdkDownload=false :app:assembleDebug
