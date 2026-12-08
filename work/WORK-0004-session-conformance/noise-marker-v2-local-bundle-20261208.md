# Local marker-v2 pair staging

Run `goal-noise-marker-v2-local-bundle-20261208` (iteration 90);
baseline `d5cebfaadb29e7b9a0908392889d9f48f10e29c4`.
This replaces ad hoc copying of the two artifacts, not any part of the actual
[physical trial](noise-marker-v2-pair-20261207.md). It neither starts a peer nor
installs anything on a handset. The bundle contains only two public-source
lab probes and an inventory. It is not a product APK, a release, a signature
or an acceptance receipt.

Build or obtain the two exact artifacts described in the marker-v2 note.
With those explicit files and an unused local path on a filesystem that
supports hard links:

```sh
python3 tools/stage_noise_marker_v2_pair.py \
  --linux-binary LINUX_BINARY --android-binary ARM64_BINARY \
  --output marker-v2-local.zip
```

The two inputs must match fixed endpoint-specific SHA-256 values; the exact
bytes hashed are the bytes written. A completed ZIP contains two fixed paths
and a manifest with the immutable lab revision, sizes, and digests, but not
local paths, serials, addresses, identities or keys. Errors do not replace a
previous ZIP or publish a partial one. The local archive is not committed.
Unpack into an unused local directory, recheck both hashes against the
repository pins (not against the ZIP alone), and use the existing route
preflight and operator procedure. If the unzip tool does not preserve the
mode, explicitly mark the verified Linux probe owner-executable.

## Verification

The probe subtree matched the pinned revision (`0f3f30655d4bef03a97152dc4cd8c147071cb81e`).
Four focused tests cover equal replayed ZIPs and exact members, swapped or
changed bytes, preservation of an existing output, and a failed ZIP write.
The only listed computer was the cloud environment; no authorized physical
handset or same-LAN Linux peer was attached. No ADB commands, connections or
physical measurements were executed. Independent review remains open.

Both actual locked, offline Rust 1.88.0 release builds exited 0. Linux
(x86-64, 5,416,712 B) and Android (NDK 27.0.12077973, API 26, arm64,
3,753,048 B) matched the existing pins byte for byte by digest. The Android
ELF check reported `/system/bin/linker64`. The two independent staging CLI
calls exited 0 and `cmp` confirmed identical 3,208,613-byte ZIPs with SHA-256
`1c063db5514c549b8f500e300e9627a5fb5e9ab03dcce9c0091a770569b5c887`
in this environment. Python's ZIP check exited 0; each ZIP member was
separately read back and matched its repository pin and manifest entry.
Appending a byte to the real Android binary produced exit 2, no manifest
printed, and no new ZIP. This run verified staging only.
