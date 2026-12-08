# Stage B Research and Math handoff

WORK-0003, iteration 85. Actual independent read-only Research and Math
responses to the questions recorded after iteration 84. This is a
coordinator-authored summary of the responses, not a peer-journal rewrite,
qualified security review, acceptance, or claim that parties ran.

**Research, G84-Q1/Q2.** At pinned MP-SPDZ `113c4e47`, the numeric IP
file bypasses rendezvous but not `ServerSocket` or the self and peer socket
setup (`Processor/OnlineMachine.hpp:139–157`,
`Networking/Player.cpp:46–87,192–193,308–328`). The CryptoPlayer creates
two plain socket sets and then assigns the non-self connections to TLS
(`Networking/CryptoPlayer.cpp:55–75,95–100`); the bootstrap must still be
confined. The TLS context loads the local certificate/key, a trust
directory and expected peer name; because the observed source uses
`verify_peer` without explicitly requiring peer certificate presence in
server mode, do not claim strict mutual authentication solely from the
flag or this inspection (`Networking/ssl_sockets.h:29–77`). Bound the
exact observed certificate semantics separately. The live MASCOT OT path
uses the existing party transport; a separate plain fallback exists when
no parent is supplied (`Protocols/MascotPrep.hpp:34–47`,
`OT/OTTripleSetup.h:87,145`, `OT/NPartyTripleGenerator.hpp:124`).
Verify the exact tape has no external-client network opcodes, which
would invoke another listener (`Processor/Instruction.hpp:1393`).
Runtime remains gated on a trusted isolated host, literal two-row
loopback topology, observation of all party processes, fresh per-role
state and explicit authentication evidence. Compile/link evidence is
not an observation of any of those runtime behaviors.

**Math, G84-Q3/Q4.** For the fixed signed fixture the accumulator is
bounded by 1,032,256, strictly below half the prime. Decode once,
centered, without per-share truncation. Accept exactly one 128-value
P0 result matching the [independent oracle digest](mascot-stage-b-public-w-preflight-20261208.md),
no accepted output at P1, both clean exits, actual live preprocessing
and the required same-run integrity checks. Quarantine provisional
output; missing evidence, malformed or extra values, disagreement or
timeout cannot pass. Log end-to-end wall time once, not the sum of
overlapping parties or phases. Report per-party CPU time and peak RSS,
and count aggregate bytes once per direction. Record cold full setup
apart from warm online cost, with finite-round preprocessing
amortization documented; report timeouts and retries separately. The
proposed Stage C bounds (120 seconds plus 5 seconds for cleanup,
1 GiB per party, 256 MiB traffic) still require enforcement and
observation. Same-host output cannot establish Android offload utility.

**Coordinator application.** Before a protocol run, require separate
evidence for the pre-TLS topology and certificate semantics. Keep the
two-party synthetic outcome, exact checked arithmetic and a privacy
profile decision as distinct gates. G84-Q5 (physical Android/Linux)
and qualified review remain open.
