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

1. WORK-0002 remains the red device-quality gate. The full public
   [Linux CPU reference](WORK-0002-model-accelerator-baseline/evidence.md#effective-greedy-decoding)
   is now measured without accidentally inheriting sampling. A host reference
   is not a quality fix. Keep G01 separate; compare a future compact profile
   against corrected output metrics, not the sampled historical baseline.
2. The Windows dependency lock is now reconstructible byte-for-byte from a
   fresh checkout. A diagnostic Linux rebuild of the ANTLR wheel did not
   match the Windows pin. Follow the
   [Windows lock handoff](WORK-0002-model-accelerator-baseline/handoff-windows-lock-20261205.md)
   for the bounded Windows runner trial. GitHub did not start the first job
   because the account is locked for billing. Do not substitute the Linux
   wheel or retry unchanged lockout. Continue independent host work.
3. Linux uses a separate hash-pinned inference lock and eight verified
   model/tokenizer artifacts; do not substitute that wheel closure on Windows.
   If a pinned Windows runner is reachable, collect new seed receipts with
   the effective-mode guard and compare all 13 cases. Do not silently switch
   models, dependencies or fixtures.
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
   translations kept together. The [exact three-shard pooled control](WORK-0006-private-shared-learning/evidence.md#exact-pooled-sgd-control-2026-12-06)
   confirms synchronized SGD equality and possible divergence at the same
   budget when merging later. The [frozen bilingual protocol](WORK-0006-private-shared-learning/sib200-public-pilot.md)
   fixes masks and scoring; pinned-tokenizer preflight passed. The
   [unchanged Qwen dev comparator](WORK-0006-private-shared-learning/evidence.md#unchanged-qwen-dev-comparator)
   is measured and weak under this exact scoring rule. The
   [real Qwen one-step check](WORK-0006-private-shared-learning/evidence.md#public-qwen-one-step-control)
   passed twice. A [small matched-exposure dev comparison](WORK-0006-private-shared-learning/evidence.md#public-qwen-multi-step-development-control)
   did not show a gain attributable to federation. A [stronger pooled check](WORK-0006-private-shared-learning/evidence.md#public-qwen-pooled-budget-diagnostic)
   did not cross the fixed dev signal threshold. The [coverage control](WORK-0006-private-shared-learning/evidence.md#public-qwen-coverage-control)
   did not establish a useful bilingual gain. Next use per-class and
   train-derived baselines before another training-budget sweep. Do not
   score the final test or activate these adapters.
   For Android artifact work, the [pinned Linux synthetic host control](WORK-0006-private-shared-learning/linux-split-host-control-20261206.md)
   observed one PTE with two sidecars and confirmed A-to-B-to-A fresh opens.
   A [synthetic 8da4w XNNPACK check](WORK-0006-private-shared-learning/xnnpack-8da4w-split-control-20261206.md)
   preserved the FP32 sidecar while running the packed base. The unaligned
   reference missed its numerical gate; matching the delegate's BF16 scale
   bytes explained the toy discrepancy. The [real single Qwen projection](WORK-0006-private-shared-learning/qwen-projection-8da4w-split-results.md)
   preserves its packed foundation and fixed A with separately loaded B
   on Linux. An exact-zero residual reproduces in the fixed branch even
   without an adapter. Keep that failure explicit and verify full-graph
   fixed-prefix behavior before Android.
   The [28-layer FP32 graph preflight](WORK-0006-private-shared-learning/qwen-full-graph-preflight-20261206.md)
   ran on Linux, matched HF eager under the fixed limit and kept both adapter
   buffers through strict capture. Next lower and reopen a real whole-model
   quantized program with verified separate B; the FP32 capture is not deployment.
   The [fixed Linux full-model block-quantized replay](WORK-0006-private-shared-learning/qwen-full-block-split-20261206.md)
   ran all 196 packed block linears and two separate sidecars with a single
   program; the tied embedding and head remained FP32. The initial TorchAO
   comparison showed a sizeable logit discrepancy. Cache-on decode,
   compact embedding/head and real-device gates still need evidence.
   The [packed scale control](WORK-0006-private-shared-learning/qwen-full-block-scale-control-20261206.md)
   matched all 196 packed code/scale pairs but still saw a large paired
   adapter gap after alignment; isolate activation arithmetic and sequence
   position effects next.
   The [first Q/K/V and causal-attention replay](WORK-0006-private-shared-learning/qwen-first-projection-20261206.md)
   did not reproduce the large gap on these five real rows after BF16 scale
   alignment. The V projection still failed the separate exact-zero control.
   The [full residual trace](WORK-0006-private-shared-learning/qwen-full-boundaries-20261206.md)
   preserved the original logits for both sidecars. It found an early token-3
   discrepancy at block 0 MLP and visible growth in later positions after
   block 1 attention. A [same-input MLP control](WORK-0006-private-shared-learning/qwen-first-mlp-20261206.md)
   reproduced the block-0 token-3 jump from one modeled activation-code
   change, not from using different down implementations on identical input.
   A [whole-model intervention](WORK-0006-private-shared-learning/qwen-full-seed-intervention-20261206.md)
   removed almost all of the next-block discrepancy using one reference
   residual row, but only partly reduced the final-logit and paired-adapter
   gaps. A [self-contained one-layer FP32 path](WORK-0006-private-shared-learning/qwen-full-first-down-fp32-20261206.md)
   was close locally against its matched reference but regressed aggregate
   A/B logit RMS versus the fixed original comparator. Keep the existing
   baseline; do not promote the larger variant.
   The [fixed Linux cached split replay](WORK-0006-private-shared-learning/qwen-full-cached-split-20261206.md)
   demonstrated cache history and exact A/B/A reopen with the same packed
   matrices and PTDs, but one of two prefixes diverged numerically from the
   uncached graph. Keep it as a laboratory candidate. Android execution,
   activation/rollback and privacy remain pending.

The [R block-9 native replay probe](WORK-0006-private-shared-learning/qwen-r-attention-seed-20261206.md)
matched the original trace and executed Q/K/V/O weights, but the compact
replay exceeded its fixed row-0 tolerance in both modes. Resolve the common
replay error before attributing the later gap to a row-2 exchange. This
does not supersede the S holdout or Android/device gates.

The [uncached stage trace](WORK-0006-private-shared-learning/qwen-r-attention-row0-20261206.md)
localizes its compact row-0 replay error upstream of SDPA: from native
operands each downstream stage replays bitwise. Cached stage binding
and the actual row-2 exchange are still open.

The [cached counterpart](WORK-0006-private-shared-learning/qwen-r-cached-attention-row0-20261206.md)
also matches each downstream stage on actual native inputs, including a
masked-cache-tail control. The original compact operand replay remains
out of tolerance, and a signed actual K/V donor intervention is still
needed to test local causality.

The [native signed K/V intervention](WORK-0006-private-shared-learning/qwen-r-attention-kv-exchange-20261206.md)
now reproduces the later local residual difference on synthetic R in
both directions when both parts of slot 2 are exchanged. This scoped
result is neither an implementation fix nor a result on real Android
outputs, generalization, or private network operation.

The [train-derived bilingual task comparator](WORK-0006-private-shared-learning/evidence.md#train-derived-public-development-comparators)
outscored unchanged Qwen by a wide margin in the development cohort.
Qwen's frozen letter rubric collapses to one English code and two
Hungarian codes. A future adapter must earn a more meaningful comparison;
the untouched test and actual product-quality gates remain open.

The [fixed letter/order diagnostic](WORK-0006-private-shared-learning/evidence.md#frozen-development-menu-remapping-diagnostic)
shows strong menu sensitivity in the frozen development rubric without
a useful replacement. Keep v1 and its final test untouched. Test a
separate semantic objective only if its design is frozen first.

The [host-only Android bundle preflight](WORK-0006-private-shared-learning/android-split-device-runner-20261206.md#check-the-exact-bundle-without-a-connected-device)
rechecks the exact staged five-file synthetic fixture independently of
ADB. The real authorized target, app-private restart and actual Qwen
remain separate gates.

The [host process-exit activation reference](WORK-0006-private-shared-learning/android-split-activation-host-20261206.md)
preserves transaction boundaries and explicit rollback for the pinned
synthetic pair, without loading it. Android still has no PTD activation
binding and device replay remains open.

## Working rules

Capture acceptance evidence and exact revision for each slice. Keep one
accountable journal owner. Preserve existing branches; never force-push or
merge the default branch. Branch commits are review candidates, not sprint
closure. Apply the repository's independent review and security/release gates.
Only escalate a real dependency, a shared decision, or an owner-controlled
release choice. Continue after verified WORK-0008; stop on owner cancellation or approval of
the demonstrated product goals. Pause if all meaningful work is blocked.
