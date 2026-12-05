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
