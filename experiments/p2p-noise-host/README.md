# Authenticated host transport candidate

WORK-0004 development probe; not the released P2PLLM session protocol. It uses
[rust-libp2p 0.56.0](https://docs.rs/crate/libp2p/0.56.0) TCP + Noise + Yamux with
an ephemeral Ed25519 identity per process. The dialer must know the expected
PeerId; ping succeeds only for that authenticated peer. The original `listen` mode serves
only ping, not tasks, and does not authorize application users. No plaintext
fallback is present. The experimental lockfile is independent of the app.

From this directory on Linux:

```text
cargo +1.88.0 build --locked
python check.py ./target/debug/p2p-noise-host
```

For two authorized lab hosts on the same private network, run `listen` with
the server's private address as a multiaddress such as
`/ip4/192.168.1.10/tcp/4100`; convey the printed PeerId to the other operator
through an already trusted channel. Before the listener exits after 20
seconds, run `probe <server-multiaddr> <expected-peer-id>` from the client.
Do not infer trust from discovery or from a PeerId supplied by an unknown
endpoint. Do not expose this temporary listener on the public Internet.
Only the Linux loopback process check is evidenced here; Android build and
a cross-device run are not yet observed.

## Android arm64 linkage and physical-device probe

The Android cross-build uses the app's NDK revision and minimum API 26, with
Rust 1.88.0 and the same locked candidate. On a Linux x86_64 build host with
the installed NDK 27.0.12077973:

```text
rustup target add --toolchain 1.88.0 aarch64-linux-android
bash build-android.sh /path/to/ndk/27.0.12077973
```

The script verifies the resulting arm64 executable and Android dynamic
linker. It does not create an APK or add network permissions to the app.
To test on an authorized Android phone and Linux host on the same private
network, transfer the binary to the phone with ADB and run it as a client:

```text
adb push target/android-probe/aarch64-linux-android/release/p2p-noise-host /data/local/tmp/p2p-noise-host
adb shell chmod 700 /data/local/tmp/p2p-noise-host
adb shell /data/local/tmp/p2p-noise-host probe <linux-multiaddr> <trusted-linux-peer-id>
```

Transfer the installed binary before starting the bounded Linux listener.
A successful ping must name the expected PeerId; repeat using an unrelated
PeerId and require rejection. Do not send jobs or private inputs to this
probe. Record the device ABI/API and result separately from the build.

## One synthetic job with two pinned identities

The separate `/p2pllm/dev-square/1` protocol runs one square of an unsigned
integer in 0–10,000. It uses exactly two request bytes and four response bytes
in network order, rejecting truncation, trailing bytes, and out-of-range
input. Both processes are given the other's exact PeerId via local standard
input and reject other identities. There is no automatic trust on first use,
persistent key store, discovery, plaintext fallback, or arbitrary work payload.
This is a fixed lab fixture, not the RFC-0001 application protocol.

```text
cargo +1.88.0 test --locked
cargo +1.88.0 build --locked
python check-square.py ./target/debug/p2p-noise-host
```

For two authorized lab devices on a private network, start
`square-listen <private-multiaddr>` on Linux and
`square-probe 7` on Android. Each prints a fresh public `PEER` ID before
network I/O. Enter the Android ID on the server's standard input. After the
server prints `READY`, enter the server ID and reachable multiaddress
separated by one space on the phone's standard input. Verify the IDs through
an already trusted channel. The server window is 30 seconds; it handles one
job. Expected client output: `SQUARE_OK 49`. Record the device result
distinctly from the cross-build and the Linux process tests.

The updated listener emits `UNLISTED_IDENTITY_DENIED` only for the typed
inbound allowlist rejection after Noise authenticates an identity. It logs
no identity or address in that marker and emits it at most once per listener.
The marker is local, not a wire response; it does not stop the listener. A
plain TCP close, other transport error, or absence of a marker is not a
confirmed identity refusal. Keep the trial isolated: the marker cannot say
which connection caused the refusal if another unlisted client is present.

For the square modes, use exact `/ip4/<address>/tcp/<port>` only.
Both listen and dial accept explicit loopback or RFC1918 IPv4.
The listener may use port 0 for an ephemeral test port, but the client
must dial the concrete port from `READY`. Wildcard, public, link-local,
DNS, IPv6 and extended multiaddresses are not accepted in this lab.
The pairing line consumes at most 513 bytes and rejects more than
512; the limit includes any line ending. This is intentionally narrow
for a private-network test, not a discovery rule, firewall, or proof
of peer trust. Use only a verified mutually authorized device pair.
The original ping probe's address rules are unchanged.

### Offline command plan for a dedicated Android/Linux pair

Use the [preflight procedure](../../work/WORK-0004-session-conformance/noise-android-pair-preflight-20261207.md)
to prepare the square-only run with exact binaries, one selected local
interface and one operator-selected USB ADB serial. The planner prints
commands; it does not run them, find peers, detect devices or authorize the
pair. Keep the plan and all real addresses, serials and PeerIds local. This
procedure does not apply to the stock ping commands above.
