# WORK-0005 evidence

No cooperative backend implementation or security evidence yet.

## Desktop privacy capability preflight (2026-12-08)

WORK-0005 iteration 97, `goal-privacy-cli-preflight-20261208`; base
`a5ef5c2fbcf7280eaca58681c4c2a2cdf17609b7`. This small local slice applies
[ADR-003](../../docs/decisions/ADR-003-privacy-gate.md) before any backend
integration. It does not implement cooperative AI and does not change the
approved profile registry.

```sh
p2p-node privacy check compute
p2p-node privacy check learning
```

For either capability the current policy returns exit 3 and exactly one
v1 JSON line with `status: "unavailable"` and
`error: "PRIVACY_PROFILE_UNAVAILABLE"`. Exit 2 is malformed command usage.
The command accepts only the two literal capability names, not an input,
job, file, model, peer, or privacy override. It uses the same pure core
capability check as the unavailable request stubs. The existing `status`
command is unchanged. Nothing is submitted and no local fallback runs.

On Linux x86-64, Rust 1.88.0, `cargo test --locked --offline -p p2p-node-cli`
exited 0 (eight tests including six CLI subprocess scenarios). Both command
invocations returned exit 3 and the expected JSON under the existing
`socket_deny_build.c` wrapper, starting in a fresh empty directory which
remained empty. This is observed offline CLI behavior, not a system security
sandbox claim. No protected runtime, Android/peer session, personal input,
or independent/qualified review was involved.

The first Rust profile invocation stopped before lint because the pinned
toolchain lacked Clippy. Restored that exact Rust 1.88.0 component with
rustup, then reran the profiles with frozen source and offline Cargo.
The workspace also needed registry packages missing from the cache; a
`cargo fetch --locked` completed without changing dependency versions.
