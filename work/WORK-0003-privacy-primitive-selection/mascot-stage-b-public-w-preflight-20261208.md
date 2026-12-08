# Public-W Stage B candidate: field and fixture pinned, runtime held

WORK-0003 iteration 83, run `goal-mascot-public-w-stage-b-20261208`.
Parent `9cd23c2cd43e7329b7ea49164a7fc0b8b8f5daca`. This extends the
[compile-only source](mascot-compile-probe-20261206.md) and
[loader check](mascot-party-loader-20261208.md). Not a Stage B pass.

## Fixed field and compiler inputs

From the exact MP-SPDZ source lock, the reproducible compiler invocation
and check are:

```sh
n=p2p_public_w_compile_probe
python3 -B tools/mascot_compile_probe.py source "$MP_SPDZ/Programs/Source/$n.mpc"
(cd "$MP_SPDZ" && python3 -B compile.py -F 32 -P 170141183460469231731687303715884105727 -a p2p_public_w_compile_probe.asm "$n")
python3 -B tools/check_mascot_public_w_stage_b.py "$MP_SPDZ"
```

The proposed prime is the known Mersenne prime `2^127 - 1`. Here `-F 32`
describes compiler usable signed-integer bits, not the field size. The
actual schedule binds the exact prime, a single tape and the compiler's
`sec:40` setting with no extra options. The fixed 64×128 seed-1 synthetic
fixture has independently calculated integer-reference outputs (128 values).
The uniform signed accumulator bound is `64 * 127^2 = 1,032,256`,
strictly below half the prime. Signed decode is unambiguous for that
workload. Neither this arithmetic nor either configuration setting is a
proof of cryptographic security or a universal failure probability.

## Proposed runtime constraints, not yet exercised

- Exactly two separate parties, P0 and P1. P0 supplies only the fixed
  synthetic vector, P1 supplies no fixture input, weights are public and
  fixed by the program. No personal data, no production keys, no remote
  listener and no external coordinator. Each party gets separate fresh
  state, its own short-lived key, the agreed public certificates and no
  other party's private key. No previously produced material or dealer
  files. Keep private state and temporary output isolated until acceptance.
- The intended candidate uses `--prime` with the exact compiler prime and
  `--security 40`; the [pinned parser](https://github.com/data61/MP-SPDZ/blob/113c4e47dd94bca9ecab029d2f0abe649bea5c52/Processor/OnlineOptions.cpp)
  checks the schedule's prime and threshold. The computational parameter
  target is `comp_sec=128` and the SoftSpoken configuration is
  `softspoken=2`; the names are mapped by the pinned options parser
  and [OT caller](https://github.com/data61/MP-SPDZ/blob/113c4e47dd94bca9ecab029d2f0abe649bea5c52/OT/OTExtensionWithMatrix.cpp).
  Do not enable Silent OT, semi-honest mode, fake or file preprocessing.
  The [MASCOT constructor](https://github.com/data61/MP-SPDZ/blob/113c4e47dd94bca9ecab029d2f0abe649bea5c52/OT/MascotParams.cpp)
  starts with MAC generation, amplification, checks and correlation
  checks enabled. The exact runtime selection and check behavior still
  need corroboration; presence of the code in the ELF is not enough.
- The VM listing has P0 input, private output to P0, then explicit check
  before conditional print. Internal reconstruction and externally accepted
  output are not the same. The harness must accept only after both clean
  exits and the required checks, exactly one expected P0 output of width 128,
  and no accepted P1 output. Fail or timeout with no output released. Do
  not accept an arithmetic match as evidence that authentication ran.
- **Network isolation blocker:** the pinned
  [ServerSocket implementation](https://github.com/data61/MP-SPDZ/blob/113c4e47dd94bca9ecab029d2f0abe649bea5c52/Networking/ServerSocket.cpp#L27-L58)
  binds IPv4 listeners to `INADDR_ANY` and can retry binding for up to
  600 s. Specifying a loopback destination/hosts file does not limit those
  listeners. `--encrypted` selects TLS peers, not the listening interface.
  Before starting either party, require an independently verified isolated
  network without outside interfaces/routes, or a separately pinned
  loopback-only build whose actual bind/connect observations match the
  contract. Use an outer deadline and verify process cleanup. Do not start
  the stock executable on this shared test host merely to see if it works.

## Observed evidence

Two successive compiler runs on Python 3.12.16 produced the same four
source, schedule, bytecode and assembly digests. The checker verified the
known field, security setting, P0-only opcode shape and signed fixture
digest. A deliberate `sec:39` schedule variant exited 2; restoring the
original passed. Three focused tests passed. No sockets or keys were
created in this iteration, and no MASCOT main, MAC check, secure output
or phone operation was executed. No raw fixture vectors, backend logs
or compiled output are committed.

The [quarantined Stage B output check](mascot-stage-b-output-gate-20261208.md)
now compares one centered 128-value owner frame and verifies the helper file
is empty. It is an offline byte check, not a way to attest party execution,
process exit, MAC checks or privacy.
