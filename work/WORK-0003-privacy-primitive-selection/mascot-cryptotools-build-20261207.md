# Scoped cryptoTools build with pinned libdivide

WORK-0003, run `goal-mascot-cryptotools-build-20261207`, iteration 74,
parent `2ecbd0f1160c4840e1d90ed8fdc9e50e800457ae`.
Builds on the [lower dependency build](mascot-lower-ot-build-20261207.md).
The pinned cryptoTools recipe `thirdparty/getLibDivide.cmake` has SHA-256
`83e2b1cb3731831223712a00f405396ab3cbbe6c994bcd88d8ea3e457cea7c9b`
and references tag `v5.2.0`. The [upstream](https://github.com/ridiculousfish/libdivide/tree/66190e9daa603cabe95d99f09fb79b5c186d0417)
tag observation resolved to the following immutable source identity:

- Commit `66190e9daa603cabe95d99f09fb79b5c186d0417`, tree
  `3de0f26c19032eda69f125c077c18e4de6d61efd`.
- Header SHA-256 `4accff7eb5f817c63c7cfe340bf53bcd3aa12012ca1490cd079c51b3d23ec903`.
- Notice SHA-256 `524ffe6eed9d379255605a01076282517f8a41657c137fe00073e2c5659f4584`.

Restore the exact commit before the guarded build, rather than invoking
upstream checkout logic within configuration. The staging tool verifies
the clean checkout, then copies the unchanged header and notice to a
fresh private scratch range, never system paths. It does not choose a
project or distribution license or commit either upstream file.

```sh
bash tools/probe_mascot_cryptotools_build.sh REVIEWED_SOURCE_ROOT LIBDIVIDE_CHECKOUT PINNED_CMAKE NEW_SCRATCH
python3 -m unittest discover -s tests -p test_stage_mascot_libdivide.py -v
python3 -m unittest discover -s tests -p test_check_mascot_ot_trace.py -v
```

The scope is Linux x86-64, GNU C++20 with SSE/AES instructions, cryptoTools
and its pinned lower dependencies. Not the MASCOT feature configuration:
Sodium, GMP, OpenSSL, Boost and other optional cryptoTools branches are off.
The absence of those optional dependencies is not a decision for any
future secure backend. The existing additive socket guard covers all
CMake and build processes in the probe, not the earlier source restore.
Trace verification requires the staged function2, Macoro and coproto
config paths and target include path, with no configured fetch route.
It additionally accepts only the five observed CMake toolchain ISA
`try_run` checks from the exact built-in module, not other runtime
executions. Compiler depfiles identify the consumed staged header,
which remains hash-matched after the build. Compiler/Make and runtime
closure are not guaranteed by CMake-language tracing.

## Observed scoped result

Debian 13.7 x86-64, GCC 14.2.0, Make 4.4.1 and pinned CMake 3.31.6.
Both the initial scoped native build and the standalone tool run exited
zero. Both cryptoTools archives had 34 members and the same SHA-256,
`ff81bb36624007d0b6fcd676388a506b2f1603ae43d3733297829746ade9ca1c`.
The standalone trace observed 18,146 events and the requested four
package names (including toolchain Threads). One actual depfile
(`Common/CuckooIndex.cpp.o.d`) contained the staged libdivide path.
A dirty local libdivide source control was rejected before staging
(exit 2). Seven focused staging and trace tests passed.

No application/party, OT backend, MP-SPDZ executable, or privacy evidence.
The next dependency step is the exact Sodium-enabled libOTe configuration
with its intended primitive options, validated installed/staged linkage
and no mock or reduced-security fallbacks. Qualified independent review
is still required before changing a protected profile or using real data.
