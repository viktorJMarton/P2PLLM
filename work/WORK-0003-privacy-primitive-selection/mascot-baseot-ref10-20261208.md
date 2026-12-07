# The real MP-SPDZ base-OT caller binds to the pinned C archive

WORK-0003 iteration 80, run `goal-mascot-baseot-ref10-20261208`.
Parent `e3e3a21c8ce9f5e01c3c61ff138ea39108fc86e7`.
The [previous matrix adapter object](mascot-matrix-object-20261208.md)
verified the extension headers and references, not this distinct base-OT
dependency. The pinned MP-SPDZ
[Makefile](https://github.com/data61/MP-SPDZ/blob/113c4e47dd94bca9ecab029d2f0abe649bea5c52/Makefile)
includes the C ref10 archive; it separately includes the assembly
archive when `AVX_OT=1`. Its
[BaseOT caller](https://github.com/data61/MP-SPDZ/blob/113c4e47dd94bca9ecab029d2f0abe649bea5c52/OT/BaseOT.cpp)
always references ref10. This probe fixes `NO_AVX_OT` to isolate the
non-assembly base-OT branch. This is not a production CPU-feature selection.

Restore the pinned MP-SPDZ root and a clean, independently verified
`deps/SimplestOT_C` checkout at the exact
[declared Gitlink](mascot-native-source-lock-20261207.md). Other
submodules are not needed for this slice. Supply the previous pinned
CMake 3.31.6 and exact Debian Sodium dev archive.

```sh
bash -n tools/probe_mascot_baseot_ref10.sh
bash tools/probe_mascot_baseot_ref10.sh PRISTINE_MP_SPDZ PINNED_CMAKE PINNED_SODIUM_DEB NEW_SCRATCH
```

The CMake configure uses the pinned
[ref10 recipe](https://github.com/mkskeller/SimplestOT_C/blob/7ef7666909e493a18c99efe56f97cc4d13723005/ref10/CMakeLists.txt)
with an explicitly staged static Sodium archive and header, and builds only
the static C library. No top-level MP-SPDZ Make or upstream OT binaries are
run. The guarded C++ compiler then compiles the original `BaseOT.cpp` file.
A partial GNU ld link binds it to the exact C archive and Sodium. Only an
ELF relocatable is produced. All six expected `ref10_*` symbols must be
defined in that object and must remain unresolved in the same link with
the C archive omitted. Matching archives in the linker map and the real
C and C++ dependency files corroborate which code and headers were used.
Unrelated MP-SPDZ and system references intentionally remain unresolved.

## Observed scope

Debian 13.7 x86-64, GCC 14.2.0 and pinned CMake 3.31.6. The script exited
zero and the CMake-language trace observed 6,104 events. The C archive
had 46 members and SHA-256
`6cdbe18b2a16a13f5ce61dd1888e6f696b4aa19bf7615ec5d9af227ba802c463`.
The partial object had SHA-256
`6523d8793f7fa7b0188627bdd51684f381ff1e611e0e4393cb41c84eeb39899f`.
The explicit omission control left all six expected references undefined;
the positive control resolved all six. A second fresh build directory produced
byte-identical archive and partial object with the same source paths. An
intentional scratch edit to the nested recipe was rejected before staging.
This is integration evidence for a
specific reference C path, not a proof of cryptographic behavior.

No final executable, base-OT execution, assembly comparison, device
performance, privacy profile, release or review approval. Next keep
linking the actual native dependencies separate from any authorized
two-party experiment. No upstream binaries or raw working logs in Git.
