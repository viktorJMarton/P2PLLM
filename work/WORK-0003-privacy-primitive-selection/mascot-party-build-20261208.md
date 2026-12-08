# Guarded stock MP-SPDZ party build

WORK-0003 iteration 81, run `goal-mascot-party-build-20261208`.
Parent `bc066e23b382434f63f24c5f9b5da7d87f2c150d`. This is a native
Linux x86-64 build trial for the scoped lab, not a deployment or party run.

Use the exact upstream root from the [source lock](mascot-native-source-lock-20261207.md),
the [configured and compiled libOTe archives](mascot-libote-config-20261207.md),
the [ref10 archive](mascot-baseot-ref10-20261208.md), and the seven
[signed Debian package pins](mascot-native-staged-packages-20261207.json).
Verify package bytes before extracting into a new staging directory.
GMP and OpenSSL remain host dependencies. Build in a disposable copy
of MP-SPDZ; leave the pristine root unchanged.

The [pinned Makefile](https://github.com/data61/MP-SPDZ/blob/113c4e47dd94bca9ecab029d2f0abe649bea5c52/Makefile)
can invoke a submodule update and git clone for missing inputs. An initial
trial against part of the target dependency graph reached the libOTe
retrieval rule, which failed under the socket guard; the trace checker
correctly rejects the attempt. Do not retry acquisition within Make.
The corrected trial binds the already-built inputs: copy the four actual
static OT archives to the build copy's `local/lib` and the real bounded
ref10 archive into `deps/SimplestOT_C/ref10`. Mark only those verified
outputs (and the ref10 CMake-generated Makefile prerequisite) not to be
regenerated. The source MP-SPDZ Makefile has no lab modifications.

Effective probe switches: GCC 14.2, C++20 as set by upstream, Haswell
target, `OPTIM=-O1`, no debug info, `AVX_OT=0`, `USE_LIBOTE2=1`,
`USE_KOS=0`, `USE_TUNGSTEN=0`, `USE_SHARED_OTE=0`. These switches
are not a production or privacy profile. Explicit include roots cover
the staged Sodium/Boost, the generated and source OT headers, staged
coproto/Macoro/function2 and the pinned libdivide header. The staged
Debian library directory is an explicit link search path and lab rpath.

```sh
timeout -k 2s 245s GUARDED_BUILD_EXEC /usr/bin/make --trace -j6 \
  CXX=/usr/bin/c++ AR=/usr/bin/ar ARCH=-march=haswell OPTIM=-O1 GDEBUG= \
  AVX_OT=0 USE_LIBOTE2=1 USE_KOS=0 USE_TUNGSTEN=0 USE_SHARED_OTE=0 \
  "MY_CFLAGS=$include_flags" "MY_LDLIBS=-L$staged_lib -Wl,-rpath,$staged_lib" \
  -o deps/SimplestOT_C/ref10/Makefile -o deps/SimplestOT_C/ref10/libSimplestOT.a \
  -o local/lib/liblibOTe.a -o local/lib/libcryptoTools.a \
  -o local/lib/libcoproto.a -o local/lib/libmacoro.a mascot-party.x
python3 tools/check_mascot_party_make_trace.py CORRECTED_MAKE_TRACE
```

The checker accepts only observed compiler recipes for translation units
and the two named link outputs. It rejects a traced retrieval or recursive
build rule, a mismatched output, shell chaining and incomplete event
pairs. It does not certify Make's parse-time execution, the compiler's
transitive subprocesses, or linker/loader closure. The initial local
compile-only work and corrected trace must be kept distinct.

## Observed result

On Debian 13.7 x86-64, the initial core attempt stopped at the blocked
git retrieval rule (Make exit 2). The explicit staged build resumed
from compiler outputs already produced in the same disposable workspace,
observed seven compile and two link recipes, and exited zero.
The scoped trace checker accepted the corrected trace. The final ELF
contains defined symbols for Silent OT, malicious SoftSpoken OT and C
ref10. This shows those implementations are present, not that any one
was selected or exercised at runtime.

| Observed artifact | SHA-256 |
| --- | --- |
| `mascot-party.x` (29,003,128 bytes) | `63100ea2f4ac55f9dddbd3af4921c78f2bab4452ddfdfb6618c36ab4e1f8eaa6` |
| `libSPDZ.so` | `55efd47772900305e395cb28c70fae7340e77aba973f03e7811c945e7b1b6a39` |

The ELF reports the Linux x86-64 interpreter and direct dependencies
including the sibling `libSPDZ.so`, GMP, Sodium, OpenSSL and the two
Boost libraries. The ELF rpath includes the disposable build/staging
directories, so this is not a portable release artifact. The executable
was not invoked, nor were keys created, peers started or privacy
properties checked. Next resolve actual dynamic loading against an exact
host/stage setup and apply the existing synthetic experiment limits
before any authorized two-party run.

One translation unit (`Machines/SPDZ.o`) was scheduled by both the
initial and corrected invocations while the initial one was draining.
The recorded compiler arguments matched. After both completed, a separate
guarded compile to a distinct output at the same source/configuration paths
exited zero and was byte-identical to the object used by the final link
(SHA-256 `6b6880734054b408beb6e899fbb7bf313ea39b54f4b2f9d72aba5424bca634b4`).
Future retries must wait for all writers to exit; this is not a full
clean-room rebuild claim.
