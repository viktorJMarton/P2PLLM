# Build the full loopback-only MP-SPDZ lab candidate

WORK-0003, iteration 85, run `goal-mascot-loopback-party-build-20261208`.
Parent `8f4f572fa4d1fd1afc68b7274b0be2913ffc5677`.

This integrates the [two loopback changes](mascot-loopback-lab-20261208.md)
into the [full guarded party build](mascot-party-build-20261208.md).
Use the pinned MP-SPDZ checkout and clean nested C ref10 checkout. Restore
[the pinned OT source subset](mascot-ot-build-sources-20261207.json), including
the nested cryptoTools checkout, pinned libdivide and pinned CMake. Before
building MASCOT, run the documented
[libOTe setup and archive build](mascot-libote-config-20261207.md) and
[ref10 probe](mascot-baseot-ref10-20261208.md). Stage the seven
[pinned Debian packages](mascot-native-staged-packages-20261207.json)
only after independently matching each archive to its locked digest.

```sh
bash tools/probe_mascot_loopback_party_build.sh \
  PRISTINE_MP OT_SOURCES CONFIGURED_AND_BUILT_OT REF10_BUILD STAGED_USR NEW_SCRATCH
```

The wrapper archives the verified upstream trees into a disposable build
copy and overlays only the two exact staged files. It checks the fixed
Sodium header, logs hashes of only the five prebuilt static inputs, and
runs the core and final Make targets sequentially with the additive
build socket guard. The two networking depfiles must identify the
compiled files in the build tree. The final loader check uses the exact
two newly measured ELF digests and verifies the pinned staged and host
libraries in list mode. These controls do not certify every transitive
compiler input or establish runtime confinement.

For runtime, the [Stage B preflight](mascot-stage-b-public-w-preflight-20261208.md)
and [loopback topology constraints](mascot-loopback-lab-20261208.md)
still apply. Do not start either party without verifying a trusted lab
environment and independent process/endpoint observations. Require
exclusive ephemeral state and the exact offline compiler artifacts,
authentication and fresh preprocessing. A linked executable or a
matching fixture alone would not satisfy the accepted-output gates or
approve a privacy profile.

## Observed

Debian 13.7 x86-64, GCC 14.2.0, GNU Make under the build guard.
The two sequential Make stages succeeded, recording 68 and 6
compiler recipes respectively and one link each. No fetch recipe was
observed. Both networking depfiles agreed with the overlaid source
paths. The initial wrapper reached its loader check but exited 2
because the guard requires an absolute Python path. With
`/usr/bin/python3`, the unchanged ELF pair passed the isolated
loader-list command (exit 0; 17 files, of which 3 staged and 13 host
plus `libSPDZ.so`). The fixed wrapper uses that absolute path.
No second full rebuild is claimed.

| Artifact | SHA-256 |
| --- | --- |
| `mascot-party.x` (29,003,240 bytes) | `007df7d03218a7997c1d2aaeeb672499b34729d273559eb4f392dc4566149d5c` |
| `libSPDZ.so` | `2e6053db632056928815b24bc521170be0601189018f7623272ae0eaffc9cf5b` |
| `Networking/ServerSocket.o` | `d9e49fc9332848ac289b57af68d3db2c3b87ecfa3d903ed38ee0da3e52fd5fcb` |
| `Networking/sockets.o` | `479e64258a9dd522b77ca83c7e2e79c4ea7090971fe12a6f952e75b714d913f7` |

An in-tree destination and a scratch checkout with additional
`CONFIG.mine` each exited 1 before output was created. Shell syntax,
docs and workflow checks passed (329 workflow tests, 4 skipped).
The disposable binaries, keys, raw logs, and host paths were not
committed. No keys were created and no program main, live endpoint or
protocol result was observed. The
[Research and Math handoff](mascot-stage-b-agent-handoff-20261208.md)
further separates TLS/bootstrap evidence and joint output/performance
gates and does not confer review approval.
