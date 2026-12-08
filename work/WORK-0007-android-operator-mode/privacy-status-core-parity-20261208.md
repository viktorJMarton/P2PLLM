# Android privacy status uses the shared readiness gate

WORK-0007 iteration 98; `goal-android-privacy-status-parity-20261208`.
Parent `7b6ff15f0159b7512e9eb854e539d34b416c8358`.
This is a small data-flow correction to the Rust status returned to Android:
derive both capability flags through the same pure core decision as the
[desktop preflight](../WORK-0005-private-shared-compute/evidence.md#desktop-privacy-capability-preflight-2026-12-08).
Do not derive eligibility from a parallel interpretation of the flags.
No inference, networking or training is enabled or scheduled; the empty
[approved registry](../../docs/security/privacy-profile-registry.md) remains
unchanged. No task input or peer claims cross this boundary.

The UniFFI v1 status fields and generated Kotlin interface do not change.
The status remains `network_enabled=false` and both private flags false.
This bounded Rust bridge consistency change is not an Android operator mode,
background operation, network-off control, or app UI change. There was no
authorized handset or independent review in this run.

Build verification uses pinned Rust 1.88.0 and Android NDK r27.0.12077973
API-26 aarch64 Clang as Cargo's target linker and C compiler; Cargo checks
use the unchanged workspace lock. A first offline build found unstaged
registry packages, so `cargo fetch --locked` was run before offline builds.

## Observed

- `cargo test --locked --offline -p p2p-android-bridge` exited 0; all ten
  bridge tests passed. The new parity test verified each false flag against
  the actual `PrivacyBackendUnavailable` result for its core capability.
- Existing `tools/regenerate-android-bindings.sh` exited 0 and produced the
  checked-in Kotlin file byte-for-byte, SHA-256
  `09973e4958b91f3c8e52c6f041d67abb843e53eae17a79d72f80982d5be5a535`.
  Optional ktlint was missing; the script's ordinary normalization still
  produced the exact checked-in bytes. No Kotlin lint result is implied.
- `cargo build --locked --offline --target aarch64-linux-android --lib -p
  p2p-android-bridge` exited 0. Readelf found an AArch64 shared object,
  and llvm-nm found both the v1 node-status function and its UniFFI
  checksum symbol. Observed debug library SHA-256
  `111c42f0ded8dddc9f1a5c3e9d7a5fc456d2d91328cd1892389566f928b93b5e`.
  A cross-build and symbols do not establish JVM loading or physical
  execution. No APK, device, private job, or release was run.
