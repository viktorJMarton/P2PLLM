# Staged Sodium compatibility for the libOTe 2 build

WORK-0003, run `goal-mascot-sodium-static-20261207`, iteration 76,
baseline `555e02a87e9fbceda583a3ad9fd423386c3ffff1`.
This is an isolated source and dependency check for G75-Q3/Q5, not a
decision to change an accepted build configuration or privacy profile.

## Pinned source observations

- MP-SPDZ's [configuration](https://github.com/data61/MP-SPDZ/blob/113c4e47dd94bca9ecab029d2f0abe649bea5c52/CONFIG)
  defaults to libOTe 2 and `USE_KOS=0`, but has compiler-dependent selection.
  Its [build recipe](https://github.com/data61/MP-SPDZ/blob/113c4e47dd94bca9ecab029d2f0abe649bea5c52/Makefile)
  enables SoftSpoken OT and Silent OT. The pinned
  [caller](https://github.com/data61/MP-SPDZ/blob/113c4e47dd94bca9ecab029d2f0abe649bea5c52/OT/OTExtensionWithMatrix.cpp)
  references both, and supplies base OTs itself. This is distinct from selecting
  libOTe's `DefaultBaseOT`. Do not infer the effective security mode from
  build options alone. The stock upstream build recipe enables a coproto
  fetch path and is not the local guarded recipe.
- The [libOTe options](https://github.com/mkskeller/libOTe/blob/fe6b2ff82a976a5332b3a2efe325831588b1324a/cmake/buildOptions.cmake)
  enable PPRF as a consequence of SoftSpoken or Silent OT; blanket
  `ENABLE_ALL_OT` also forces unrelated algorithms and is not a minimal
  config. The optional bitpolymul fetch path should remain off for a
  scoped probe unless a reviewed requirement changes.
- The pinned cryptoTools [dependency helper](https://github.com/mkskeller/cryptotools/blob/f70175e0cbd36b808475c0c1bbf585304e43d3d0/cmake/cryptoToolsDepHelper.cmake)
  imports a static `libsodium.a` on Linux and defaults
  `SODIUM_MONTGOMERY` to on. Its [Sodium wrapper](https://github.com/mkskeller/cryptotools/blob/f70175e0cbd36b808475c0c1bbf585304e43d3d0/cryptoTools/Crypto/SodiumCurve.cpp)
  requires the custom `crypto_scalarmult_noclamp` and
  `crypto_scalarmult_base_noclamp` for that branch. These names are
  distinct from standard Ed25519 APIs. A future guarded configure can
  predeclare `SODIUM_MONTGOMERY=OFF` for this Debian package and leave
  `ENABLE_MRR_TWIST=OFF`, provided no selected caller requires it.
  Do not auto-fetch custom Sodium, supply stubs or enable mock OT.

## Observed static prerequisite

The exact `libsodium-dev` amd64 package from the existing
[Debian lock](mascot-native-staged-packages-20261207.json) was downloaded
again and verified by size and SHA-256. No maintainer scripts or system
install. Both the extracted public header and the archive matched the
hashes in [the probe](../../tools/probe_mascot_sodium_static.sh).

```sh
bash -n tools/probe_mascot_sodium_static.sh
bash tools/probe_mascot_sodium_static.sh EXACT_DEV_DEB NEW_SCRATCH
```

On Debian 13.7 x86-64, GCC 14.2.0, both exited zero. The static archive
exported the three tested Ristretto calls, but neither custom Montgomery
symbol. A synthetic public smoke linked the exact staged archive and
confirmed `2G = G + G = 2 * G` with these entry points. A same-size
one-byte mutation of the package stopped before extraction (exit 2).
The host compiler and system C runtime remain in use.

No libOTe configuration or build, online/offline party, privacy,
benchmark, Android or independent approval. Next: guarded configure
against the exact staged archive using explicit allowed features, then
verify cache and trace, headers and dependent symbols. Distinguish that
from a complete provider link or MASCOT runtime measurement.
