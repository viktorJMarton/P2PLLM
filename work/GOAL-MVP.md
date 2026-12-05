# P2PLLM goal: verified MVP

Status: active; review branch, not an accepted integration or release.
Owner direction, 2026-12-05: continue development through the MVP, manage the
backlog proactively, and commit reviewed progress without waiting for routine
decisions. Use this file as the resumable working checkpoint, not a replacement
for [the product contract](../PRODUCT.md) or [the work queue](INDEX.md).
Integration baseline:
`bd9ea2bab900d2cbd30467da1c1a2f00715d2fce` on
`work/WORK-0015-offline-android-ai`.

## Completion and evidence

| Gate | Current evidence | Next verifiable exit |
| --- | --- | --- |
| Local model and device, WORK-0002/0015 | On-device offline A72 smoke passed with the previous APK. The production greeting repeats. Corrected INT8 CLI avoided that repetition in one case but was slow and differed from float. | Two strict, seeded reference pilot runs; compact candidate; fixed Hungarian and English quality cases, independently judged; Android and Linux x86_64 runtime and declared device performance evidence. |
| Authenticated P2P, WORK-0004 | Synthetic bounded loopback and independent test peer exist. This is not authenticated product interoperability. | Protocol versioning and authenticated Android/desktop session with independent peer and bounded behavior evidence. |
| Private shared compute, WORK-0003/0005 | Threat model and proposed lab experiments, no approved profile. | Review a precise security profile and run a meaningful private operation with measured utility, device feasibility and fail-closed behavior. |
| Private learning, WORK-0003/0006 | Planned, not accepted. | Measured private learning round, meaningful evaluation, safe local activation and recoverable rollback. |
| Operator and integration, WORK-0007/0008 | Local diagnostics exist; network operator and integration claims are open. | Observe lifecycle and resource limits, cancellation/recovery, independent conformance, provenance and qualified review on the release candidate. |

## Product sequence

The MVP is the first milestone, not the end of development. Prioritize a
real authenticated Android/Linux session with an allowlisted synthetic job
(WORK-0004). Develop and measure private compute (WORK-0003/0005) and
private learning with evaluation/rollback (WORK-0006) without waiting for
the Windows Qwen repeatability check. Keep personal data local until its
exact operation and privacy profile pass qualified review. Do not treat
loopback or local diagnostics as a substitute for an end-to-end milestone.

After MVP, validate stability and performance on supported hardware, a
specific advantage against alternatives, and willingness to pay. These are
separate evidence requirements, not claims. No public release, paid services,
or external customer testing without owner approval.

The full product gate requires **both** useful private compute and learning;
a synthetic lab or encrypted transport alone does not count. Do not select
license/governance or publish on the owner's behalf. A pending owner release
decision is not an implemented capability.

## Next run

1. WORK-0002 is first priority. Candidate tooling commit
   `decfe07fceedb5592612c5c1d7efcb9633b28ac1` adds seed-controlled comparison.
   Docs passed; workflow found 104 tests, 102 passed and 2 skipped. The cloud
   model launch stopped before inference because the pinned artifacts and
   Windows environment were unavailable. Independent review remains open.
   Follow the [repeatability handoff](WORK-0002-model-accelerator-baseline/handoff-repeatable-pilot-20261205.md).
2. The Windows dependency lock is now reconstructible byte-for-byte from a
   fresh checkout. A diagnostic Linux rebuild of the ANTLR wheel did not
   match the Windows pin. Follow the
   [Windows lock handoff](WORK-0002-model-accelerator-baseline/handoff-windows-lock-20261205.md)
   for the bounded Windows runner trial. GitHub did not start the first job
   because the account is locked for billing. Do not substitute the Linux
   wheel or retry unchanged lockout. Continue independent host work.
3. [Linux input staging](WORK-0002-model-accelerator-baseline/evidence.md#pinned-linux-reference-input-staging)
   now verifies all eight pinned Qwen artifacts in the Linux cache. An
   official CPU wheel is verified separately; prepare the isolated Linux
   dependency closure before running. This does not lift the Windows gates.
   If the pinned Windows host is reachable, collect the two seed receipts and compare
   all 13 cases. Keep G01 separate from aggregate quality acceptance. Do not
   silently switch models or dependencies.
4. WORK-0004's existing synthetic tests are packaged as the independent
   `interop-lab` profile and mapped to the relevant
   [conformance targets](../tests/conformance-matrix.md#work-0004-synthetic-loopback-subset).
   It does not satisfy the product interop gate. TEST-005 now has a host
   restart case for a fresh lab session, not a recovery contract for product
   tasks. WORK-0010 now separately verifies CLI recovery and task ID reuse
   against persisted local diagnostics (see [storage evidence](WORK-0010-local-task-storage/evidence.md)).
   Next, inspect bounded operator access to the persisted ledger (CLI/Android)
   and keep remote task recovery gated on a reviewed authenticated protocol.

   The [authenticated host candidate](WORK-0004-session-conformance/evidence.md#authenticated-host-transport-candidate)
   now demonstrates a pinned Noise peer on Linux (ping only, matching identity
   accepted; mismatch rejected). [Android arm64 linkage](WORK-0004-session-conformance/evidence.md#android-arm64-linkage-probe)
   passed at the app's NDK/API pin. A [bilaterally authorized synthetic square](WORK-0004-session-conformance/evidence.md#bilaterally-pinned-synthetic-job)
   now runs in Linux processes, including unlisted-peer rejection; Android
   linkage passed. Next run the same job from a real handset and obtain
   independent protocol review; no physical-device or privacy evidence yet.
5. WORK-0003 stage A: the [plaintext reference](WORK-0003-privacy-primitive-selection/evidence.md#stage-a-plaintext-reference-2026-12-05)
   measured 70 synthetic cases with exact agreement. For stage B review and pin
   the isolated two-party backend and its threat/parameter assumptions before
   attempting real preprocessing. No security profile is approved.

6. WORK-0006: the [Freeze-A arithmetic reference](WORK-0006-private-shared-learning/evidence.md#frozen-factor-aggregation-and-synthetic-learning-probe-2026-12-05)
   matches the dense update oracle and records a synthetic learning score.
   The [pinned bilingual split audit](WORK-0006-private-shared-learning/evidence.md#bilingual-holdout-split-audit-2026-12-05)
   verified 701/99/204 non-overlapping groups and two training shards with
   translations kept together. Next freeze evaluation thresholds/prompt
   framing and the matched pooled control before training. Android
   activation/rollback and privacy remain pending.

## Working rules

Capture acceptance evidence and exact revision for each slice. Keep one
accountable journal owner. Preserve existing branches; never force-push or
merge the default branch. Branch commits are review candidates, not sprint
closure. Apply the repository's independent review and security/release gates.
Only escalate a real dependency, a shared decision, or an owner-controlled
release choice. Continue after verified WORK-0008; stop on owner cancellation or approval of
the demonstrated product goals. Pause if all meaningful work is blocked.
