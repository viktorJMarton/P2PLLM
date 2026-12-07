# WORK-0004 evidence

The entries below cover only the public synthetic host lab. There is no model
benchmark or authenticated/private-compute security evidence.

## Bounded concurrent host sessions, 2026-10-25

`run-20261025-protocol-concurrency-03`, Windows 11, Rust 1.88.0 and Python
3.12.0, baseline `602bd638bd6f07e38dfed282dfa37b30b6b3754b`.
Protocol owner's `cargo test -p p2p-protocol-session --offline` passed 3/3;
`cargo fmt --all`, scoped Clippy with `-D warnings`, and peer-bin build all
exited 0. Rebuilt peer SHA-256:
`78f5b4fa0d454841d430326a65733d3c39e82098eaf23ea5be362d029cce3ae1`.
Separate Python interop author ran the real-process suite with both peer and
client binary paths set; 14/14 exited 0 in 0.663 seconds. Two new cases
confirmed second-result progress with a HELLO-confirmed held first client,
and eight active held clients causing immediate ninth close, followed by
successful replacement after releasing a slot. The 14 include one earlier
primary-authored CLI subprocess case. Test source SHA-256:
`1e0b3fd22fcc6637f0d426c24369e8e2ce24df62da8acdafb67359a30418f580`.
No throughput, Linux/Android, authentication or privacy measurement follows.
Combined checks and latest-commit review remain pending at this entry.

Primary reran all 14 real-process Python interop cases, exit 0 in 0.390
seconds. Common `docs`, `workflow` and `rust` profiles under
`protocol-concurrency-20261025-001` each passed exit 0 on identical before/
after source fingerprint
`cb9c1592b5123cffc131aee412eb1ee4dfd4d53e657495f0a3a9086744dcb222`.
Docs package ran 829 checks plus agent flow; workflow ran 99 tests with two
environment skips; Rust workspace fmt, Clippy, tests and desktop build passed.
Reports: `.artifacts/checks/WORK-0004/protocol-concurrency-20261025-001/`.
Final meeting/evidence append needs refreshed docs/inventory before commit.

## Manual Rust client follow-up, 2026-10-25

`run-20261025-protocol-cli-02` on Windows 11: `rustup run 1.88.0 cargo build
-p p2p-protocol-session --bins --locked --offline` exit 0. With
`P2P_LAB_PEER_BIN=target/debug/p2p-lab-peer.exe` and
`P2P_LAB_CLIENT_BIN=target/debug/p2p-lab-client.exe`, explicit Python 3.12
`-m unittest discover -s tests/interop -p 'test_*.py' -v` passed 12/12 in
0.472 seconds, exit 0. The new process case observed the client returning
`529` for `23` through an actual loopback socket and rejecting `192.0.2.1:9`
before connect. The WindowsApps Python alias failed exit 1 before tests;
the explicit Python312 executable worked. Source is uncommitted at this point.

Common profile receipts for `protocol-cli-20261025-001` all passed, exit 0,
on identical source fingerprint
`9c3b53158da21d53ec6e9f998ccdbedfb42e5032b2a2a04a9fb33405312a0896`:
`docs` package 829 checks and agent flow; `workflow` 99 tests with two
environment skips; `rust` workspace fmt, Clippy, tests and desktop build.
Reports: `.artifacts/checks/WORK-0004/protocol-cli-20261025-001/`.

## Public synthetic loopback lab, 2026-10-25

Run `run-20261025-protocol-loopback-01`, Windows 11, Rust 1.88.0 and Python
3.12.0. Code and fixture changes are uncommitted until the final source
checkpoint. `cargo test -p p2p-protocol-session --offline` exit 0, three Rust
tests; `cargo fmt --all --check` exit 0; `cargo clippy -p
p2p-protocol-session --all-targets --offline -- -D warnings` exit 0;
`cargo build -p p2p-protocol-session --bin p2p-lab-peer --offline` exit 0.
No external dependency was added; Cargo.lock gained only the workspace package.

The independent peer command was `python -m unittest discover -s
tests/interop -p 'test_*.py' -v` with `P2P_LAB_PEER_BIN` set to the absolute
`target/debug/p2p-lab-peer.exe` path. It exited 0 with 11/11 real TCP cases
using fixed public synthetic IDs/numbers. The peer's last frozen test source
SHA-256 is `67422c01bd4422bb13c1b422f281a3715ef93b85f7596913770dd77359bb5430`;
the rebuilt executable SHA-256 observed by the testing agent is
`68f689ccf5e2c6b292e02323ed258d2e1656585584d8b7578b965c936309830c`.
Its journal contains the test chronology.
The Windows error on unread bytes after a rejected oversized frame may be
EOF or connection reset; the independent peer accepts either only after first
asserting the correct RESOURCE_LIMIT response. Its initial 8/9 run exposed this
harness assumption; a later first 11-case run exposed a fixture prefix error,
both repaired before the final 11/11 result.

The Rust owner separately sent one byte about every two seconds without LF;
Windows disconnected the session after about 30.11 seconds under the 30-second
absolute deadline. The first one-shot helper exited 1 because it did not
catch ConnectionAbortedError; the corrected helper exited 0. This is one
bounded host observation, not a production latency or availability study.
Provisional independent security review found no immediate parser blocker in
the public loopback scope; exact-commit review is pending. No model, phone,
cross-machine, authenticated transport or privacy backend execution occurred.
Final combined profile reports and commit/push receipts will be recorded after
writer freeze; an APK build is not applicable to this host-only change.

## Repeatable host verification profile, 2026-12-05 UTC

Run: goal-interop-lab-20261205. Baseline: `172ff2d1e6d321c2848dbfbdc43fbd277e260f01`.
Role: testing; persona: Skeptical behavior-focused verification engineer.
Scope: development evidence for REQ-002 and REQ-007, not their product acceptance.

On Linux x64 (Python 3.12.16; pinned rustc 1.88.0), the new `interop-lab`
profile passed: 3 Rust unit tests, target-specific binaries built with the
lock, and 14 independent Python TCP loopback cases. The workflow profile
passed with 109 passed and 2 skipped; the docs profile passed. The full
`interop` profile separately returned 2 (unavailable), as intended. No
protocol implementation or test payload changed, no remote connections were
used, and the synthetic lab does not prove authentication or privacy.

Use the documented one-command profile. Next: review the evidence gap for
disconnect/restart behavior (TEST-005); independent review of this source
change remains pending.

## Host restart boundary, 2026-12-05 UTC

Run: goal-lab-restart-20261205. Baseline: `56e593bbca5fa426ab125ac43a645a852b22626f`.
Role: testing; persona: Skeptical behavior-focused verification engineer.
Scope: TEST-005 synthetic loopback only. A task cancellation was acknowledged,
the peer process was stopped, its original TCP connection closed, and a fresh
listener returned the expected result for the same public fixture identifier.
This is intentional lab state disposal, not durable product recovery.

On Linux x64 and rustc 1.88.0, `interop-lab` reported 3 Rust unit tests and
15 independent loopback cases; the docs profile passed. No runtime source or
wire contract changed. Android, authentication, durable task replay, and
independent review remain open.

## Authenticated host transport candidate

Run: `goal-noise-host-20261205`, baseline `2657c79133bf1b6e4c2b7cefef0d00511b4c9277`.
[Isolated probe](../../experiments/p2p-noise-host/README.md): Rust 1.88.0 on
Linux x86_64, separate locked Cargo workspace, rust-libp2p 0.56.0
TCP/Noise/Yamux with ephemeral Ed25519 identities. No crate/feature change to
the existing app or plain TCP lab.

`cargo +1.88.0 build --locked --manifest-path experiments/p2p-noise-host/Cargo.toml`
exited 0. `python experiments/p2p-noise-host/check.py
experiments/p2p-noise-host/target/debug/p2p-noise-host` exited 0 in three
independent-process checks against one listener: pinned identity passes
ping, a different expected identity fails as WrongPeerId, and the actual
identity still passes on a fresh process. Only loopback was run. The listener
does not authorize incoming users or run jobs; private data is not supported.
Do not infer Android, independent implementation, app identity lifecycle, or
privacy acceptance. Independent review pending. Next verify native Android
toolchain linkage, then add a bounded allowlisted synthetic request on a
versioned stream with bilateral trust policy before a cross-device job.

## Android arm64 linkage probe

Run `goal-noise-android-20261205`, baseline `b539932890549d23495885276e6eb5784f17b623`.
On Linux x86_64, obtained the already-pinned NDK r27 (27.0.12077973).
The 663,957,918-byte Linux archive matched the size and vendor-published
SHA-1 `5e5cd517bdb98d7e0faf2c494a3041291e71bdcc` in the
[Android SDK package index](https://dl.google.com/android/repository/repository2-3.xml).
No SDK dependency or Cargo lock changed.

`bash experiments/p2p-noise-host/build-android.sh <ndk-root>` passed on Rust
1.88.0 with the `aarch64-linux-android` target. Result: 3,289,224 bytes,
SHA-256 `6f6607ed77d93ba5990aef2cc51e4ec10259911e30e8ef78982bfb30ee056b22`.
NDK readelf and the host file classifier reported an AArch64 PIE for API 26,
with `/system/bin/linker64` as its program interpreter. Bash syntax check
passed; a wrong NDK revision was rejected with exit 2, before Cargo ran.

The executable is a lab client, not an APK or app integration. No physical
Android/ADB device was attached to this run. Follow the [device probe
instructions](../../experiments/p2p-noise-host/README.md#android-arm64-linkage-and-physical-device-probe)
for the first authorized handset-to-Linux ping; record both accepted and
mismatched PeerId outcomes. The versioned synthetic job and bilateral
authorization policy remain separate work.

## Bilaterally pinned synthetic job

Run `goal-noise-square-20261205`, baseline `1e818890fdac8d7cc478c24e32b4f0a3dfe4b012`.
The [isolated lab](../../experiments/p2p-noise-host/README.md#one-synthetic-job-with-two-pinned-identities)
uses Noise peer IDs pinned at both endpoints and opens a separate versioned
request stream. The only job is a bounded public integer square, with a
fixed-size codec; no model, prompt, key export, or private input path exists.

Linux x86_64, Rust 1.88.0: locked tests passed 2/2; locked build and old
ping test passed. The new subprocess check rejected a non-allowlisted identity
and returned 49 for the explicitly allowed client in 25 consecutive trials.
An initial repetition exposed a response lost when the server exited directly
after ResponseSent (client saw ConnectionClosed). The server now polls the
connection until that client disconnects, with a hard 30 s bound. Successful
client output, not the server's ResponseSent event, is the evidence of delivery.

The new binary cross-linked with NDK 27.0.12077973 for Android arm64/API 26,
SHA-256 `b9f059a2f334e65784ddbad8ba0b380bc650a432ed8ddb726cd6d2361f290966`.
Only local Linux processes and Android linkage were observed. No Android run,
product pairing, independent peer conformance, private processing, or
independent code review is claimed. Next: use the same binary on a real
Android/Linux lab pair, and design reviewed pairing and resource policy before
app integration.


## Synthetic LAN address boundary

Run `goal-noise-lan-guard-20261206`, parent
`0276c89aedccbaeb23d34ce39318381f44cc3d6e`. The two square commands
require exact IPv4/TCP multiaddresses: incoming interface and target
must be loopback or RFC1918, and only the listener may use port 0.
The pairing reader consumes at most 513 bytes and rejects more
than 512. The pinned-identity rules and fixed public task are unchanged.

Rust 1.88.0 offline lock build, format check and four unit tests
passed. The independent ping client still accepted the exact peer,
rejected a different ID and accepted a clean retry. On Linux x86_64
25 independent process trials each rejected off-LAN listen and dial
before network setup, denied an unlisted client's request, and
verified that the trusted client got 49. Server success alone is
not the oracle. The offline locked NDK r27 API-26 cross-link passed:
AArch64 dynamic executable using `/system/bin/linker64`, with SHA-256
`1a2c799b6d8a118cae74c40152795d7d3efcd83abe0d4f77decf9cd8a0514fda`.
No phone, Android execution, release app, or independent review.
The address check limits input shape, not who operates a LAN or how
it is routed. Continue with the authorized Android/Linux pair only.

### Selected Android/Linux pair preparation

[Offline two-endpoint plan](noise-android-pair-preflight-20261207.md) checks
selected interface/subnet, USB serial syntax, Android ABI/API and both binary
digests before printing any scoped command. The exact Android cross-build SHA
was reproduced. Planner positive and rejected scenarios only used synthetic
endpoint metadata; neither staged executable was run. Hardware and exact
revision review remain pending.

### Typed denial receipt producer

[Local listener marker](noise-local-denial-marker-20261207.md) distinguishes a
real allowlist refusal from a generic close in the synthetic Linux lab.
The previous exact-pair pins remain immutable. No Android execution.

[Marker-v2 exact-pair profile](noise-marker-v2-pair-20261207.md) keeps the
new binary identities separate from the legacy plan and prevents an old
physical report from claiming the new marker gate. Phone run not performed.
