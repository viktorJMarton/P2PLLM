# Typed listener denial marker

Run: `goal-noise-listener-denial-marker-20261207` (iteration 70).
Parent: `69ae2f1d315a07789796fe1d2b7202317f5cd071`. G69-Q3/Q6.

The isolated listener now prints a constant local
`UNLISTED_IDENTITY_DENIED` line at most once per listener. The event must
be libp2p swarm's inbound `ListenError::Denied` with typed
`allow_block_list::NotAllowed`; no generic error strings are parsed.
The pinned swarm 0.47.1 established-inbound branch attaches the authenticated
peer before propagating that behavior denial. Allow-block-list 0.6.0 performs
its enforcement at that callback. The log does not include that identity,
address or the underlying error. No wire protocol, allowlist, handling,
timeout or client behavior changed. The marker is not a trusted-party proof:
only an operator isolating the trial to the declared endpoints can attribute
that marker to the intended negative attempt.

Verification uses Rust 1.88.0 and locked, cached dependencies on Debian Linux
x86-64 kernel 6.18.64, with a separate Android NDK r27 API-26 cross-build.
The code-path check restricts itself to already authorized local processes
on one explicit ephemeral loopback port per run: raw TCP close without
authentication yields no marker, two distinct unlisted fixture identities
obtain no result and yield one exact marker, and the trusted identity
still returns 49 with clean listener exit. No phone, ADB, service, network
discovery, personal data or production app was involved.

The old Android pair planner and receipt checker still pin the earlier
artifacts and were not repointed here. Do not mix the builds or backfill
observations. Next: bind a reviewed exact pair and run clean new sessions
(known before, one deliberate unlisted, known after) on an authorized
physical Android/Linux pair using the same scoped route. The negative
listener may remain active until its bounded timeout after emitting the
marker. A timeout without typed marker is inconclusive. The optional
marker is not handset compatibility, app integration, private computation
or independent review. WIP branch only.

## Observed commands and artifacts

- `cargo +1.88.0 fmt --all -- --check`: exit 0.
- `cargo +1.88.0 test --locked --offline`: exit 0; 4 passed.
- `cargo +1.88.0 build --locked --offline --release`: exit 0. Linux release
  SHA-256 `5a014e3b62f5f71f81dc01a52da5a54e3b3c2c0ee1723158ef2147f174d0b847`.
- `python check-square.py ./target/release/p2p-noise-host`: 5/5 exit 0
  with typed denial, pre-network address rejection and trusted square 49.
- `CARGO_NET_OFFLINE=true bash build-android.sh <installed-pinned-NDK>`:
  exit 0, AArch64, interpreter `/system/bin/linker64`. Android release
  SHA-256 `1087dd223a61130b5d0fa7c1f7872feabade4d64c6262614254cba121a4cdcd3`.
- `experiments/p2p-noise-host/src/square.rs` SHA-256
  `06548432cd73a86df783ab49fd3519bab729e24fb1a0b0bab3660b0eadbc0990`.

Iteration 71 adds a separate [marker-v2 plan and receipt](noise-marker-v2-pair-20261207.md);
the old artifact identities did not change.
