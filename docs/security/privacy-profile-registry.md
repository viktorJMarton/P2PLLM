# Privacy profile registry

Approved profiles: **none**. Privacy-required peer AI operations are
unavailable with `PRIVACY_PROFILE_UNAVAILABLE`. The desktop can check this
state locally with `p2p-node privacy check compute` or
`p2p-node privacy check learning`. The check accepts no task inputs, starts
no job, and treats no peer claim as approval. A local-only Android question
and answer slice is separate; its evidence and limitations are tracked in
[WORK-0015](../../work/WORK-0015-android-local-inference/brief.md).
Experimental primitive work may run only isolated synthetic fixtures.

A registry entry needs: profile_id, version, backend revision, protocol family, operation coverage, participant/collusion assumptions, setup trust, output/metadata leakage, parameters, evidence links, reviewer, approval state and withdrawal reason. Registry is controlled by local release policy, never peer-provided proof labels. References must resolve to evidence, not marketing statements.

Candidate: MP-SPDZ two-party/dishonest-majority malicious-secure primitive benchmark. Exact protocol/security parameters unresolved. Candidate: OpenFHE encrypted linear operation. Neither supports a ready-made private full Qwen deployment by declaration.
