# Guarded libOTe 2 configuration with the pinned Sodium archive

WORK-0003, run `goal-mascot-libote-config-20261207`, iteration 77;
baseline `a3d9a3f1932f753a4d4a1bdf199ab8367b3bde6f`.
This extends the [Sodium prerequisite](mascot-sodium-static-20261207.md)
and [staged lower build](mascot-lower-ot-build-20261207.md), without
changing an accepted privacy profile.

Restore the five clean checkouts from the
[source lock](mascot-ot-build-sources-20261207.json) and the separate
[libdivide pin](mascot-cryptotools-build-20261207.md). Put a clean copy of
the exact cryptoTools checkout at libOTe2's `cryptoTools` Gitlink as well.
The probe verifies that nested checkout separately, selects a fresh
out-of-tree `LIBOTE_BUILD_DIR`, and does not run upstream `build.py`.
Use the locked Debian development package, not the system Sodium.

```sh
bash tools/probe_mascot_libote_config.sh SOURCE_ROOT PINNED_CMAKE LIBDIVIDE_CHECKOUT EXACT_SODIUM_DEV_DEB NEW_SCRATCH
python3 -m unittest discover -s tests -p test_check_mascot_libote_config.py -v
```

On Debian 13.7 x86-64, GCC 14.2 and CMake 3.31.6, the standalone command
configured successfully after rebuilding the bounded lower dependency
archives. The expanded CMake trace had 19,264 events, with only the four
expected package names. It showed the actual imported static Sodium
archive and include directory, both in the stage. The generated headers
enabled Sodium, SoftSpoken OT, Silent OT and PPRF; custom Montgomery,
mock OT, twist, bitpolymul and Silent VOLE were not enabled. The cache
alone was misleading: upstream's normal variable overrides cached
`ENABLE_PPRF=OFF` and generates `#define ENABLE_PPRF true`. The gate
checks the generated header, not the cache value. Two focused tests
reject missing, duplicated, disabled or divergent evidence.

An explicit earlier configure without `LIBOTE_BUILD_DIR` failed at the
upstream preamble. A negative trial supplying an absent direct Sodium
path failed at the dependency check instead of substituting host Sodium.

The CMake-language trace and additive socket guard are scoped building
controls, not general filesystem isolation or a full syscall trace.
The standalone command does not compile libOTe, install an archive,
link MP-SPDZ, execute any party or demonstrate privacy. Independent
review of the exact evidence and a separately verified link remain open.

## Separate native archive observation

An initial scoped configure and the standalone configure produced
byte-identical effective headers. On the initial scoped output, a
separate guarded `cmake --build BUILD_DIR --target libOTe --parallel 3`
exited zero with a 180-second outer limit. This produced a 70,558,142-byte
static archive with 33 members, SHA-256
`1db9b4899fd6c0829a93730a05691a4012f8b3939271ab042b452e5b73447c06`.
The actual defined symbols included Silent OT sender/receiver methods and
the malicious SoftSpoken sender method. The native cryptoTools compiler
depfile for `SodiumCurve.cpp` used the staged Sodium header, and the
cryptoTools archive had Ristretto calls as unresolved references, as
expected for this separate static archive. These checks are not a final
executable link against Sodium, and the observed archive digest is not a
claim of reproducibility across absolute paths. Next test an exact
consumer link and pin the full MP-SPDZ build before any party run.
