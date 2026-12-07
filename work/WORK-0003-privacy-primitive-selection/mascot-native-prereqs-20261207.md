# Native prerequisites observed before the MASCOT candidate build

WORK-0003, run `goal-mascot-native-prereqs-20261207`, baseline
`023a41babb7c5d12847c16cd4894138dd3630ae0`. Applies G63-Q2 to the
[recursive source lock](mascot-native-source-lock-20261207.md). This run
tested the local toolchain and five small C++20 compile/link inputs,
not the upstream native build. No generated executable was run.

| Dependency | C++ compile | Native link |
| --- | --- | --- |
| GMP and GMP C++ | pass | pass |
| OpenSSL SSL and Crypto | pass | pass |
| Sodium | fail | not attempted |
| Boost Filesystem | fail | not attempted |
| Boost Iostreams | fail | not attempted |

On this Debian 13 Linux x86-64 host the three corresponding development
headers were absent at their system header paths. Versioned runtime shared
objects alone did not satisfy those checks. The [aggregate receipt](mascot-native-prereqs-20261207.json)
records GCC 14.2.0, GNU Make 4.4.1, CMake 3.31.6 and Binutils 2.44
and hashes of the observed tools. It is not a dependency-closure lock:
it does not enumerate every compiler subprocess, consumed library or header.
In particular, no full link map, ELF interpreter, RPATH or loaded library
closure exists for the candidate. A nonzero probe exit distinguishes
incomplete compile/link inputs from invocation/setup failures.

```sh
python3 tools/check_mascot_native_prereqs.py --compiler g++ --cmake /path/to/cmake
python3 -m unittest discover -s tests -p test_check_mascot_native_prereqs.py -v
```

The observed probe exited 1. Four unit regressions verify separate compile
and link states and that the produced binaries are never run. No host
software, dependencies or configuration were changed.

## Why the upstream build was not launched

At pinned upstream `113c4e47dd94bca9ecab029d2f0abe649bea5c52`,
[`CONFIG`](https://github.com/data61/MP-SPDZ/blob/113c4e47dd94bca9ecab029d2f0abe649bea5c52/CONFIG)
defaults to `-march=native`, libOTe 2 and target-dependent CPU detection.
The [Makefile](https://github.com/data61/MP-SPDZ/blob/113c4e47dd94bca9ecab029d2f0abe649bea5c52/Makefile)
contains missing-submodule fetch/clone recipes and explicitly sets
`FETCH_COPROTO=ON` for the OT build. The prior locked Gitlink inventory
does not cover that build-time retrieval or its transitive inputs.
This host's attempted network-isolation check also failed before any build
(`bwrap --unshare-net` returned a loopback setup permission error).
Do not run raw Make/CMake as a substitute for a reviewed offline path.

Next: stage signed, exact development inputs in a scratch sysroot; pin
libOTe 2 build-time dependencies from its immutable source and make
downloads fail closed in a suitable isolated build environment.
Freeze CPU target flags explicitly, record the actual build command/config,
consumed archives and link map and plan the fresh rebuild. No parties,
preprocessing, privacy, security parameter or deployment claim follows.
