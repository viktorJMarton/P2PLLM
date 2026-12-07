# The actual MP-SPDZ matrix OT adapter compiles against the pinned headers

WORK-0003 iteration 79, run `goal-mascot-matrix-object-20261208`.
P2PLLM baseline `8ad8a7f90818d4948bd82531a4651da4d7b38ea5`.
The [previous synthetic consumer](mascot-libote-consumer-20261207.md)
linked and ran libOTe but did not exercise the MP-SPDZ caller's ABI.
This probe builds the caller's unmodified `OT/OTExtensionWithMatrix.cpp`
as one relocatable object, without running any MP-SPDZ build recipe.

Use the same [guarded libOTe configure](mascot-libote-config-20261207.md)
as the consumer. Also prepare a pristine MP-SPDZ root checkout at
`113c4e47dd94bca9ecab029d2f0abe649bea5c52`. This single object does not
require populated MP-SPDZ submodules. Their complete identity remains
separately handled by the [recursive lock](mascot-native-source-lock-20261207.md).

```sh
bash -n tools/probe_mascot_matrix_object.sh
bash tools/probe_mascot_matrix_object.sh MP_SPDZ SOURCE_ROOT CONFIGURED_SCRATCH PINNED_CMAKE NEW_SCRATCH
```

The scope is Linux x86-64, GCC C++20 with a fixed Haswell compile target,
`USE_GF2N_LONG`, no `USE_KOS` or `USE_LIBOTE1` override. These are probe
inputs, not an accepted production configuration. The source root,
target source bytes, exact CMake and configured headers are checked;
the compilation runs with the existing socket guard. The dependency
file must name generated libOTe/cryptoTools headers, the staged Sodium
header and the pinned Silent/SoftSpoken headers. The recorded object
must be ELF relocatable and show unresolved references for both sender
and receiver implementations for each extension. Undefined references
are expected at this stage; they are not link or runtime evidence.
System compiler, standard C++ headers, and those system C headers
actually observed are not a complete locked sysroot.

No stub or source edits to the upstream libraries, no MP-SPDZ make,
full link, executable, protocol run, Android or privacy claim.
No raw working logs, host paths or built artifacts in the repository.

## Observed result

On Debian 13.7 x86-64, GCC 14.2.0 and pinned CMake 3.31.6, the initial
compile and the final wrapper both exited zero and emitted identical
700,440-byte relocatable objects for the same source/configuration paths:
SHA-256 `d247961d3c09be05a2b088a8de66fa9f67a6aaed49b4bb50dc3060008eaf55f8`.
The initial compile included a staged Boost search path, but no Boost
header was consumed, so the wrapper does not stage it. The compiler
dependencies did not include any header under MP-SPDZ's `deps/` or
system Sodium. The four expected extension references were observed.
Adding a scratch `CONFIG.mine` to the upstream checkout caused the
wrapper to exit nonzero before creating its build output directory.
This is same-path repeat evidence, not a byte-portability claim.

Full linking still needs an exact inventory of the other MP-SPDZ
translation units, SimpleOT inputs, and the extra native libraries.
Keep runtime and review gates independent.
