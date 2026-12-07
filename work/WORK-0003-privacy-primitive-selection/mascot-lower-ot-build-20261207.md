# Fetch-off lower OT dependency configure and archives

WORK-0003, run `goal-mascot-lower-ot-build-20261207`, iteration 73,
parent `4080da31f37ec631af153437ea018bbb1f91d536`. Applies G69-Q1/Q2:
narrow the verified closure without equating a build to a private run.
The [five checkout pins](mascot-ot-build-sources-20261207.md) were restored
from their exact immutable commits and verified before and after the
probe, including unchanged reviewed recipes.

Use fresh local directories, the pinned CMake 3.31.6 binary and the
[additive socket guard](mascot-socket-deny-build-probe-20261207.md).
Select only the reviewed lower slice: function2 header/config staging
under the fresh scratch prefix; Macoro and coproto C++20 with all
applicable custom fetch routes disabled explicitly. Macoro optional/variant
fallback and tests are off; coproto's Boost, span and OpenSSL branches are
off in this slice. These flags are not a selected libOTe/MP-SPDZ profile.
The only native build targets are the two static libraries, not upstream
frontend, tests or a process that serves peers.

```sh
bash tools/probe_mascot_ot_lower_build.sh REVIEWED_SOURCE_ROOT PINNED_CMAKE NEW_SCRATCH
python3 -m unittest discover -s tests -p test_check_mascot_ot_trace.py -v
```

A bounded CMake JSON trace gate checks the four actual recipe traces.
The coproto trace used the generated Macoro config under the bounded
build root and the exact staged function2 config, not an installed
system alternate. No retrieval CMake command, on-by-default resource
helper, or unapproved configure subprocess was observed in those
traces. The repo's package cache flags are additive, not a substitute
for disabling the projects' custom branches. Linux denied the attempted
`strace` ptrace setup with `Operation not permitted`; no syscall trace
was collected and no broader containment is claimed. CMake language
tracing does not cover every compiler/Make subprocess or filesystem
dependency. The lower source-lock tool's `native_build_executed:false`
describes that tool's own source check, not the separate archive commands.

## Observed result

Debian Linux x86-64 kernel 6.18.64, GCC 14.2.0, GNU Make 4.4.1.
Initial scoped archive build and subsequent standalone tool run both
exited zero. In the latter, traces carried 8,482, 38, 13,521 and 13,765
events respectively. Three focused trace gate tests passed. Exact
archive output for this scoped run (not independent rebuild attestation):

| Target | Members | SHA-256 |
| --- | ---: | --- |
| macoro | 1 | `88bda63c0864d197aaa0e8edd4e88277a72c738c8bdf4a8cbb285bd5a53fe522` |
| coproto | 5 | `5c3b22573426c05e160e0987b5d584de0c6aeedbb93977d79fe63346edad26d0` |

No cryptoTools, libOTe or MP-SPDZ configure/build, linked protocol
executable, party run, network traffic measurement, privacy result,
approved backend, or independent review. Next: review cryptoTools'
unconditional `libdivide.h` discovery (header absent locally, CMake
fetch recipe references upstream tag `v5.2.0`). Pin its resolved commit
and header and stage it explicitly with no network retrieval inside
configure. Then verify approved sodium/other exact dependency path,
config features, CMake and native links. Do not select mock OT or weaken
the protocol to make a build succeed.

Iteration 74: a [separately scoped cryptoTools probe](mascot-cryptotools-build-20261207.md)
pins and uses libdivide without enabling the final OT configuration.
