# Single-process link check for the scoped libOTe 2 build

WORK-0003, iteration 78, run `goal-mascot-libote-consumer-20261207`,
baseline `6cf7d52d6c3d36972ea8e1d94919088a2a576e61`. This is a separate
consumer link and local smoke, not a MASCOT process or an OT exchange.

Use the [previous pinned configure](mascot-libote-config-20261207.md) with
fresh checkouts and scratch. Build `libOTe` with that scratch's socket
guard and pinned CMake. Pass the same-run, locally trusted resulting
tree to the consumer probe, not archives obtained independently.

```sh
timeout -k 2s 220s CONFIGURED_SCRATCH/lower/socket-deny PINNED_CMAKE --build CONFIGURED_SCRATCH/libote-build --target libOTe --parallel 3
bash tools/probe_mascot_libote_consumer.sh SOURCE_ROOT CONFIGURED_SCRATCH PINNED_CMAKE NEW_LINK_SCRATCH
```

The probe rechecks the generated configuration and exact staged Sodium.
It compiles its own local C++20 consumer, checks the compiler dependency
listing for the expected generated headers and staged Sodium, and uses
explicit archives for the link. The linker map distinguishes actual object
contributions from archive arguments; Macoro's headers and archive
argument are checked separately. It checks for no dynamic Sodium
dependency. The negative control drops just the Sodium archive from the
otherwise identical inputs and expects a missing Ristretto symbol, not
an arbitrary failure.

The test constructs both sides' extension objects locally and compares
their nonzero base-OT counts. It does not generate base OTs, call send or
receive, create any peer/socket, change a profile, or use real data. The
public curve check calls the cryptoTools wrapper, not just Sodium directly.
Host compiler, standard C++ headers and system C libraries remain in use.
Neither the trace, the linker map nor the socket guard establishes a
general sandbox, device portability or privacy.

## Observed result

Debian 13.7 x86-64, GCC 14.2.0, GNU ld and pinned CMake 3.31.6.
The fresh guarded archive build and consumer probe exited zero. The
positive consumer printed exactly `LIBOTE_CONSUMER_OK`. The map
showed members from libOTe, cryptoTools, coproto and Sodium. Macoro
was supplied and its headers were consumed. There was no dynamic Sodium
entry. Without the Sodium archive, the linker rejected the same object
with a missing `crypto_scalarmult_ristretto255_base` reference.

| Same-run artifact | Observed SHA-256 |
| --- | --- |
| libOTe archive | `e8ad7a17d9eb582d3ab92ea4fe8639c79c38a56d695144a5609e56d77c52b830` |
| cryptoTools archive | `6422980eb3db3d69e5e9e1b2daf8e08916a6daae2f20c4e1ddcab73db36c66d4` |
| coproto archive | `5c3b22573426c05e160e0987b5d584de0c6aeedbb93977d79fe63346edad26d0` |
| Macoro archive | `88bda63c0864d197aaa0e8edd4e88277a72c738c8bdf4a8cbb285bd5a53fe522` |
| staged Sodium archive | `833a51696619af739e0c22f130bcdb7240bf2287f28d921c720a275c977d6eb6` |
| consumer executable | `096728477db82f9a4546fd742577ad4a491facdd8029dbf9af05f662a52ca036` |

No objects or raw logs are included in Git. These are receipts for one
build, not reproducibility claims across absolute directories. The next
dependency step is the exact MP-SPDZ consumer and its extra native
dependencies under an explicit no-retrieval build, before any approved
synthetic two-party run.
