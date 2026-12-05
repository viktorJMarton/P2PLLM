# Authenticated host transport candidate

WORK-0004 development probe; not the released P2PLLM session protocol. It uses
[rust-libp2p 0.56.0](https://docs.rs/crate/libp2p/0.56.0) TCP + Noise + Yamux with
an ephemeral Ed25519 identity per process. The dialer must know the expected
PeerId; ping succeeds only for that authenticated peer. The listener serves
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
