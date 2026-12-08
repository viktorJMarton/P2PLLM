# Linux NDK r27 metadata and archive verification (2026-12-08)

WORK-0015, run `goal-android-linux-ndk-metadata-20261208`, source parent
`678b75477b321968faf30babc2d0038f17b8a013`. Read-only provenance check.
No ZIP was downloaded, executed or extracted, and no SDK terms were accepted.

## Observations

| Source | Result |
| --- | --- |
| [Android NDK r27 release](https://github.com/android/ndk/releases/tag/r27) | Linux `android-ndk-r27-linux.zip`, 663,957,918 bytes, SHA-1 `5e5cd517bdb98d7e0faf2c494a3041291e71bdcc` |
| [Google SDK repository v1](https://dl.google.com/android/repository/repository2-1.xml) and [v3](https://dl.google.com/android/repository/repository2-3.xml), retrieved 2026-12-08 | Both match Linux archive name, byte count and SHA-1; package revision 27.0.12077973. XML hashes respectively `761ef239692d005d363eca6ebd1702c6f9c06a7f1e7b718dfc2671f301e419e6`, `31e4a78765537ece2427a960ea8d958c6a9631b9b14a789ffb5b37b69787d2aa`. |
| [Google archive URL](https://dl.google.com/android/repository/android-ndk-r27-linux.zip), HEAD only | HTTP 200; reported Content-Length 663,957,918. No archive bytes or checksum verified here. |
| [F-Droid transparency log](https://github.com/f-droid/android-sdk-transparency-log/blob/1615fc74c0d478d483b86bf7fff6370cb988fc58/signed/checksums.json), file blob `f280c044c20f427a4739a8bd6b8dea22d3a06b69` | Independent of the project; the pinned file's record agrees on the vendor SHA-1 and supplies SHA-256 `2f17eb8bcbfdc40201c0b36e9a70826fcd2524ab7a2a235e2c71186c302da1dc`. Read the pinned source file; did not independently verify its detached signature. |

In both XML snapshots the package references `android-sdk-license`. Parsing
XML yields an LF-normalized license SHA-256 of
`1f8729233617b193fd619213792ae16a41b95d2bbbf525dfe66998252ba68b16`;
encoding the same text with Windows CRLF reproduces the Windows lock's
`00eceefbf21af958ba76722fdf3330143d7176e4626f341c3d8925a6e40726ea`.
This establishes the matching text under newline conversion, **not approval**
for an extra host-specific ZIP. The [existing Windows receipt scope](../../docs/operations/development-environment.md)
binds the exact prior package lock. No Linux provision or acceptance was inferred.

## Verification and next action

`python3 tools/verify_linux_ndk_r27.py --metadata LOCAL_REPOSITORY_XML`
returned exit 0 with `metadata_verified_only` on both actual files. With
an already obtained local ZIP, optional `--archive LOCAL_ZIP` can verify
both digests and size without extracting or installing it. A missing ZIP
returns exit 2, not a metadata-only pass. Four focused sanitized tests cover
same-text CRLF, changed metadata/terms, ambiguous entries/DTD, and local
bytes or size drift. The checker accepts no URL and writes no receipt or
installation files.

The Linux product build still needs an authorized exact archive, verified
local bytes, full official toolchain and a real pinned static ExecuTorch
install. Proceed independently on host tooling/static-package checks while
the exact archive scope is unresolved. No APK, device, model, privacy or
interoperability evidence.
