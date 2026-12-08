# Agent journal: glados

Owner: glados. Persona: Pragmatic Rust systems engineer (desktop-node).
Follow [agent meeting rules](../../docs/operations/agent-meetings.md).

## Iteration 1 - WORK-0010 desktop CLI recovery

Run `goal-cli-recovery-20261205`, baseline `fe57cfb61e6f1950e0da05658640b0620552439f`.
Added a CLI recovery hint and the cross-process diagnostic recovery regression;
see [WORK-0010 evidence](../WORK-0010-local-task-storage/evidence.md).
No scope expansion to network jobs or privacy. Prior Glados activity is recorded
in [the MVP checkpoint](../GOAL-MVP.md) and its linked evidence. Independent
exact-revision review remains open.

## Iteration 2 - WORK-0003 arithmetic reference

Run `goal-projection-reference-20261205`, desktop engineering role retained.
Built and ran the local synthetic reference for both planned sizes, with zero
integer discrepancies in 70 cases. [Evidence](../WORK-0003-privacy-primitive-selection/evidence.md#stage-a-plaintext-reference-2026-12-05).
The probe establishes numerical comparability, not privacy. No peer meeting
or review held for this revision. Next: separate authenticated connection
work from the reviewed private backend experiment and carry the observed
fixtures forward.

## Iteration 3 - WORK-0004 authenticated host probe

Run `goal-noise-host-20261205`, baseline `2657c79133bf1b6e4c2b7cefef0d00511b4c9277`.
Separate locked libp2p/Noise probe built on Linux Rust 1.88.0. Correct identity
ping, wrong expected identity rejection and correct retry passed as subprocess
tests. [Evidence](../WORK-0004-session-conformance/evidence.md#authenticated-host-transport-candidate).
No independent reviewer ran; the old lab remains unchanged.

## Meeting after iteration 3 - asynchronous read and open questions

Historical records read 2026-12-05 UTC (no active respondents available;
this is an asynchronous checkpoint, not a live meeting or consent):

- `protocol-impl.md` iteration 5, SHA-256 `1d24d399fb7b1723061110ad497a147450b1702cc323b09500280028777f3641`: preserves lab bounds and makes no auth claim.
- `protocol-security-review.md` iteration 5, SHA-256 `856ebe32d44667ca71ee447bc1aae1ac8b287f3a23a6cdc5e5c0382b46e7588e`: prior review was exact-commit and lab-only.
- `interop-peer.md` iteration 5, SHA-256 `f6eae41649126c2c7a36ef12c689d28eee2b61523955fa9533c4c8efba131c09`: prior process tests were plaintext synthetic conformance, not Android.
- `inference-android.md`, SHA-256 `32e1fab1739c53376459866c7ca6e56a91104a6dfa6b81b76387fc0af6b176dc`: historical Android work did not review this native toolchain choice.
- `math.md`, SHA-256 `1de005ac65f61b85288bb5b1df1b251d95c1e81373bee48db6fa9b408347205c`: compare actual cost and keep transport separate from protected computation.

- Read: work/agent-journals/protocol-impl.md | bytes: 18304 | sha256: 1d24d399fb7b1723061110ad497a147450b1702cc323b09500280028777f3641
- Read: work/agent-journals/protocol-security-review.md | bytes: 18204 | sha256: 856ebe32d44667ca71ee447bc1aae1ac8b287f3a23a6cdc5e5c0382b46e7588e
- Read: work/agent-journals/interop-peer.md | bytes: 23674 | sha256: f6eae41649126c2c7a36ef12c689d28eee2b61523955fa9533c4c8efba131c09
- Read: work/agent-journals/inference-android.md | bytes: 50731 | sha256: 32e1fab1739c53376459866c7ca6e56a91104a6dfa6b81b76387fc0af6b176dc
- Read: work/agent-journals/math.md | bytes: 13212 | sha256: 1de005ac65f61b85288bb5b1df1b251d95c1e81373bee48db6fa9b408347205c

| ID | WORK | Concrete next decision | Respondent | Status |
| --- | --- | --- | --- | --- |
| G3-Q1 | WORK-0004 | Which independently verified pairing artifact binds PeerId on both devices? Keep application authorization off until specified. | protocol/security | open |
| G3-Q2 | WORK-0004 | Does the pinned Noise stack link with the app's Android target and pinned NDK? Run an isolated linked build before bridge changes. | android | open |
| G3-Q3 | WORK-0004 | What byte and time limits belong on the first versioned synthetic request? Reuse existing lab limits only after checking the new codec. | protocol | open |
| G3-Q4 | WORK-0004 | Which separate peer can confirm wrong identity and version behavior rather than reusing the Rust implementation? Keep acceptance pending. | interop | open |
| G3-Q5 | WORK-0003/0005 | Which end-to-end timings exclude fixture generation but include real preprocessing and cleanup? Keep plaintext timings as a comparator only. | math/security | open |

Continue independently with isolated Android toolchain evidence; no shared
trust/codec choice or signed-off acceptance inferred from silence.

## Iteration 4 - WORK-0006 frozen-factor arithmetic

Run `goal-freeze-a-round-20261205`, baseline `dee710355ece094a17f8c794e0624e37dc645baf`.
Read the actual Research–Math exchange: independently derived common-A
aggregation and agreed on the public-fixture boundary; the Qwen quality and
privacy gates remain separate. Implemented the small exact arithmetic probe,
a synthetic held-out comparison, and four local tests.
[Evidence](../WORK-0006-private-shared-learning/evidence.md#frozen-factor-aggregation-and-synthetic-learning-probe-2026-12-05).
No new WORK-0004 conclusions or exact-revision review inferred. G3 questions
remain open; next shared-learning work can prepare a pinned evaluation protocol
without changing Android or the unapproved privacy profile.

## Iteration 5 - WORK-0004 pinned Android link check

Run `goal-noise-android-20261205`, baseline `b539932890549d23495885276e6eb5784f17b623`.
Worked on G3-Q2 without changing the app or the pairing or privacy contract.
Used Google's pinned NDK 27.0.12077973 and the existing Noise lockfile with
Rust 1.88.0. [Recorded build evidence](../WORK-0004-session-conformance/evidence.md#android-arm64-linkage-probe).
No physical handset or independently written device peer was available.
G3-Q1 and G3-Q3–Q5 remain open; the observed linkage is an implementation
check, not independent review or a peer's answer.

## Iteration 6 - WORK-0004 synthetic job

Run `goal-noise-square-20261205`, baseline `1e818890fdac8d7cc478c24e32b4f0a3dfe4b012`.
Ran a bounded public job over pinned Noise peers, fixed a transport teardown
race, and verified the host and Android build paths. See
[the evidence](../WORK-0004-session-conformance/evidence.md#bilaterally-pinned-synthetic-job).
This partially addresses G3-Q2/Q3 in the lab only. Qualified review, production
trust and the physical device gate remain open.

## Meeting after iteration 6 - asynchronous read and open questions

2026-12-05 UTC. The latest historical journals were read for previous limits:
protocol and interop were host-only; security findings were revision-scoped;
product-review did not run a real device; Math distinguished transport and
private operation evidence. No live respondents, peer decision or approval.

- Read: work/agent-journals/protocol-impl.md | bytes: 18304 | sha256: 1d24d399fb7b1723061110ad497a147450b1702cc323b09500280028777f3641
- Read: work/agent-journals/protocol-security-review.md | bytes: 18204 | sha256: 856ebe32d44667ca71ee447bc1aae1ac8b287f3a23a6cdc5e5c0382b46e7588e
- Read: work/agent-journals/interop-peer.md | bytes: 23674 | sha256: f6eae41649126c2c7a36ef12c689d28eee2b61523955fa9533c4c8efba131c09
- Read: work/agent-journals/product-review.md | bytes: 55533 | sha256: 78997d35c807cf5bcba3702fc34c4bb7021e111a6fd31f81d1fdb1de6ac9299d
- Read: work/agent-journals/math.md | bytes: 13212 | sha256: 1de005ac65f61b85288bb5b1df1b251d95c1e81373bee48db6fa9b408347205c

| ID | WORK | Concrete next decision | Respondent | Status |
| --- | --- | --- | --- | --- |
| G6-Q1 | WORK-0004 | Confirm the Android process can reach the authorized Linux listener over a named private network. Keep the arm64 linker result separate. | android | open |
| G6-Q2 | WORK-0004 | Verify exact frame and protocol IDs with a separately authored requester, not another instance of this Rust binary. | interop | open |
| G6-Q3 | WORK-0004 | Determine whether app pairing should use a verified QR fingerprint or a passcode-bound channel, including expiration and key replacement; no automatic pairing. | protocol/security | open |
| G6-Q4 | WORK-0004 | Decide how the real runtime will acknowledge result receipt and replay-safe task completion without treating local stream flush as delivery. | protocol | open |
| G6-Q5 | WORK-0006 | Freeze paired holdouts and the pooled control before training to separate added-data effect from the benefit of the network round. | math/research | open |

Continue public-fixture evaluation and independent local learning preparation;
do not infer shared decisions or release approval from unanswered questions.

## Iteration 7 - WORK-0006 bilingual holdout split

Run `goal-sib200-split-20261205`, baseline `f9282c3fb98bcd21f49f5a3e086558c257be1766`.
Audited the pinned local corpus by grouped FLORES ID and produced the two
deterministic client shards for the Research–Math plan (G6-Q5).
[Evidence](../WORK-0006-private-shared-learning/evidence.md#bilingual-holdout-split-audit-2026-12-05).
Four tests passed. No training, user data, device or approval claim.
Next freeze prompts/metrics, numeric acceptance thresholds, and pooled control.

## Iteration 8 - WORK-0002 Linux reference input staging

Run `goal-linux-qwen-assets-20261205`, baseline `54e55ac8d432e92ca0b7aa538b03f7038d7c360c`.
Staged immutable model inputs using a hash-checking standard-library tool.
Prepared one official verified CPU wheel as a candidate for an isolated
Linux dependency lock, without altering the Windows lock. No weights loaded,
inference executed, or Android evidence claimed.
[Evidence](../WORK-0002-model-accelerator-baseline/evidence.md#pinned-linux-reference-input-staging).

## Iteration 9 - WORK-0002 pinned Linux CPU reference

Run `goal-linux-qwen-reference-20261205`, baseline `5d294607bdece3355279c4d1516f7a15bfc5e048`.
Resolved a separate x86_64 CPython 3.12 inference-only lock and added a runner
which reuses the public Hungarian fixture and scoring from the pinned Windows
harness without changing the Windows path. Results and unresolved limits:
[Linux CPU reference](../WORK-0002-model-accelerator-baseline/evidence.md#pinned-linux-cpu-reference).

## Meeting after iteration 9 - asynchronous read and open questions

2026-12-05 UTC. The historical Research/Math exchange bounds transport and
privacy separately. The Android and quality journals retain distinct export,
device, and unexplained numerical drift gates; the independent reviewer records
a verdict only for a prior bounded snapshot. No live peer answer or new
independent-review verdict is recorded.

- Read: work/agent-journals/research.md | bytes: 13013 | sha256: 06e0deb098d2819b93ce06e1799498c8dc0f213f5d35ecd7153b273311e51fd7
- Read: work/agent-journals/math.md | bytes: 13212 | sha256: 1de005ac65f61b85288bb5b1df1b251d95c1e81373bee48db6fa9b408347205c
- Read: work/agent-journals/inference-android.md | bytes: 50731 | sha256: 32e1fab1739c53376459866c7ca6e56a91104a6dfa6b81b76387fc0af6b176dc
- Read: work/agent-journals/independent-review.md | bytes: 17925 | sha256: 48753f2bc3d8ae956bbb95144695ac9a3a7d7089c5a376bcf6ecd9b050700819
- Read: work/agent-journals/quality-review-successor.md | bytes: 53478 | sha256: c6736e241160cf17158225a093de6b44d1e50f9a3d230adb1c338c11c81a3f59

| ID | WORK | Concrete next decision | Respondent | Status |
| --- | --- | --- | --- | --- |
| G9-Q1 | WORK-0002 | Check whether identical G01 tokenizer and token digests survive the official Linux CPU wheel versus the recorded Windows state; reopen drift investigation on a mismatch. | quality review | open |
| G9-Q2 | WORK-0002 | Which compact export matches frozen Hungarian input IDs at at least the seven deterministic cases before the next physical A72 run? | Android inference | open |
| G9-Q3 | WORK-0006 | Before training, bind the paired SIB-200 group scoring and a matched-budget pooled comparator without counting G01 as a training sample. | Math | open |
| G9-Q4 | WORK-0006 | Identify the exact pinned split-export config and a safetensors-only injection point for two distinct synthetic adapters; no legacy pickle. | Research | open |
| G9-Q5 | WORK-0002 | Audit this exact Linux lock and local-only harness separately from the already-reviewed Windows artefacts before relying on it as a product gate. | independent review | open |

Continue public-fixture work independently. None of these questions grants
permission to move personal-derived data, approve a runtime, or ship a build.

## Iteration 10 - WORK-0002 effective greedy generation

Run `goal-linux-qwen-greedy-20261205`, baseline `3e98da473c044c7a8299b583caf00f4b621d64d5`.
Research located Transformers' model-default overlay, independently checked
against the installed wheel and the immutable Qwen configuration. The old
call requested greedy but was sampling. Shared Linux/Windows reference code
now opts out explicitly and validates the effective mode before generation.
[Evidence](../WORK-0002-model-accelerator-baseline/evidence.md#effective-greedy-decoding).
Math independently supplied a proposed three-peer exact pooled-gradient
oracle and a same-exposure, multi-local-step counterexample. These handoffs
are not independent exact-revision review. Android and learning acceptance
stay open; neither the model weights nor device sampler changed.

## Iteration 11 - WORK-0006 pooled SGD equality and local-step drift

Run `goal-freeze-a-pooled-control-20261206`, baseline `5c9937200d4dd066ac02fe820515518cde31ff9f`.
Used Math's three uneven synthetic shards to compare an independently
computed pooled gradient against synchronized and multi-local-step
updates. Sample count weighting is explicit; identical exposure is not
equivalent to identical parameter trajectories. Four targeted tests
passed. [Evidence](../WORK-0006-private-shared-learning/evidence.md#exact-pooled-sgd-control-2026-12-06).
No new peer decision on G9-Q3, model training, device result or privacy claim;
next freeze target masks and bilingual metrics under a common budget.

## Iteration 12 - WORK-0006 public bilingual preregistration

Run `goal-sib200-pilot-v1-20261206`, baseline `46ca146d883ba69d064b54d7bf5a7d5ffd4a60b7`.
Pinned the label code, mask, metrics and pilot threshold. Actual local
tokenizer preflight covered all 1,600 train/dev rows (both languages) without
loading Qwen or scoring the test split. [Evidence](../WORK-0006-private-shared-learning/evidence.md#bilingual-public-pilot-preregistration-2026-12-06).
No quality, privacy or activation acceptance.

## Meeting after iteration 12 - asynchronous read and open questions

2026-12-06 UTC. Historical Research and Math journals retain the separation of
synthetic lab controls from validated privacy. Android and quality journals
keep physical-device and compact-artifact evidence separate; the historical
protocol reviewer bounds its verdict to its exact localhost revision. No live
reply to the following questions, new release decision or review is inferred.

- Read: work/agent-journals/research.md | bytes: 13013 | sha256: 06e0deb098d2819b93ce06e1799498c8dc0f213f5d35ecd7153b273311e51fd7
- Read: work/agent-journals/math.md | bytes: 13212 | sha256: 1de005ac65f61b85288bb5b1df1b251d95c1e81373bee48db6fa9b408347205c
- Read: work/agent-journals/inference-android.md | bytes: 50731 | sha256: 32e1fab1739c53376459866c7ca6e56a91104a6dfa6b81b76387fc0af6b176dc
- Read: work/agent-journals/quality-review-successor.md | bytes: 53478 | sha256: c6736e241160cf17158225a093de6b44d1e50f9a3d230adb1c338c11c81a3f59
- Read: work/agent-journals/protocol-security-review.md | bytes: 18204 | sha256: 856ebe32d44667ca71ee447bc1aae1ac8b287f3a23a6cdc5e5c0382b46e7588e

| ID | WORK | Concrete next decision | Respondent | Status |
| --- | --- | --- | --- | --- |
| G12-Q1 | WORK-0006 | Can public Qwen one-step gradients pass the predeclared absolute and relative tolerances with frozen non-B checksums? Run the smallest dev-independent numerical control first. | Math | open |
| G12-Q2 | WORK-0006 | Confirm exact mask shifting makes class tokens the sole supervised targets in both local and pooled Qwen runs; count valid target tokens on the uneven shards. | Research | open |
| G12-Q3 | WORK-0006 | Review that the paired bootstrap resamples FLORES IDs, not language rows, and independent test groups were not used during configuration. | quality review | open |
| G12-Q4 | WORK-0006 | Which pinned split artifacts and hashes must the Android loader bind before it can verify a second adapter after offline restart and roll back safely? | Android inference | open |
| G12-Q5 | WORK-0006 | What cohort and approved privacy-profile criteria are still required before any nonpublic adapter update can leave the phone? Keep denial paths active meanwhile. | security review | open |

Continue public synthetic and model-local work; no private data flow or
shared product signoff is implied.

## Iteration 13 - WORK-0006 unchanged Qwen bilingual development comparator

Run `goal-sib200-dev-baseline-20261206`, baseline `a672537188601c9fc7a9bbf15abdd093b5c292bb`.
Added a dev-only scorer using the shared pinned CPU runtime and restricted
next-token logits. It opens only the two dev files and records aggregate
scores, not raw predictions or prompts. [Evidence](../WORK-0006-private-shared-learning/evidence.md#unchanged-qwen-dev-comparator).
No adapter fitting, test evaluation, release or privacy review. The next
experiment for G12-Q1/Q2 is a small pooled-vs-sharded one-step check.

## Iteration 14 - WORK-0006 first real Qwen adapter numerical control

Run `goal-qwen-freeze-a-one-step-20261206`, baseline `c2fa436bf416aee6dc7977e9f0a4155d23c18715`.
Froze the exact layer, checksummed A/B0, train-only groups, mask and SGD
recipe before execution. Exercised independently computed local and pooled
gradients on the real pinned Qwen CPU reference. [Scalar evidence](../WORK-0006-private-shared-learning/evidence.md#public-qwen-one-step-control).
No device, quality, network or privacy acceptance; G12-Q1/Q2 retain
independent-review status.

## Iteration 15 - WORK-0006 exposure-matched multi-step dev experiment

Run `goal-qwen-multistep-dev-20261206`, baseline `9f59d8b96a888954e7d02d89bd6ee0621b061369`.
Froze the train sample, arms and SGD settings before execution. Implemented
reuse of the verified Qwen adapter layer, dev scorer and masked public
training input. [Evidence](../WORK-0006-private-shared-learning/evidence.md#public-qwen-multi-step-development-control).
Math independently clarified matching exposure does not match local data
diversity or physical compute, and recommended a synchronized rescue control.
Research identified a guarded synthetic in-memory export alternative; no
device, private learning or independent exact-revision review claimed.

## Meeting after iteration 15 - asynchronous read and open questions

2026-12-06 UTC. Historical research and math journals distinguish data
utility from privacy; Android/quality journals keep artifact verification
separate from device acceptance; the protocol reviewer only approved its
prior bounded source. The live Research and Math handoffs inform this run
but do not answer all five next-work questions or supply release approval.

- Read: work/agent-journals/research.md | bytes: 13013 | sha256: 06e0deb098d2819b93ce06e1799498c8dc0f213f5d35ecd7153b273311e51fd7
- Read: work/agent-journals/math.md | bytes: 13212 | sha256: 1de005ac65f61b85288bb5b1df1b251d95c1e81373bee48db6fa9b408347205c
- Read: work/agent-journals/inference-android.md | bytes: 50731 | sha256: 32e1fab1739c53376459866c7ca6e56a91104a6dfa6b81b76387fc0af6b176dc
- Read: work/agent-journals/quality-review-successor.md | bytes: 53478 | sha256: c6736e241160cf17158225a093de6b44d1e50f9a3d230adb1c338c11c81a3f59
- Read: work/agent-journals/protocol-security-review.md | bytes: 18204 | sha256: 856ebe32d44667ca71ee447bc1aae1ac8b287f3a23a6cdc5e5c0382b46e7588e

| ID | WORK | Concrete next decision | Respondent | Status |
| --- | --- | --- | --- | --- |
| G15-Q1 | WORK-0006 | Can two one-step synchronized rounds match pooled under the same exposure and learning rate, and what drift is left with two local steps? | Math | open |
| G15-Q2 | WORK-0006 | Can fixed synthetic A/B variants remain distinguishable after pinned Qwen quantization without reaching pickle or changing immutable base files? | Research | open |
| G15-Q3 | WORK-0006 | On dev, distinguish flat target cross-entropy, label-score margins and actual paired label flips before widening the training budget. | quality review | open |
| G15-Q4 | WORK-0006 | Can an independently produced Android runtime bind foundation and adapter artifact digests through offline restart and failed activation rollback? | Android inference | open |
| G15-Q5 | WORK-0003 | Determine which exact approved profile and cohort assumptions would permit nonpublic update handling; keep local public controls unrelated to that approval. | security review | open |

Continue public lab work. Mathematical and artifact probes are independent
of a qualified privacy profile and of the physical-phone product gate.


## Iteration 16 - WORK-0006 pooled budget diagnostic

Run `goal-qwen-pooled-dose-dev-20261206`, baseline `6eb130d093edb491fad52070b8698e33f28b7605`.
Prespecified a stronger pooled-only trajectory, rechecked the prior short
checkpoint exactly, and measured aggregate CE, eligible-label margins and
pairwise prediction changes. [Evidence](../WORK-0006-private-shared-learning/evidence.md#public-qwen-pooled-budget-diagnostic).
Math independently reviewed the diagnostics source; Research proposed a
same-exposure repeat-versus-fresh-rows control. These are engineering handoffs,
not closure review, mobile evidence or privacy approval.


## Iteration 17 - WORK-0006 pooled coverage and mobile dependency preflight

Run `goal-qwen-pooled-coverage-dev-20261206`, baseline `db12873cafdc350d5d8acbf160602bafc7735cd4`.
Predeclared a narrow/broad coverage contrast and reproduced the narrow
update digests. Math independently checked cohort construction, exposure
and estimand; no generality beyond the fixed block policy.
[Coverage evidence](../WORK-0006-private-shared-learning/evidence.md#public-qwen-coverage-control).
Research confirmed the Windows wheel mismatch and found a tiny external-
constant runtime gate. Staged and statically checked the same-revision
Linux wheel. No export, installed closure or Android acceptance.
This is not independent exact-revision closure review.

## Iteration 18 - WORK-0006 Linux host split artifact control

Run `goal-executorch-split-host-20261206`, baseline `d2d45403087a5aed11807925bc2aa10fd5ac975e`.
Resolved, hash-checked and installed the exact Linux export closure offline.
Separated the changing synthetic tensor into two PTDs and verified both
against one fixed PTE with fresh A→B→A execution. The guarded rejects did
not parse bad bytes. Math supplied the exact-output oracle; Research
verified the pinned upstream APIs and artifact boundaries. [Evidence](../WORK-0006-private-shared-learning/linux-split-host-control-20261206.md).
No quantized Qwen export, Android rollback or exact-revision closure review.

## Meeting after iteration 18 - fixed host artifacts and next boundaries

2026-12-06 UTC. Historical research (iteration 2 bookkeeping) and math
(iteration 1) separate utility, aggregation and qualified privacy; Android
(iteration 14) and quality (iteration 18) keep package and real phone results
separate. Protocol/security (iteration 5) only reviewed its prior bounded
commit. The live Research and Math replies on this wake constrain the host
experiment; unavailable contract owners have not signed off.

- Read: work/agent-journals/research.md | bytes: 13013 | sha256: 06e0deb098d2819b93ce06e1799498c8dc0f213f5d35ecd7153b273311e51fd7
- Read: work/agent-journals/math.md | bytes: 13212 | sha256: 1de005ac65f61b85288bb5b1df1b251d95c1e81373bee48db6fa9b408347205c
- Read: work/agent-journals/inference-android.md | bytes: 50731 | sha256: 32e1fab1739c53376459866c7ca6e56a91104a6dfa6b81b76387fc0af6b176dc
- Read: work/agent-journals/quality-review-successor.md | bytes: 53478 | sha256: c6736e241160cf17158225a093de6b44d1e50f9a3d230adb1c338c11c81a3f59
- Read: work/agent-journals/protocol-security-review.md | bytes: 18204 | sha256: 856ebe32d44667ca71ee447bc1aae1ac8b287f3a23a6cdc5e5c0382b46e7588e

| ID | WORK | Concrete question / next action | Respondent | Status |
| --- | --- | --- | --- | --- |
| G18-Q1 | WORK-0006 | Can fixed outputs distinguish changed data from stale cache while holding graph and foundation fixed? Use two independent inputs and fresh A→B→A opens. | Math | answered in current handoff: exact integer oracle and independent runtime processes; not crash recovery |
| G18-Q2 | WORK-0006 | Where do the pinned APIs place named constants and what does the loader check before activation? Require exactly the external adapter key and verify bytes before parse. | Research | answered in current handoff: external constant selector and explicit data path, layout checks not identity |
| G18-Q3 | WORK-0006 | Will XNNPACK 8da4w keep the intended Qwen update in a sidecar, rather than fold into a backend-owned constant? Compare emitted names, bytes and fixed prefix logits before altering Android. | Android inference | open |
| G18-Q4 | WORK-0006 | What readout-only baseline separates seven-label error from class imbalance before the next optimizer change? Pin train priors and compare per class on unchanged dev. | quality review | open |
| G18-Q5 | WORK-0003/0006 | Which manifest authority, anti-rollback and approved profile cover a peer-derived update after restart? Keep all personal-derived paths closed pending an exact profile. | security review | open |

Continue public synthetic and local readout work; hold Qwen split/Android
and qualified activation claims until their exact checks, device and reviews.
No contract change, independent closure review, or qualified privacy approval
was implied by this meeting.

## Iteration 19 - WORK-0006 synthetic delegated 8da4w split control

Run `goal-xnnpack-8da4w-split-20261206`, baseline `2619b3d24b8a97af627cc687c9b21a4b6b3ddd61`.
Checked packed weight and BF16 scale locations in the emitted delegate, then
verified one PTE with separate FP32 PTDs through fresh A→B→A. The fixed
numerical reference gate failed on both off-grid inputs; a matched-scale
comparison traced the toy discrepancy to BF16 scale rounding. [Evidence](../WORK-0006-private-shared-learning/xnnpack-8da4w-split-control-20261206.md).
Research grounded the pinned quantizer/partitioner and Math separated
adapter and quantization diagnostics. Exact revision closure review,
Qwen export, Android runtime and qualified privacy remain open.


## Iteration 20 - WORK-0006 real Qwen projection split host control

Run `goal-qwen-projection-split-20261206`, baseline `7d5f3d96afb228afb729bdba3c850aa165155e99`.
Used verified official single-tensor safetensors and a narrow packed
linear allowlist after observing generic delegation capture both adapter
linears. Checked exact portable permutation/mm instructions, external B
layout, both independent rank axes and fresh reopening on Linux. The
preregistered exact-zero foundation control failed with identical
small residuals under both PTDs. [Evidence](../WORK-0006-private-shared-learning/qwen-projection-8da4w-split-results.md).
Research inspected pinned shape/portable registry; Math supplied
independent-oracle checks. No full Qwen, Android, privacy or closure
review. Next investigate safe full-model graph and fixed-prefix gates.

## Iteration 21 - WORK-0006 full pinned Qwen FP32 graph

Run `goal-qwen-full-graph-preflight-20261206`, baseline `ef9210c2dc3d1784f03ae2c5d3e6bd85d50e8539`.
Verified the complete 28-layer model, both bit-identical saved head and embedding
entries, full eager logits vs HF, and fixed-shape stepwise KV recomputation.
Captured the full uncached graph with independent A and B buffers and verified
in-process synthetic B substitution and exact A restoration. A modified params
file was rejected before load. [Evidence](../WORK-0006-private-shared-learning/qwen-full-graph-preflight-20261206.md).
Not quantized lowering, persistent activation, Android, privacy or independent
closure review.

## Meeting after iteration 21 - full Qwen graph vs. Android runtime

2026-12-06 UTC. Peer-journal snapshots below are the checked-out revisions
at `ef9210c2dc3d1784f03ae2c5d3e6bd85d50e8539`, not evidence of live
attendance. Research and Math separately responded on this run. Android,
quality and security rows remain open; historical peer findings are not consent.

- Read: work/agent-journals/android-shell.md | bytes: 42114 | sha256: 23a3b11b6241ff25e60525c67bcc047f8dcaef7fc6aa33b332394c2515fe0851
- Read: work/agent-journals/delivery-review.md | bytes: 25097 | sha256: 00b9d57e5168ea2a06d4bfb08741d3b2b0c26f0dc3858b1f6c2e8df8b95a1bb5
- Read: work/agent-journals/hive-review.md | bytes: 2825 | sha256: c68a80e833bfbb9c2cbc66a80d197dff21fc4f06b53344187fe53670d730f615
- Read: work/agent-journals/independent-review.md | bytes: 17925 | sha256: 48753f2bc3d8ae956bbb95144695ac9a3a7d7089c5a376bcf6ecd9b050700819
- Read: work/agent-journals/inference-android.md | bytes: 50731 | sha256: 32e1fab1739c53376459866c7ca6e56a91104a6dfa6b81b76387fc0af6b176dc
- Read: work/agent-journals/inference-native.md | bytes: 30124 | sha256: d2e7f33c08145ec5de79f76237fea3719d10fc9c61a900f2e7a7c391669527e1
- Read: work/agent-journals/interop-peer.md | bytes: 23674 | sha256: f6eae41649126c2c7a36ef12c689d28eee2b61523955fa9533c4c8efba131c09
- Read: work/agent-journals/math.md | bytes: 13212 | sha256: 1de005ac65f61b85288bb5b1df1b251d95c1e81373bee48db6fa9b408347205c
- Read: work/agent-journals/phone-staging.md | bytes: 4642 | sha256: d3d8224d0f6992bed33ada4ed72ecfad1afe96e72b1b970b2ba7e0235d1db437
- Read: work/agent-journals/primary.md | bytes: 164246 | sha256: 00aef7515fd355dd7742c9bf31fd10f97a353423ec94ace95912ffd6f3075b3d
- Read: work/agent-journals/product-review.md | bytes: 55533 | sha256: 78997d35c807cf5bcba3702fc34c4bb7021e111a6fd31f81d1fdb1de6ac9299d
- Read: work/agent-journals/protocol-impl.md | bytes: 18304 | sha256: 1d24d399fb7b1723061110ad497a147450b1702cc323b09500280028777f3641
- Read: work/agent-journals/protocol-security-review.md | bytes: 18204 | sha256: 856ebe32d44667ca71ee447bc1aae1ac8b287f3a23a6cdc5e5c0382b46e7588e
- Read: work/agent-journals/quality-review-successor.md | bytes: 53478 | sha256: c6736e241160cf17158225a093de6b44d1e50f9a3d230adb1c338c11c81a3f59
- Read: work/agent-journals/research.md | bytes: 13013 | sha256: 06e0deb098d2819b93ce06e1799498c8dc0f213f5d35ecd7153b273311e51fd7
- Read: work/agent-journals/sqlite-layer.md | bytes: 52709 | sha256: c33b5c7826d1b7d8f436d87c45924f7c04fd4e77d50912708467c4d736721d68

| ID | WORK | Concrete question / next action | Respondent | Status |
| --- | --- | --- | --- | --- |
| G21-Q1 | WORK-0006 / fixed foundation | GlaDOS: Does the actual 28-layer FP32 implementation agree with HF before lowering? Check every logit on two fixed prefixes and validate each mapped BF16 tensor layout. | Research | Research replied: pin eager architecture, strict safetensors, QK norm and actual tying. The probe found duplicate serialized head/embedding entries with bit-identical values; never assume omission. |
| G21-Q2 | WORK-0006 / cache lifecycle | GlaDOS: For the fixed-shape cache, what position input separates indexing bugs from quantization? Compare explicit single-token positions against whole-prefix recomputation. | Research | Research replied: fixed shape uses explicit positions, while dynamic shape uses a start position. Do not equate static storage with fixed graph shape. Pinned production cached export remains open. |
| G21-Q3 | WORK-0006 / adapter semantics | GlaDOS: What should adapter restoration prove at full-logit level? Check A/B/A and finite outputs; do not assume a linear full-logit perturbation. | Math | Math replied: independent delta oracle only at the projection; full logits pass through nonlinear normalization/MLP. Separate deterministic repeat, signal, cross-backend and utility gates. |
| G21-Q4 | WORK-0006 / Android restart | Math: Can the actual Android runtime reject old cache handles after an adapter switch and match a fresh run on a different prefix? | Android inference | Open with Android inference. Math notes the final layer's output projection happens after its K/V are formed, so matching same-prefix K/V does not prove invalidation. |
| G21-Q5 | WORK-0006 / quantized utility | Math: How much adapter-logit signal survives 8da4w across matched contexts, separately from precision noise? | quality review / Android inference | Open with quality/Android. Calibrate on separate public inputs before confirmation; report margins and no held-out utility claim. |
| G21-Q6 | WORK-0003/0006 / approval | GlaDOS: Who verifies manifest authority, downgrade prevention and the exact approved privacy profile before accepting peer-derived sidecars? | protocol/security | Open with protocol/security. Local synthetic tensors do not authorize any peer-derived adapter. |

Next: lower a pinned full graph with explicit delegation ownership, verify the
external B layout and run fresh-process artifact checks separately from
semantic cache reset. Preserve the existing single-projection zero failure.
This meeting is not exact-revision closure review or privacy approval.

## Iteration 22 - WORK-0006 full-block 8da4w split artifact

Run `goal-qwen-full-split-blocks-20261206`, baseline `2e9bf6b1b6a90753a0caed6ca6c8706056b55966`.
Executed the five-token full Qwen forward through one Linux ExecuTorch
file, with all 196 block linears delegated, FP32 tied embedding/head and
an external synthetic B in either of two sidecars. Fresh process A→B→A
showed a real signal and exact A restoration; wrong digest was rejected
before loading. [Evidence](../WORK-0006-private-shared-learning/qwen-full-block-split-20261206.md).
The stricter serial repeat reproduced the three artifact digests and both
output digests exactly; its TorchAO delta disagreement was comparable to
the adapter signal. Preserve that as an open numerical issue, not parity.
No packed cached-decode artifact, device proof, quality, privacy, or
independent sprint closure review. The previous meeting governs this
iteration; next meeting due after 24 and before 25.

## Iteration 23 - WORK-0006 full-block paired packed-byte and scale control

Run `goal-qwen-full-block-scale-control-20261206`, baseline `345f82b0d445fad0154acc2f7fc7764bd9705e34`.
Audited actual digest-bound PTE segment contents, avoiding re-lowering.
All 196 shape/weight/BF16-scale tuples matched as a multiset. Replayed
both output hashes and saw lower RMS of each arm under scale alignment,
but no reduction in paired adapter RMS. Later-position residuals
remained. [Evidence](../WORK-0006-private-shared-learning/qwen-full-block-scale-control-20261206.md).
Research inspected filter/segment addressing and scale rounding;
Math separated same-input activation and weight-scale contrasts
from nonlinear suffix propagation. No live reviewer approved the latest
commit, no parity threshold was waived, and the next formal meeting is
due after iteration 24, before 25.

## Iteration 24 - WORK-0006 first real Q/K/V and causal control

Run `goal-qwen-first-projection-20261206`, baseline `7f9f9992e8a6f23d0128d34884f9f5087387b67f`.
Executed the five shared real post-norm rows through three verified packed
delegates and through matched-scale TorchAO. Tested identical rows under
permutation, duplication and perturbed neighbors, and replayed the same
Q/K/V through a separate portable causal attention core with a double
reference. Neither first-layer test reproduced the intact-model gap; the
separate all-zero V case failed. [Evidence](../WORK-0006-private-shared-learning/qwen-first-projection-20261206.md).
No full-model cause, mobile lifecycle or review approval inferred.

## Meeting after iteration 24 - first projection and later residual controls

2026-12-06 UTC. These checked-out peer journal snapshots correspond to
7f9f9992e8a6f23d0128d34884f9f5087387b67f. Research and Math responded
separately on this run and cross-checked the plan. No other live attendance,
qualified reviewer sign-off or approval was established.

- Read: work/agent-journals/android-shell.md | bytes: 42114 | sha256: 23a3b11b6241ff25e60525c67bcc047f8dcaef7fc6aa33b332394c2515fe0851
- Read: work/agent-journals/delivery-review.md | bytes: 25097 | sha256: 00b9d57e5168ea2a06d4bfb08741d3b2b0c26f0dc3858b1f6c2e8df8b95a1bb5
- Read: work/agent-journals/hive-review.md | bytes: 2825 | sha256: c68a80e833bfbb9c2cbc66a80d197dff21fc4f06b53344187fe53670d730f615
- Read: work/agent-journals/independent-review.md | bytes: 17925 | sha256: 48753f2bc3d8ae956bbb95144695ac9a3a7d7089c5a376bcf6ecd9b050700819
- Read: work/agent-journals/inference-android.md | bytes: 50731 | sha256: 32e1fab1739c53376459866c7ca6e56a91104a6dfa6b81b76387fc0af6b176dc
- Read: work/agent-journals/inference-native.md | bytes: 30124 | sha256: d2e7f33c08145ec5de79f76237fea3719d10fc9c61a900f2e7a7c391669527e1
- Read: work/agent-journals/interop-peer.md | bytes: 23674 | sha256: f6eae41649126c2c7a36ef12c689d28eee2b61523955fa9533c4c8efba131c09
- Read: work/agent-journals/math.md | bytes: 13212 | sha256: 1de005ac65f61b85288bb5b1df1b251d95c1e81373bee48db6fa9b408347205c
- Read: work/agent-journals/phone-staging.md | bytes: 4642 | sha256: d3d8224d0f6992bed33ada4ed72ecfad1afe96e72b1b970b2ba7e0235d1db437
- Read: work/agent-journals/primary.md | bytes: 164246 | sha256: 00aef7515fd355dd7742c9bf31fd10f97a353423ec94ace95912ffd6f3075b3d
- Read: work/agent-journals/product-review.md | bytes: 55533 | sha256: 78997d35c807cf5bcba3702fc34c4bb7021e111a6fd31f81d1fdb1de6ac9299d
- Read: work/agent-journals/protocol-impl.md | bytes: 18304 | sha256: 1d24d399fb7b1723061110ad497a147450b1702cc323b09500280028777f3641
- Read: work/agent-journals/protocol-security-review.md | bytes: 18204 | sha256: 856ebe32d44667ca71ee447bc1aae1ac8b287f3a23a6cdc5e5c0382b46e7588e
- Read: work/agent-journals/quality-review-successor.md | bytes: 53478 | sha256: c6736e241160cf17158225a093de6b44d1e50f9a3d230adb1c338c11c81a3f59
- Read: work/agent-journals/research.md | bytes: 13013 | sha256: 06e0deb098d2819b93ce06e1799498c8dc0f213f5d35ecd7153b273311e51fd7
- Read: work/agent-journals/sqlite-layer.md | bytes: 52709 | sha256: c33b5c7826d1b7d8f436d87c45924f7c04fd4e77d50912708467c4d736721d68

| ID | WORK | Concrete question / next action | Respondent | Status |
| --- | --- | --- | --- | --- |
| G24-Q1 | WORK-0006 / dynamic activation | GlaDOS: What rules out neighboring tokens changing a dynamic activation row? Permute and duplicate rows, then perturb only a neighbor without changing dispatch shape. | Research | Research replied: same shape and untouched input bytes are essential. All three measured target-row controls agreed exactly. |
| G24-Q2 | WORK-0006 / numerical comparator | GlaDOS: How should a grouped integer reference and scale rounding be separated from a kernel diagnosis? | Math | Math replied: same-row int64 dots and FP64 scaled sums; inspect actual dispatched codes before claiming kernel arithmetic cause. The source qd8 model is a hypothesis, not a readback. |
| G24-Q3 | WORK-0006 / causal attention | Research: If common Q/K/V is supplied after norm and RoPE, does portable attention still disagree at later positions? Use fixed mask and future-perturbation control. | GlaDOS | Separate Linux core stayed within 1.42e-6 of eager. First output equals V, future perturbation did not affect earlier positions. Does not close intact-model localization. |
| G24-Q4 | WORK-0006 / packed identity | Math: Are first Q/K/V payloads tied to exact serialized full-model FQNs rather than equal only by multiset? | GlaDOS | Three compact PTE payloads match rebuilt pairs and occur in the full inventory. Exact full-artifact FQN binding remains an open instrumentation question. |
| G24-Q5 | WORK-0006 / exact zero | GlaDOS: Does the V zero residual persist across a second device backend with an exact-zero contract? | Android inference | Open. This Linux run found another real projection counterexample; retain the gate and compare on real hardware. |
| G24-Q6 | WORK-0003/0006 / adapter authority | GlaDOS: Can a learned sidecar be admitted with a separately verified protection profile, crash-safe activation and independent review? | protocol/security and Android inference | Open. Local synthetic artifact tests do not authorize peer updates or activation. |

Next independent work: bracket full-graph errors at layer 0 and later
residual boundaries using the fixed public prefix. Cross-device, protection,
and release decisions remain pending their own evidence and owners.

## Iteration 25 - WORK-0006 intact-graph Qwen residual localization

Run `goal-qwen-full-boundaries-20261206`, baseline `eec85ec647e6f1031b52c5600021640cd4bf4ae4`.
Added outputs for all 56 existing attention/MLP residuals. Four fresh
Linux executions with the same two sidecars reproduced both original
final logit outputs and deterministic tap values. All 196 ordered packed
payload pairs and both original PTDs matched. The first prominent seed
appeared at token 3 after block 0 MLP; token 3 and 4 errors grew after block
1 attention, well before the final adapter. Research proposed output-only
instrumentation and strict baseline replay; Math proposed position-specific
absolute and scaled RMS, plus crossed same-input follow-up. Neither is
approval of this revision. [Evidence](../WORK-0006-private-shared-learning/qwen-full-boundaries-20261206.md).
Next cross backend and captured input for block 0 MLP, then test propagation
through the next attention under the same mask. Exact-zero, Android and
protection gates remain open. Next meeting after iteration 27, before 28.

## Iteration 26 - WORK-0006 real block-0 MLP threshold isolation

Run `goal-qwen-first-mlp-20261206`, baseline `9aa0403f83b3fe4322671ca6d1b3fdc2850e7783`.
Crossed both implementations on both real post-attention residuals. The
compact paths reproduced the intact block output exactly. Swapped product
inputs at fixed down backend, then reproduced the same-token jump at the
actual source-model disagreement channel using a fixed-extrema crossover.
Research proposed the fixed-shape threshold intervention and packed
execution-order FQN check; Math proposed vector effects and fixed-scale
contrast. No dispatched kernel code readback, general parity inference, mobile,
utility, private learning or independent review. [Evidence](../WORK-0006-private-shared-learning/qwen-first-mlp-20261206.md).
Next test block-1 causal propagation and bounded arithmetic mitigation.
Formal meeting remains due after iteration 27, before 28.

## Iteration 27 - WORK-0006 whole-model causal suppression test

Run `goal-qwen-full-seed-intervention-20261206`, baseline `3580b9d2ca7e7ff9ad8e06977fb1df9fa620b1ff`.
Inserted a real selectable probe input at one pinned early residual. Unpatched
native A/B and reopened A, the first two blocks' no-op check values, and all
196 ordered packed payloads preserved prior evidence. A row-3 replacement
removed over 99.96% of next-block attention RMS error at both later positions,
but final RMS and B−A only partly improved. Reverse substitution and future
control separated causal contribution from general parity or benefit.
[Evidence](../WORK-0006-private-shared-learning/qwen-full-seed-intervention-20261206.md).
No physical device, cache, exact-zero, private learning or release gate
closed. Diagnostic uses a reference row and is not a deployable fix.

## Meeting after iteration 27 - whole-model suppression versus product evidence

2026-12-06 UTC. These checked-out peer journal snapshots correspond to
3580b9d2ca7e7ff9ad8e06977fb1df9fa620b1ff. Research and Math replied separately
in this run; historical journals do not imply any other live participation,
qualified sign-off or approval.

- Read: work/agent-journals/android-shell.md | bytes: 42114 | sha256: 23a3b11b6241ff25e60525c67bcc047f8dcaef7fc6aa33b332394c2515fe0851
- Read: work/agent-journals/delivery-review.md | bytes: 25097 | sha256: 00b9d57e5168ea2a06d4bfb08741d3b2b0c26f0dc3858b1f6c2e8df8b95a1bb5
- Read: work/agent-journals/hive-review.md | bytes: 2825 | sha256: c68a80e833bfbb9c2cbc66a80d197dff21fc4f06b53344187fe53670d730f615
- Read: work/agent-journals/independent-review.md | bytes: 17925 | sha256: 48753f2bc3d8ae956bbb95144695ac9a3a7d7089c5a376bcf6ecd9b050700819
- Read: work/agent-journals/inference-android.md | bytes: 50731 | sha256: 32e1fab1739c53376459866c7ca6e56a91104a6dfa6b81b76387fc0af6b176dc
- Read: work/agent-journals/inference-native.md | bytes: 30124 | sha256: d2e7f33c08145ec5de79f76237fea3719d10fc9c61a900f2e7a7c391669527e1
- Read: work/agent-journals/interop-peer.md | bytes: 23674 | sha256: f6eae41649126c2c7a36ef12c689d28eee2b61523955fa9533c4c8efba131c09
- Read: work/agent-journals/math.md | bytes: 13212 | sha256: 1de005ac65f61b85288bb5b1df1b251d95c1e81373bee48db6fa9b408347205c
- Read: work/agent-journals/phone-staging.md | bytes: 4642 | sha256: d3d8224d0f6992bed33ada4ed72ecfad1afe96e72b1b970b2ba7e0235d1db437
- Read: work/agent-journals/primary.md | bytes: 164246 | sha256: 00aef7515fd355dd7742c9bf31fd10f97a353423ec94ace95912ffd6f3075b3d
- Read: work/agent-journals/product-review.md | bytes: 55533 | sha256: 78997d35c807cf5bcba3702fc34c4bb7021e111a6fd31f81d1fdb1de6ac9299d
- Read: work/agent-journals/protocol-impl.md | bytes: 18304 | sha256: 1d24d399fb7b1723061110ad497a147450b1702cc323b09500280028777f3641
- Read: work/agent-journals/protocol-security-review.md | bytes: 18204 | sha256: 856ebe32d44667ca71ee447bc1aae1ac8b287f3a23a6cdc5e5c0382b46e7588e
- Read: work/agent-journals/quality-review-successor.md | bytes: 53478 | sha256: c6736e241160cf17158225a093de6b44d1e50f9a3d230adb1c338c11c81a3f59
- Read: work/agent-journals/research.md | bytes: 13013 | sha256: 06e0deb098d2819b93ce06e1799498c8dc0f213f5d35ecd7153b273311e51fd7
- Read: work/agent-journals/sqlite-layer.md | bytes: 52709 | sha256: c33b5c7826d1b7d8f436d87c45924f7c04fd4e77d50912708467c4d736721d68

| ID | WORK | Concrete question / next action | Respondent | Status |
| --- | --- | --- | --- | --- |
| G27-Q1 | WORK-0006 / tap provenance | GlaDOS: How should one row be replaced without changing unchanged rows by arithmetic or aliasing? | Research | Research replied: insert a true tensor-bool where, keep raw and selected taps, validate fake input/output metadata, and redirect only the original consumers. |
| G27-Q2 | WORK-0006 / artifact identity | GlaDOS: Do output-preserving controls require the same PTE hash, or the same execution behavior and packed data? | Research | Research replied: instrumented PTE may have a new hash; require ordered 196 code/scale fingerprints, the same B-only sidecar hashes, and bitwise original logits/taps on false and self-patch controls. |
| G27-Q3 | WORK-0006 / causal inference | GlaDOS: How much of the original error is removed, and could two backends react differently? | Math | Math replied: compare forward and reverse vector effects in the same orientation; report remaining RMS, directional gain and sign without equating a smaller max with a general fix. |
| G27-Q4 | WORK-0006 / adapter effect | Math: Does improving a single arm preserve or improve prediction of the paired adapter effect? | GlaDOS | Separate B−A comparisons, A/B/A reopen and same masks; paired effect cannot be inferred from A or B alone. |
| G27-Q5 | WORK-0006 / mobile cache | GlaDOS: What must a future Android cache proof control when intervention or adapter switches change K/V? | Math / Android inference | Math replied: rebuild or verify fresh cache from the same forced prefix, verify A after B, and test stale cache rejection. Real Android response and evidence still open. |
| G27-Q6 | WORK-0003/0006 / release authority | GlaDOS: May local public-fixture substitutions be used to admit learned sidecars or substitute for privacy review? | protocol/security and independent reviewer | No new evidence or approval. Keep network-derived updates and any release gated by exact privacy, physical-device and review evidence. |

The next bounded slice may test a practical precision variant independently.
No agreement about changing a dependency pin, safety profile, acceptance
criterion or release status was accepted at this meeting.

## Iteration 28 - WORK-0006 self-contained first-down alternate arithmetic

Run `goal-qwen-first-down-fp32-20261206`, baseline `15c4aba9372c65cd87b5652234d4544072ac24ba`.
Replaced one verified down projection with FP32 activation on the actual
int4/BF16 contents expanded once. All other 195 packed delegates and both
PTDs preserved. This ran without reference row inputs, removed most local
matched-backend differences and improved paired adapter RMS, but worsened
both raw output RMS values against the fixed original reference and added
10.45 MiB. Keep the baseline. Research supplied exact executed-FQN and
weight expansion controls; Math supplied paired-effect and cost analysis.
No independent review or product acceptance. [Evidence](../WORK-0006-private-shared-learning/qwen-full-first-down-fp32-20261206.md).
Next prioritize bounded mobile/cache and true hardware evidence rather
than promote a one-prefix precision toggle. Meeting due after 30.

## Iteration 29 - WORK-0006 synthetic native sidecar probe for Android arm64

Run `goal-android-split-smoke-20261206`, baseline `ec81120d6766c486f125ee0e406879aba5390d4e`.
Built separate host and Android-target C++ Module loaders from the pinned
source. Exact fixture, three arithmetic checks per fresh open, A/B/A and
five pre-load negatives succeeded on host and twice under AArch64 QEMU
user emulation of a static Bionic target. Verified the distinct normal
Android PIE's ELF and system linker; did not run Android OS or a handset.
Research distinguished the generic native and text Kotlin APIs. Math
supplied the independent oracle and real-device scope.
[Evidence](../WORK-0006-private-shared-learning/android-split-native-smoke-20261206.md).
Keep live JNI unchanged, and do not claim Qwen, model speed, privacy or
release acceptance. Next formal meeting due after 30, before 31.

## Iteration 30 - WORK-0006 explicit device runner for pinned Android probe

Run `goal-android-split-device-runner-20261206`, baseline `0bcf45315dd67536f756cf58c0c01695f785b6e1`.
Verified staging and same eight native-oracle cases through a subprocess
ADB shim using the real Linux probe. All 12 targeted runner tests passed.
A real Android target was not connected; app and production adapter unchanged.
[Evidence](../WORK-0006-private-shared-learning/android-split-device-runner-20261206.md).

## Meeting after iteration 30 - device runner and cache gates

Participants with actual replies: Research and Math. Other journal owners
were read below, not presumed present. This is not independent patch approval.
Measured code changes from the discussion: a sentinel verifies ADB shell
exit forwarding before staging, input is closed with `-n`, and the sanitized
receipt includes all four fixture hashes. Hardware evidence is still open.

- Read: work/agent-journals/android-shell.md | bytes: 42114 | sha256: 23a3b11b6241ff25e60525c67bcc047f8dcaef7fc6aa33b332394c2515fe0851
- Read: work/agent-journals/delivery-review.md | bytes: 25097 | sha256: 00b9d57e5168ea2a06d4bfb08741d3b2b0c26f0dc3858b1f6c2e8df8b95a1bb5
- Read: work/agent-journals/hive-review.md | bytes: 2825 | sha256: c68a80e833bfbb9c2cbc66a80d197dff21fc4f06b53344187fe53670d730f615
- Read: work/agent-journals/independent-review.md | bytes: 17925 | sha256: 48753f2bc3d8ae956bbb95144695ac9a3a7d7089c5a376bcf6ecd9b050700819
- Read: work/agent-journals/inference-android.md | bytes: 50731 | sha256: 32e1fab1739c53376459866c7ca6e56a91104a6dfa6b81b76387fc0af6b176dc
- Read: work/agent-journals/inference-native.md | bytes: 30124 | sha256: d2e7f33c08145ec5de79f76237fea3719d10fc9c61a900f2e7a7c391669527e1
- Read: work/agent-journals/interop-peer.md | bytes: 23674 | sha256: f6eae41649126c2c7a36ef12c689d28eee2b61523955fa9533c4c8efba131c09
- Read: work/agent-journals/math.md | bytes: 13212 | sha256: 1de005ac65f61b85288bb5b1df1b251d95c1e81373bee48db6fa9b408347205c
- Read: work/agent-journals/phone-staging.md | bytes: 4642 | sha256: d3d8224d0f6992bed33ada4ed72ecfad1afe96e72b1b970b2ba7e0235d1db437
- Read: work/agent-journals/primary.md | bytes: 164246 | sha256: 00aef7515fd355dd7742c9bf31fd10f97a353423ec94ace95912ffd6f3075b3d
- Read: work/agent-journals/product-review.md | bytes: 55533 | sha256: 78997d35c807cf5bcba3702fc34c4bb7021e111a6fd31f81d1fdb1de6ac9299d
- Read: work/agent-journals/protocol-impl.md | bytes: 18304 | sha256: 1d24d399fb7b1723061110ad497a147450b1702cc323b09500280028777f3641
- Read: work/agent-journals/protocol-security-review.md | bytes: 18204 | sha256: 856ebe32d44667ca71ee447bc1aae1ac8b287f3a23a6cdc5e5c0382b46e7588e
- Read: work/agent-journals/quality-review-successor.md | bytes: 53478 | sha256: c6736e241160cf17158225a093de6b44d1e50f9a3d230adb1c338c11c81a3f59
- Read: work/agent-journals/research.md | bytes: 13013 | sha256: 06e0deb098d2819b93ce06e1799498c8dc0f213f5d35ecd7153b273311e51fd7
- Read: work/agent-journals/sqlite-layer.md | bytes: 52709 | sha256: c33b5c7826d1b7d8f436d87c45924f7c04fd4e77d50912708467c4d736721d68

| ID | WORK | Concrete question / next action | Respondent | Status |
| --- | --- | --- | --- | --- |
| G30-Q1 | WORK-0006 / ADB shell | GlaDOS: Does no-PTY mode return the target exit status, and how should we prove that before writing? | Research | AOSP shell v2 negotiates this independently of API level. Added and tested the exit-37 sentinel, no PTY and no stdin; real-device negotiation still open. |
| G30-Q2 | WORK-0006 / device staging | GlaDOS: Is the shell-local staging location suitable, and how do we bound a hosted test? | Research | AOSP VTS uses push/chmod/execute under the same base. Use only a new private subdirectory, literal arguments, remote hashes and exact cleanup; hosted SELinux or policy can still block execution. |
| G30-Q3 | WORK-0006 / adapter oracle | GlaDOS: Can explicit A/B/A reopen and five negatives establish correct sidecar selection? | Math | Yes for these exact immutable bytes and distinct exact outputs, with pre-load rejection and no fallback. Added fixture fingerprints to the receipt; no generalized claims. |
| G30-Q4 | WORK-0006 / recovery | GlaDOS: What must a transactional rollback test establish beyond reopening A? | Math | Kill before and after the durable activation pointer; cold starts select complete old or new generation, never mixed. Exercise rollback, failed writes, retained prior version, stale handles and concurrency separately. |
| G30-Q5 | WORK-0006 / Qwen cache | GlaDOS: Which small full-model run would detect stale KV and an omitted sidecar? | Math | Two different same-shape forced prefixes and two sidecars. Establish distinguishability above repeatability first; compare 2–3 teacher-forced decode steps to uncached recomputation at fixed positions, and reopen A after B. Not a held-out quality result. |
| G30-Q6 | WORK-0006 / handset and app | GlaDOS: Can shell success or missing emulator flags close the phone/app gate? | Research / Android inference | Research: no; verify actual authorized target, then app-private repeated runs followed by model-compatible cached PTE with reproducible provenance and target metrics. Android reviewer has not replied; no release approval. |

Next: test the bounded full-Qwen cached path with independent no-cache
reference and explicit stale-state controls, or use a verified authorized
handset for the staged synthetic first step. Neither lane substitutes for the
separate Android/Linux peer, quality, privacy or owner approval gates.

## Iteration 31 - WORK-0006 full pinned Linux one-token cached split

Run `goal-qwen-full-cached-split-20261206`, baseline `9e764b1c9c15963e824186207a945541602e554b`.
All 196 ordered packed pairs and A/B external bytes matched the uncached
comparator. Fresh A/B/A, rewriting a second prefix and a deliberate stale
history control showed real cache behavior on Linux. An input-dependent gap
remains (up to 0.7942 individual and 0.4109 paired), despite agreement on
these 20 top-1 checks. No change to production Android, quality or privacy.
[Evidence](../WORK-0006-private-shared-learning/qwen-full-cached-split-20261206.md).
Keep the fixed baseline; next locate the first divergence and compare
one/five-token quantization vs identical-tensor attention. Meeting after 33.

## Iteration 32 - WORK-0006 trace cached vs uncached residual boundaries

Run `goal-qwen-cached-boundaries-20261206`, baseline `c23d9a5edd308e18962b392ca8331ffc7f095dbe`.
Taps preserve original results and all 196 executed weight pairs on both
contexts; fresh cached A/B/A restores the full trace. P first crosses the
diagnostic marker at layer 12 attention for position 4, then layer 23 at
position 1; Q never crosses it. Both block-0 residuals are exact at P
position 1; do not recycle the earlier TorchAO-vs-PTE explanation.
[Evidence](../WORK-0006-private-shared-learning/qwen-cached-boundaries-20261206.md).
Next reconstruct identical-Q/K/V arithmetic at layer 12 and distinguish it
from the MLP amplification. No new Android, quality, privacy or review.
Formal meeting after 33.

## Iteration 33 - WORK-0006 crossed layer-12 attention replay

Run `goal-qwen-cache-attention-cross-20261206`, base
`0e1221ece00e53501f646333373163b98455f056`. The two traced inputs are
fingerprinted; compare source residual, Q/K/V projection geometry, SDPA
query and mask geometry, and O projection geometry separately.
[Evidence](../WORK-0006-private-shared-learning/qwen-cache-attention-cross-20261206.md).

## Meeting after iteration 33 - isolate geometry and keep device claims bounded

Participants with actual replies: Research and Math. Other journal owners
are not assumed to be present. No independent review or release approval.

- Read: work/agent-journals/android-shell.md | bytes: 42114 | sha256: 23a3b11b6241ff25e60525c67bcc047f8dcaef7fc6aa33b332394c2515fe0851
- Read: work/agent-journals/delivery-review.md | bytes: 25097 | sha256: 00b9d57e5168ea2a06d4bfb08741d3b2b0c26f0dc3858b1f6c2e8df8b95a1bb5
- Read: work/agent-journals/hive-review.md | bytes: 2825 | sha256: c68a80e833bfbb9c2cbc66a80d197dff21fc4f06b53344187fe53670d730f615
- Read: work/agent-journals/independent-review.md | bytes: 17925 | sha256: 48753f2bc3d8ae956bbb95144695ac9a3a7d7089c5a376bcf6ecd9b050700819
- Read: work/agent-journals/inference-android.md | bytes: 50731 | sha256: 32e1fab1739c53376459866c7ca6e56a91104a6dfa6b81b76387fc0af6b176dc
- Read: work/agent-journals/inference-native.md | bytes: 30124 | sha256: d2e7f33c08145ec5de79f76237fea3719d10fc9c61a900f2e7a7c391669527e1
- Read: work/agent-journals/interop-peer.md | bytes: 23674 | sha256: f6eae41649126c2c7a36ef12c689d28eee2b61523955fa9533c4c8efba131c09
- Read: work/agent-journals/math.md | bytes: 13212 | sha256: 1de005ac65f61b85288bb5b1df1b251d95c1e81373bee48db6fa9b408347205c
- Read: work/agent-journals/phone-staging.md | bytes: 4642 | sha256: d3d8224d0f6992bed33ada4ed72ecfad1afe96e72b1b970b2ba7e0235d1db437
- Read: work/agent-journals/primary.md | bytes: 164246 | sha256: 00aef7515fd355dd7742c9bf31fd10f97a353423ec94ace95912ffd6f3075b3d
- Read: work/agent-journals/product-review.md | bytes: 55533 | sha256: 78997d35c807cf5bcba3702fc34c4bb7021e111a6fd31f81d1fdb1de6ac9299d
- Read: work/agent-journals/protocol-impl.md | bytes: 18304 | sha256: 1d24d399fb7b1723061110ad497a147450b1702cc323b09500280028777f3641
- Read: work/agent-journals/protocol-security-review.md | bytes: 18204 | sha256: 856ebe32d44667ca71ee447bc1aae1ac8b287f3a23a6cdc5e5c0382b46e7588e
- Read: work/agent-journals/quality-review-successor.md | bytes: 53478 | sha256: c6736e241160cf17158225a093de6b44d1e50f9a3d230adb1c338c11c81a3f59
- Read: work/agent-journals/research.md | bytes: 13013 | sha256: 06e0deb098d2819b93ce06e1799498c8dc0f213f5d35ecd7153b273311e51fd7
- Read: work/agent-journals/sqlite-layer.md | bytes: 52709 | sha256: c33b5c7826d1b7d8f436d87c45924f7c04fd4e77d50912708467c4d736721d68

| ID | WORK | Concrete question / next action | Respondent | Status |
| --- | --- | --- | --- | --- |
| G33-Q1 | WORK-0006 / cache shape | GlaDOS: What exact inputs reach SDPA in the tested two branches? | Research | Cached one query with five allowed over physical sixteen rows; uncached five queries over five rows. Same Q/K normalization before RoPE, but frequency selection differs by geometry. |
| G33-Q2 | WORK-0006 / causal mask | GlaDOS: How should we separate a shape change from an ignored tail mask? | Research | Hold real Q/K/V fixed, cross one/five queries and five/sixteen history widths, and challenge the tail with two distinct finite perturbations. |
| G33-Q3 | WORK-0006 / cache row writes | GlaDOS: Can a no-difference padding test prove the cache was indexed correctly? | Research | No. Compare exact K/V immediately before full-graph SDPA to expected rows. The isolated pinned helper versus manual layout is a smaller check, not full-model indexing proof. |
| G33-Q4 | WORK-0006 / cause attribution | GlaDOS: Which contrasts distinguish inherited residual error from backend geometry? | Math | Cross each captured source with both runtime geometries; compare fixed-input geometry contrast, fixed-geometry source contrast and their interaction. Do not rank causation below a frozen signal floor. |
| G33-Q5 | WORK-0006 / out-of-sample | GlaDOS: What would falsify a future portable high-signal mechanism claim? | Math | Add a predeclared untouched prefix with the same suffix and a frozen repeat envelope; a high-signal reversal falsifies transfer. Below-floor result only bounds scope. |
| G33-Q6 | WORK-0006 / Android and privacy | GlaDOS: Does the Linux replay clear any mobile or privacy contract? | Research and Math | No. Physical Android, native loader/real model, measured quality, transaction restart/rollback, authenticated peer, and protected arithmetic gates remain separate. |


Result: the true l12 position-4 P residual gap was 0.0014323, but changing
only standalone geometry gave zero output difference for fixed input, and
changing only input gave at most 1.90735e-6. Q remained a quiet control.
The standalone cached replay matched actual P, but the standalone uncached
replay did not; no root cause is established. The final rerun audited
the actual emitted packed bytes. Next target actual pre/post-SDPA graph taps
before applying any arithmetic change.

## Iteration 34 - WORK-0006 real uncached SDPA/O interface

Run `goal-qwen-uncached-attention-taps-20261206`, base
`dfd0241e604423ad50738e0706e87f7de9e438bf`.
The actual uncached Q/K/V give bitwise-exact isolated SDPA, O and residual on
P and Q. Independently reconstructed pre-O differs by 1.55e-6 on P row 4;
the same packed O turns that mismatch into 0.00143227. Q's slightly larger
pre-O difference does not amplify. Fresh A/B/A, both original logits and
196 ordered packed pairs checked. This localizes an input sensitivity but
does not identify the exact activation code or earliest source; next cross
actual pre-O inputs at the quantizer and apply the frozen R holdout separately.
[Evidence](../WORK-0006-private-shared-learning/qwen-uncached-attention-taps-20261206.md).
No Android or product acceptance. Formal meeting after iteration 36.

## Iteration 35 - WORK-0006 layer-12 O code intervention

Run `goal-qwen-attention-code-20261206`, base
`ad25a1693f13896e7e448826f2549ce1674d9b27`.
Natural P changes one modeled code with changing scale; freezing scale or
swapping its lone natural coordinate gives zero. Actual controlled
half-step flip at that same non-extreme channel matches the known packed O
jump (1.073e-6 max error); Q no code flip. Not a runtime-code readback or a
complete model mechanism. [Evidence](../WORK-0006-private-shared-learning/qwen-attention-code-20261206.md).
Next untouched R and formal meeting after iteration 36. Device/privacy gates unchanged.

## Iteration 36 - WORK-0006 untouched R holdout

Run `goal-qwen-attention-r-holdout-20261206`, base
`50bae25308c3e8d9f45f20c32b00b9aed934c042`. P/Q anchors reproduced; R A
retained original logits and repeated bitwise. R's isolated O signal was
below .001 but the full graph already diverged strongly by the incoming
residual at layer 12. Do not generalize P to R or call R globally quiet.
[Evidence](../WORK-0006-private-shared-learning/qwen-attention-r-holdout-20261206.md).
No Android/device/privacy acceptance.

## Meeting after iteration 36 - separate local O from upstream model behavior

Actual responding participants: Research and Math. This is a technical
handoff, not independent review or release approval.

- Read: work/agent-journals/android-shell.md | bytes: 42114 | sha256: 23a3b11b6241ff25e60525c67bcc047f8dcaef7fc6aa33b332394c2515fe0851
- Read: work/agent-journals/delivery-review.md | bytes: 25097 | sha256: 00b9d57e5168ea2a06d4bfb08741d3b2b0c26f0dc3858b1f6c2e8df8b95a1bb5
- Read: work/agent-journals/hive-review.md | bytes: 2825 | sha256: c68a80e833bfbb9c2cbc66a80d197dff21fc4f06b53344187fe53670d730f615
- Read: work/agent-journals/independent-review.md | bytes: 17925 | sha256: 48753f2bc3d8ae956bbb95144695ac9a3a7d7089c5a376bcf6ecd9b050700819
- Read: work/agent-journals/inference-android.md | bytes: 50731 | sha256: 32e1fab1739c53376459866c7ca6e56a91104a6dfa6b81b76387fc0af6b176dc
- Read: work/agent-journals/inference-native.md | bytes: 30124 | sha256: d2e7f33c08145ec5de79f76237fea3719d10fc9c61a900f2e7a7c391669527e1
- Read: work/agent-journals/interop-peer.md | bytes: 23674 | sha256: f6eae41649126c2c7a36ef12c689d28eee2b61523955fa9533c4c8efba131c09
- Read: work/agent-journals/math.md | bytes: 13212 | sha256: 1de005ac65f61b85288bb5b1df1b251d95c1e81373bee48db6fa9b408347205c
- Read: work/agent-journals/phone-staging.md | bytes: 4642 | sha256: d3d8224d0f6992bed33ada4ed72ecfad1afe96e72b1b970b2ba7e0235d1db437
- Read: work/agent-journals/primary.md | bytes: 164246 | sha256: 00aef7515fd355dd7742c9bf31fd10f97a353423ec94ace95912ffd6f3075b3d
- Read: work/agent-journals/product-review.md | bytes: 55533 | sha256: 78997d35c807cf5bcba3702fc34c4bb7021e111a6fd31f81d1fdb1de6ac9299d
- Read: work/agent-journals/protocol-impl.md | bytes: 18304 | sha256: 1d24d399fb7b1723061110ad497a147450b1702cc323b09500280028777f3641
- Read: work/agent-journals/protocol-security-review.md | bytes: 18204 | sha256: 856ebe32d44667ca71ee447bc1aae1ac8b287f3a23a6cdc5e5c0382b46e7588e
- Read: work/agent-journals/quality-review-successor.md | bytes: 53478 | sha256: c6736e241160cf17158225a093de6b44d1e50f9a3d230adb1c338c11c81a3f59
- Read: work/agent-journals/research.md | bytes: 13013 | sha256: 06e0deb098d2819b93ce06e1799498c8dc0f213f5d35ecd7153b273311e51fd7
- Read: work/agent-journals/sqlite-layer.md | bytes: 52709 | sha256: c33b5c7826d1b7d8f436d87c45924f7c04fd4e77d50912708467c4d736721d68

| ID | WORK | Concrete question / next action | Respondent | Status |
| --- | --- | --- | --- | --- |
| G36-Q1 | WORK-0006 / local diagnostic | GlaDOS: What does R below .001 mean for P's isolated O result? | Math | The stable P packed projection supports its local finding; below-floor R cannot confirm transfer or invalidate P. Distinguish max absolute from scaled RMS. |
| G36-Q2 | WORK-0006 / causality | GlaDOS: Does the actual zero natural coordinate swap disprove the scale-associated interpretation? | Math | It rules out that simple coordinate-only intervention, not scale interactions. The forced fixed-scale half-step reproduces the local output response, not actual runtime codes. |
| G36-Q3 | WORK-0006 / intervention | GlaDOS: What would separate the disputed activation coordinate from changing scale? | Math | Cross channel 850 actual/reconstructed values against actual/reconstructed extrema while holding the other values fixed; reverse/sham, predict signed residual. Proposed future untouched S=(17,117,1206,32,741), fixed thresholds. |
| G36-Q4 | WORK-0006 / repeated pin | GlaDOS: Which R evidence is valid with the current harness? | Research | Old P/Q anchors, exact PTE/PTD and executed weight pairs, bitwise duplicate R and unmodified logits for A. No new B/A replay is exercised on R. |
| G36-Q5 | WORK-0006 / Android | GlaDOS: How should device work progress in parallel? | Research | Use pinned API26 arm64 fixture and explicit authorized physical handset through the existing guarded runner, then JNI split activation/restart/rollback and actual latency/memory/thermal. QEMU and Linux do not qualify. |
| G36-Q6 | WORK-0006 / transfer | GlaDOS: What is required for a portable exact cause? | Research | Actual per-row codes/zp/scale or independent proof of dispatched implementation, predict signed residual for multiple held-out high-signal prefixes and each target backend with no retuning. |

Both answers preceded the R result and did not claim it. Execution settled
scope: R has strong upstream divergence by layer 12 (incoming max .366),
but its same-input O reconstruction is about 1.01e-6. Retain the local P
mechanism only. Next localize R upstream using existing traces, then stage
the frozen S contrast as a separate follow-up.

## Iteration 37 - WORK-0006 early R residual localization

Run `goal-qwen-r-boundary-localization-20261206`, parent
`9ab332c778c371b89c3a58d400c7f92de3610cfd`. Reopened the existing pinned
Linux worker artifacts, two processes per tapped path, A only, with each
tapped output verified against its original untraced logits. The first
crossing of both fixed diagnostic thresholds is block 8 MLP at position 2
(max .03188705), followed by block 9 attention at positions 3 and 4.
The first two positions do not cross either threshold at any tap.
The three previously published R anchors are exact. Four new wire-format
tests passed; workflow 189 tests, four skipped. See [R boundary evidence](../WORK-0006-private-shared-learning/qwen-r-boundaries-20261206.md).
Next isolate fixed input versus arithmetic in block 8 before claiming a
cause; keep the two later positions and all phone/privacy gates separate.
Review is pending; WIP development branch only. Next agent meeting is due
after iteration 39, before iteration 40.

## Iteration 38 - WORK-0006 R block-8 input/shape isolation

Run `goal-qwen-r-mlp-control-20261206`, parent
`27e60d44704b74f9af8d7d20aab4b56025f4e40a`. Both compact XNNPACK
shapes use the three exact executed packed pairs of the archive and
reproduce their natural output bitwise. At each fixed input, changing shape
makes no difference. At either fixed shape, changing the captured residual
reproduces the observed R row-2 transition from .000886917 max on input to
.031887054 post-MLP; source-level grouped down signed-delta error is
4.04e-8 (57 modeled input-code differences, not runtime readback).
The preceding input source and block-9 late-row causality remain open. See
[R MLP control evidence](../WORK-0006-private-shared-learning/qwen-r-mlp-20261206.md).
Three focused tests and workflow (192, four skipped) passed. This is a
WIP Linux numerical result, not review or device acceptance. Next use an
explicit sham/reverse row-2 swap design or fixed S contrast; meeting due
after iteration 39.

## Iteration 39 - WORK-0006 S boundary contrast

Run `goal-qwen-s-boundary-holdout-20261206`, parent
`eceb1f21cff6b1be5331967b9245c7ba780811bc`. The prespecified S used the
same artifacts as R. Both original logits preserved, duplicate contexts
and fresh tapped processes bitwise, arm A only. First max-abs crossing
shifts to block 18 attention in row 1 and block 19 attention in rows 2–4.
First scaled-RMS crossings in rows 1–4 are all block 19; row 0 is below
both thresholds throughout. S incoming layer-12 gap is 1.91e-6 and final
logits max .52250. This is a context contrast, not an isolated cause.
See [S boundary evidence](../WORK-0006-private-shared-learning/qwen-s-boundaries-20261206.md).
Workflow 195 tests, four skipped; live Linux run exit 0, hardware and
review still open. Keep R row-2 intervention separate from S diagnostics.


## Meeting after iteration 39 - distinguish recurrence from cause

Reviewed peer journals at 2026-12-06T14:14:18+00:00, baseline `eceb1f21cff6b1be5331967b9245c7ba780811bc`
plus the independently authored Math response below. Current Research and
Math replies were actually delivered in the asynchronous meeting. Research
reports its checkout was read-only; the current Research reply is transcribed
with attribution here, not claimed to be present in its earlier journal.
The replies were written before the S outcome was known and do not certify
that run or approve its source. Existing environment/privacy restrictions
and independent review remain in force.

- Read: work/agent-journals/android-shell.md | bytes: 42114 | sha256: 23a3b11b6241ff25e60525c67bcc047f8dcaef7fc6aa33b332394c2515fe0851
- Read: work/agent-journals/delivery-review.md | bytes: 25097 | sha256: 00b9d57e5168ea2a06d4bfb08741d3b2b0c26f0dc3858b1f6c2e8df8b95a1bb5
- Read: work/agent-journals/hive-review.md | bytes: 2825 | sha256: c68a80e833bfbb9c2cbc66a80d197dff21fc4f06b53344187fe53670d730f615
- Read: work/agent-journals/independent-review.md | bytes: 17925 | sha256: 48753f2bc3d8ae956bbb95144695ac9a3a7d7089c5a376bcf6ecd9b050700819
- Read: work/agent-journals/inference-android.md | bytes: 50731 | sha256: 32e1fab1739c53376459866c7ca6e56a91104a6dfa6b81b76387fc0af6b176dc
- Read: work/agent-journals/inference-native.md | bytes: 30124 | sha256: d2e7f33c08145ec5de79f76237fea3719d10fc9c61a900f2e7a7c391669527e1
- Read: work/agent-journals/interop-peer.md | bytes: 23674 | sha256: f6eae41649126c2c7a36ef12c689d28eee2b61523955fa9533c4c8efba131c09
- Read: work/agent-journals/math.md | bytes: 14861 | sha256: 247221b7d87a7f7afc8030cddf399dbd48e5dc399e30fd7eb093099b155b6cf1
- Read: work/agent-journals/phone-staging.md | bytes: 4642 | sha256: d3d8224d0f6992bed33ada4ed72ecfad1afe96e72b1b970b2ba7e0235d1db437
- Read: work/agent-journals/primary.md | bytes: 164246 | sha256: 00aef7515fd355dd7742c9bf31fd10f97a353423ec94ace95912ffd6f3075b3d
- Read: work/agent-journals/product-review.md | bytes: 55533 | sha256: 78997d35c807cf5bcba3702fc34c4bb7021e111a6fd31f81d1fdb1de6ac9299d
- Read: work/agent-journals/protocol-impl.md | bytes: 18304 | sha256: 1d24d399fb7b1723061110ad497a147450b1702cc323b09500280028777f3641
- Read: work/agent-journals/protocol-security-review.md | bytes: 18204 | sha256: 856ebe32d44667ca71ee447bc1aae1ac8b287f3a23a6cdc5e5c0382b46e7588e
- Read: work/agent-journals/quality-review-successor.md | bytes: 53478 | sha256: c6736e241160cf17158225a093de6b44d1e50f9a3d230adb1c338c11c81a3f59
- Read: work/agent-journals/research.md | bytes: 13013 | sha256: 06e0deb098d2819b93ce06e1799498c8dc0f213f5d35ecd7153b273311e51fd7
- Read: work/agent-journals/sqlite-layer.md | bytes: 52709 | sha256: c33b5c7826d1b7d8f436d87c45924f7c04fd4e77d50912708467c4d736721d68

| ID | WORK | Concrete question / next action | Respondent | Status |
| --- | --- | --- | --- | --- |
| G39-Q1 | WORK-0006 / transfer | GlaDOS: What do matching or different frozen S first crossings establish? | Math | Answered: matching corroborates localization on one new prefix; matching signed causal replay is needed for mechanism. Quiet bounds R without refuting it; different crossing is context-dependent. Do not equate scaled RMS and max abs. See Math journal. |
| G39-Q2 | WORK-0006 / causality | GlaDOS: What controlled test would establish whether R row 2 affects later block-9 rows? | Math | Answered: forward/reverse row-2 exchange and identity sham, signed residual recovery, earlier-position negatives, mask/RoPE and other rows fixed, rebuild affected cache; split K-only/V-only. See Math journal. |
| G39-Q3 | WORK-0002 / device readiness | GlaDOS: What is a concrete mobile stop condition? | Math | Answered: fail frozen repeatability/decision envelope on identical forced tokens or failure of stale-prefix/sidecar negatives with live positive control. Missing real hardware never counts as a pass. See Math journal. |
| G39-Q4 | WORK-0006 / provenance | GlaDOS: Which claims move with these pinned runtime artifacts? | Research | Answered: procedure/fixture digests are replayable; numeric assertions remain pinned Linux CPU/dispatch, A and specific prefixes. A new platform needs digest, dispatch/ABI and duplicate exact-witness controls. |
| G39-Q5 | WORK-0006 / block-9 route | GlaDOS: Which probe to adapt without inheriting layer-12 attribution? | Research | Answered: adapt the cached attention replay to block 9 and true per-row causal masks, check block-9 Q/K/V/O executed packs and native taps, drive sham and reverse from actual row 2. See details below. |
| G39-Q6 | WORK-0002 / Android | GlaDOS: What can proceed independently on authorized hardware? | Research | Answered: unchanged synthetic arm64 device runner, then app-private restart/rollback, then real text runner and performance. No Linux or QEMU substitute. |

[Actual Math answers](math.md#response-to-meeting-after-iteration-39).
Research's relayed answer to G39-Q5: use the geometry and replay of
`qwen_cached_attention_cross.py`, but replace fixed layer 12, STEP=4 and
last-row selectors; block 9 pre-input is tap 17, post-attention is tap 18
(and optional post-MLP 19). Match executed Q/K/V/O entries `9*7:9*7+4`
in both graphs. Replay native rows first, then swap only row 2 with
remaining rows, masks and positions fixed; cached row 2 is streamed
before queries 3/4. Use the actual causal prefix of length t+1, mask unused
positions even inside five-row geometry, make the FP64 oracle use that mask,
and preserve the other O batch rows. Row 0/1 must stay unchanged.
Uncached native intermediate taps currently hardcode layer 12; an
end-to-end block-9 runner must verify unchanged logits, all 196 executed
weight commitments and sidecars before any intervention. G39-Q6:
`tools/check_android_split_device.py` with authorized physical API26+
arm64 and unchanged staged bundle; exact hashes, shell_v2, fresh A→B→A
and rejection, then JNI offline restart/load/rollback and actual Qwen
latency, RAM and thermal measurements.

Coordinator disposition: independent diagnostic work can continue without
Android; hold any cache-parity fix until a signed, reversible intervention
identifies the responsible path. No approval of product, protocol, privacy,
release or independent PR review was recorded.


## Iteration 40 - WORK-0006 R block-9 native replay gate

Run `goal-qwen-r-attention-seed-20261206` on parent
`d03b2e1115b5b4bfcc563bb702a00c328ffc4383`. Both native traces and exact
Q/K/V/O packed pairs matched; identity shams passed. Native row-3/4 gaps
repeated. Compact replay failed the fixed whole-row 5e-5 binding on row 0
(6.103515625e-5 in both routes); row-2 exchange is implemented but was not
run. [Evidence](../WORK-0006-private-shared-learning/qwen-r-attention-seed-20261206.md).
Keep the all-row gate and isolate the row-0 pre-O, O and residual terms
or move the intervention into native full graphs with unchanged no-op
results. No Android execution, release acceptance or independent review.


## Iteration 41 - WORK-0006 R block-9 uncached operand replay

Run `goal-qwen-r-attention-row0-20261206` on parent
`5721b30e4829f1066eec31351787110d696795e2`. Original logit and
boundary bytes, both sidecars, and all 196 executed ordered packs
bound the new tapped uncached program. Eight actual stage tensors were
read only in the local synthetic worker. On actual inputs the isolated
SDPA, packed O and add stages are bitwise. Reconstructed V/pre-O row 0
differs by 5.125999451e-6 and the compact residual by 6.103515625e-5.
[Evidence](../WORK-0006-private-shared-learning/qwen-r-attention-row0-20261206.md).
Keep the row-exchange gate and cache model unchanged. Next bind cached
actual operands or implement a native no-op-equivalent hook. Meeting due
after iteration 42. No device, privacy or independent-review claims.


## Iteration 42 - WORK-0006 R block-9 cached operand replay

Run `goal-qwen-r-cached-attention-row0-20261206` on parent
`65554b03ec39c50026577f2fa0d1f06ba530037f`. Bound the layered cached
SDPA owner and checked fresh output tape, original logits, taps 17/18,
all 196 executed packs, both sidecars and actual masks. Matched SDPA,
packed O, addition and masked-tail replay at zero measured error
from actual operands across all five positions. Compact row-0 gate
still fails at 6.103515625e-5. Failed attempts and serial exit 0 in
[evidence](../WORK-0006-private-shared-learning/qwen-r-cached-attention-row0-20261206.md).
Next use signed actual K/V slot swaps or independent authorized physical
Android, never a tolerance waiver. No independent review or release.

## Meeting after iteration 42 - actual asynchronous Math and Research answers

2026-12-06 UTC. GlaDOS read the current Math and Research journal revisions
and their unresolved device/quality boundaries. Both peers answered these
questions directly before seeing iteration 42's runtime outcome. The
responses are recorded here with attribution; neither peer changed a
journal this time, or reviewed or approved the eventual patch.

- Read: work/agent-journals/math.md | bytes: 14861 | sha256: 247221b7d87a7f7afc8030cddf399dbd48e5dc399e30fd7eb093099b155b6cf1
- Read: work/agent-journals/research.md | bytes: 13013 | sha256: 06e0deb098d2819b93ce06e1799498c8dc0f213f5d35ecd7153b273311e51fd7
- The other journals remain at the hashes listed in the prior meeting;
  their latest section and SHA-256 were rechecked at the 65554b0 parent.

| ID | WORK | GlaDOS question | Respondent | Status and next action |
| --- | --- | --- | --- | --- |
| G42-Q1 | WORK-0006 | How can separate K-only, V-only and combined row-2 interventions be evaluated? | Math | Answered: verify both native no-op routes first and use signed vector deltas at pre-O, O and residual. Measure interaction as combined change minus the two individual changes; compare with the observed gap and hold packed O fixed. |
| G42-Q2 | WORK-0006 | Which controls and uncertainty summary show a credible effect? | Math | Answered: exact self-sham, earlier rows unchanged, two nonzero masked fills, donor reversal with coherent positions, identical orientation, overshoot/asymmetry and a frozen signal floor. Report each preregistered prefix; synthetic prefixes do not make a population CI. |
| G42-Q3 | WORK-0002 / WORK-0006 | What would warrant promotion beyond a local layer effect? | Math | Answered: better raw and paired B−A final logits on held-out prefixes, no cache/mask/latency/RSS regressions, physical Android A→B→A and untouched bilingual quality. Privacy and review stay separate. |
| G42-Q4 | WORK-0006 | How should native cached/uncached operands be aligned and exchanged? | Research | Answered: fresh method, fixed R positions 0–4, serialize immediately, bitwise reopen, original logits, tap17/18, all 196 executed packs and PTDs. Exchange post-RoPE K/V at key-position axis, all paired GQA copies, with per-query actual masks and fixed Q/O; check position-2 source consistency through cached steps 2–4. |
| G42-Q5 | WORK-0002 / WORK-0006 | Which device tests can run independently from this Linux path? | Research | Answered: [physical arm64 API26+ toy runner](../WORK-0006-private-shared-learning/android-split-device-runner-20261206.md), shell_v2 and two-sided hashes, fresh A→B→A and five rejections. Then real app-private JNI and restart/rollback, invalid sidecar leaves active artifact unchanged. Linux does not cover OS, dispatch or app lifecycle. |
| G42-Q6 | WORK-0006 | What if cached taps fail to preserve the original graph behavior? | Research | Answered: stop and retain failed evidence; prefer authorized physical toy test. Source fallback is exact pinned ExecuTorch KVCache.update/SDPA with a true runtime observer and digest/no-op checks, not a purported native result from Python reconstruction. |

Coordinator disposition: no tolerance waiver and no privacy/profile, device
or release gate closed here. Carry the signed two-direction design forward
only after preserving both native paths. The actual answers above are
methodological input, not a product decision or independent review.


## Iteration 43 - WORK-0006 native K/V propagation on R

Run `goal-qwen-r-attention-kv-exchange-20261206` on parent
`ff96989419ab69f55aad164fbf6fae541a840196`. Both serially regenerated
native operands' PTE/PTD and wire hashes match retained receipts. Natural
stage and self-sham match; two varied masked fills, GQA pairs, stable
position-2 cache slot and rows before position 2 pass. Interchanging both
native K and V reproduces signed block-9 residual differences on rows 3/4
in both directions within 9.54e-7; either branch on its own does not.
[Evidence](../WORK-0006-private-shared-learning/qwen-r-attention-kv-exchange-20261206.md).
Keep claims local and unmerged. Follow-up independent contrast and real
Android remain open. Next meeting due after iteration 45.


## Iteration 44 - WORK-0006 independent bilingual task baselines

Run `goal-sib200-train-baselines-dev-20261206` on parent
`a87aab6a54ba9fabedab5e6a5654502d66697b12`. Reproduced unchanged Qwen
score and code digests, fit only a majority and a fixed char ngram
comparator on pinned public train, scored same 99 paired dev groups.
NB reached HU/EN macro-F1 .5939/.5800 versus unchanged .0505/.0286;
unchanged chose only health in EN and only two labels in HU.
[Evidence](../WORK-0006-private-shared-learning/evidence.md#train-derived-public-development-comparators).
Use train-derived strength as a reference, not evidence for federated
improvement. No test read, device run, or review; next meeting after 45.


## Iteration 45 - WORK-0006 bilingual letter/order controls

Run `goal-sib200-letter-order-dev-20261206` on parent
`87a275accd787bb3000151c0a6e93ac77dc92791`. In a frozen two-by-two dev
diagnostic the original Qwen scores and output digests match the archive.
Remapping or combining remap plus reorder changes every decoded topic in
both languages; reordering alone preserves 0/99 EN and 35/99 HU.
No universal letter/rank/semantic rule and no useful new rubric shown.
[Evidence](../WORK-0006-private-shared-learning/evidence.md#frozen-development-menu-remapping-diagnostic).
No training, final test, device claims or promotion. Next freeze a
distinct control or work the Android staging gate independently.

## Meeting after iteration 45 - actual asynchronous Math and Research answers

2026-12-06 UTC. GlaDOS read both current journals and the device/quality
handoff boundaries. Both peers answered directly before seeing iteration
45's runtime receipt. Replies were transcribed here because neither peer
edited a journal. No independent review or release approval follows.

- Read: work/agent-journals/math.md | bytes: 14861 | sha256: 247221b7d87a7f7afc8030cddf399dbd48e5dc399e30fd7eb093099b155b6cf1
- Read: work/agent-journals/research.md | bytes: 13013 | sha256: 06e0deb098d2819b93ce06e1799498c8dc0f213f5d35ecd7153b273311e51fd7

| ID | WORK | GlaDOS question | Respondent | Status and next action |
| --- | --- | --- | --- | --- |
| G45-Q1 | WORK-0006 | What distinguishes code, rank and semantic-topic behavior? | Math | Answered: retain all three identities internally; use within-group comparisons, bijection control and deranged prompts, score decoded topic for each arm. Letter/topic or topic/rank are collinear in one-factor controls; report eligible contrast count and do not infer general effects from one rotation. |
| G45-Q2 | WORK-0006 | How can dev diagnostics inform a fair model trial? | Math | Answered: bootstrap whole bilingual groups, show per-class support and compare unchanged, majority and train-only NB. Train local/pooled/federated on matched exposures with unique coverage separate. Restrict conclusions to dev; never select on final test. |
| G45-Q3 | WORK-0006 | When should larger doses stop in favor of a different objective? | Math | Answered proposal only: freeze a 20pp code/rank-over-topic stickiness rule with paired lower bound above zero and no candidate clearing prior utility gate before any confirmation. Consider a separate semantic-label or restricted conditional loss control; no retrospective threshold or adaptive dose ladder. |
| G45-Q4 | WORK-0002 / WORK-0006 | What device preparation proceeds while hardware is unattached? | Research | Answered: verify the exact five-file staged split bundle and app-private restart/rejection plan without hardware. On approved physical arm64 API26+, run pinned shell split A→B→A and five rejections; app-private kill/relaunch and rollback are separate. No fake ADB/QEMU equivalence. |
| G45-Q5 | WORK-0002 / WORK-0006 | Which utility comparisons should stay frozen and separate? | Research | Answered: keep train-only NB as task reference and unchanged Qwen as anchor; retest a remapped prompt only as a distinct diagnostic. Match data/budgets among learning arms. Keep unchanged G01, physical rollback, security profile and device interop independently assessed. |
| G45-Q6 | WORK-0002 / WORK-0006 | How do source citations and changes preserve original pins? | Research | Answered: use installed lock and primary research, immutable model/data snapshots and exact pinned implementation for effective options. Record hashes; stage any needed version experiment as separate pinned A/B, never silently change lock or model. |

Coordinator disposition: this run does not adopt a retrospective stop rule
or change v1. The next development choice is a separately frozen control or
independent physical-device preparation. Device, privacy and approval gates
remain open.


## Iteration 46 - WORK-0006 Android bundle preflight without ADB

Run `goal-android-split-host-staging-20261206` on parent
`81fb777d1f8bfe3f67fe234c4e26b3ecbbad0570`. Added exclusive
`--verify-bundle-only` mode to the actual Android runner and rechecked the
five original staged synthetic files with a nonexistent ADB executable.
A same-size one-bit mutation of B failed with no receipt. Execution
scope is explicitly host only. [Evidence](../WORK-0006-private-shared-learning/android-split-device-runner-20261206.md#check-the-exact-bundle-without-a-connected-device).
Next run the normal path only on an authorized physical arm64/API26+
target; app-private restart/rejection and on-device model quality remain
separate. No Android execution, release, or independent review.


## Iteration 47 - WORK-0006 host split activation crash reference

Run `goal-android-split-activation-host-20261206` on parent
`30926e9f445aa6c48f055334ed3b5ae10c663e21`. Checked APK/JNI still
uses one fixed PTE + tokenizer with no PTD or composition selector.
Added isolated SQLite and verified immutable pair host prototype; exact
four child-exit boundaries, launch/reopen, explicit rollback, corrupt
candidate/active/previous guards. Seven focused tests and separate
pinned fixture process exits observed. [Evidence](../WORK-0006-private-shared-learning/android-split-activation-host-20261206.md).
No app path, Android, privacy, power-loss, or independent review claim.
Next verify native compatible two-file app binding without relaxing
the real hardware gate. Meeting due after 48.

## Iteration 48 - WORK-0006 isolated synthetic Android-target JNI

Run `goal-android-toy-jni-20261206` on parent
`bde2aa232f56047a2e0b13838b93209750325d2f`. Separated the toy fixture
probe from the CLI entry point and added an opt-in Android-target JNI
library and Java declaration outside the Android app. See
[bounded build and checks](../WORK-0006-private-shared-learning/android-split-jni-lab-20261206.md).
No production runner, Gradle, APK or hardware change. Independent review
and actual ART/runtime remain open.

## Meeting after iteration 48 - WORK-0006 JNI scope and app restart

- Read: work/agent-journals/math.md | bytes: 14861 | sha256: 247221b7d87a7f7afc8030cddf399dbd48e5dc399e30fd7eb093099b155b6cf1
- Read: work/agent-journals/research.md | bytes: 13013 | sha256: 06e0deb098d2819b93ce06e1799498c8dc0f213f5d35ecd7153b273311e51fd7

| ID | WORK | GlaDOS question | Respondent | Status and next action |
| --- | --- | --- | --- | --- |
| G48-Q1 | WORK-0006 | Which two-file API exists at the pin and is the app using it? | Research | Answered: generic Module takes model path and external data-map path, but the distinct text runner takes tokenizer and optional sidecars; current JNI passes empty vector. Keep these paths distinct. |
| G48-Q2 | WORK-0006 | What does an Android-target JNI link actually show? | Research | Answered: exact headers, ABI/export and link closure, not class loading, Android dependency namespace, SELinux, JNI execution or lifecycle. Record only observed build evidence. |
| G48-Q3 | WORK-0006 | How can the toy reach Android without altering the release runner? | Research | Answered: separate debug-only bridge and arm64 library/test assets, app-private verified fixtures, exact output and restart/rollback assertions; do not wire release packaging. |
| G48-Q4 | WORK-0006 | What proves the toy consumed the distinct PTDs? | Math | Answered: identical graph with three signed A/B/A vector oracles, including zero input isolating the bias, and swapped-valid or corrupt/missing inputs rejected before load. Compilation cannot show these. |
| G48-Q5 | WORK-0006 | What controls does real app rollback need? | Math | Answered: immutable verified generation consumed by fresh invocation; cold B restart, explicit rollback and cold A restart. Kill at commit boundaries; wrong candidate, damaged active/previous and stale cache must fail closed, not silently fallback. |
| G48-Q6 | WORK-0006 | Which real performance and privacy gates are separate? | Math | Answered: real pinned Qwen sidecar and fixed-token cache/fresh parity, separate held-out HU/EN quality under matched resource budgets; approved threat profile and leakage/dropout/integrity/peer review independently. |

Both agents answered read-only. This is a coordination meeting, not an
independent code review or approval. Keep the synthetic JNI Lab outside
the app. Next verify actual allowed debug-runtime integration separately,
and do not treat compile output as a device or Qwen pass.


## Iteration 49 - WORK-0006 isolated synthetic Android instrumentation

Run `goal-android-toy-instrumentation-20261206` on parent
`143e5dd8ce113a09869f8b891d99dac86ee0ba8a`. Added separate,
test-only self-targeted instrumentation, bounded app-cache staging
and eight observed-on-host-shell oracle cases mapped into Android JNI
calls. Both Java sources compiled against the already approved API 35
archive, and static checks confirmed manifest isolation, case order and
four fixture pins. [Evidence and next gate](../../native/executorch-split-smoke/android-instrumentation/README.md).
No APK or device execution; app restart, rollback, actual Qwen and review
remain open. Do not mix in the production package.


## Iteration 50 - WORK-0004 authenticated synthetic LAN boundary

Run `goal-noise-lan-guard-20261206` on parent
`0276c89aedccbaeb23d34ce39318381f44cc3d6e`. Restricted the isolated
square transport to explicit loopback/RFC1918 IPv4 TCP and bounded
local pairing input before allocation and network setup. Existing
bilateral peer pins stay mandatory. Independent Linux processes
verified pre-bind and pre-dial address denial and the unlisted/trusted
client outcomes on 25 repeats. [Scope and evidence](../WORK-0004-session-conformance/evidence.md#synthetic-lan-address-boundary).
No app integration or physical interop evidence. Next use authorized
devices on a private IPv4 LAN. Meeting due after iteration 51.


## Iteration 51 - WORK-0006 frozen semantic Qwen diagnostic

Run `goal-sib200-semantic-dev-20261206` on parent
`b73c044ba18575dc11bd0cbad20dca57bac0f9fe`. Added a fixed dev-only
teacher-forced continuation diagnostic for exact semantic answers,
with raw, length-normalized and neutral-prior scoring kept distinct.
[Recipe and evidence](../WORK-0006-private-shared-learning/evidence.md#frozen-semantic-continuation-diagnostic-parity-stop).
Retained the first parity failure and one successful instrumented rerun;
the neutral adjustment improved dev metrics but stayed below the
character comparator, and Hungarian remained weak. No training, final
test, mobile run or review.

## Meeting after iteration 51 - semantic scoring and Android evidence

- Read: work/agent-journals/math.md | bytes: 14861 | sha256: 247221b7d87a7f7afc8030cddf399dbd48e5dc399e30fd7eb093099b155b6cf1
- Read: work/agent-journals/research.md | bytes: 13013 | sha256: 06e0deb098d2819b93ce06e1799498c8dc0f213f5d35ecd7153b273311e51fd7

| ID | WORK | GlaDOS question | Respondent | Status and next action |
| --- | --- | --- | --- | --- |
| G51-Q1 | WORK-0006 | How can semantic text be scored at the exact Qwen assistant boundary? | Research | Answered: preserve the pinned non-thinking wrapper and jointly tokenize prefix and each exact candidate. Check prefix identity, nonempty distinct tails and shifted FP32 log probabilities. Unequal-length total and mean are distinct controls, not interchangeable corrections. |
| G51-Q2 | WORK-0006 | What joins the compiled isolated test and actual Android proof? | Research | Answered: separate test APK and app ID, audited JNI and pinned fixtures, verify manifest/ABI and run only on approved arm64 handset. Private-state restart with actual process relaunch, bad update rejection and rollback is an additional gate. |
| G51-Q3 | WORK-0004 | What is the next authorized use of the LAN probe? | Research | Answered: verify builds, stock ARM64 and Linux endpoints on agreed LAN, exchange authenticated public IDs through trusted channel, capture client exact result and wrong-ID rejection plus cleanup. Address scope gives no data privacy. |
| G51-Q4 | WORK-0006 | How to distinguish output-letter or rank stickiness from topic scoring? | Math | Answered: fixed paired dev rows and own mapping per code arm; use only distinguishable controls for stickiness, then compare fixed semantic diagnosis using decoded metrics, paired flips and distribution. Changing in-prompt order is a separate contrast. |
| G51-Q5 | WORK-0006 | Which measurement controls protect the comparison from length and label priors? | Math | Answered: lock candidate text, tokens and termination; report length/sum variants and separately predeclared neutral prior. Duplicate and reversed scoring should agree. Bootstrap FLORES groups retaining both languages and all arms. |
| G51-Q6 | WORK-0004 | What would actually establish physical peer interoperability? | Math | Answered: separate authorized Android and Linux hosts, exact digests and bilateral pins, one fresh successful public square and one wrong-identity rejection on new session, sanitized endpoint receipts. Privacy needs independent threat/fault evidence. |

Both agents answered read-only. This is not a code review. No recipe
is selected from the dev results and no held-out run is authorized by
this meeting. Device and privacy release gates remain distinct.


## Iteration 52 - WORK-0006 reproducible aggregate comparison

Run `goal-sib200-semantic-repeat-20261206` on parent
`acb5899b0056f01ecd8fb12cf90d21ce0015d984`. Repeated the frozen
semantic diagnostic in a fresh pinned Linux CPU process, no score
changes. Added a strict receipt comparator. Aggregate results matched,
including the weak Hungarian outcome, with no row-by-row claim.
[Evidence](../WORK-0006-private-shared-learning/sib200-semantic-repeat-20261206.md).
The earlier parity denial remains unresolved; no training, final
test, device or review. Next meeting after 54.


## Iteration 53 - WORK-0006 signed synthetic Android APK pair

Run `goal-android-split-apk-pair-20261206` on parent
`026497d55156559ab0fa4f758fb51b16e93fcd6e`. Built separate target and
instrumentation APKs using the pinned fixture and reproduced JNI
artifact. Verified both local signatures, test-only manifests,
target package, exact contents and signatures.
[Evidence](../WORK-0006-private-shared-learning/android-split-apk-pair-20261206.md).
No install, Android runtime, cloud upload, production package or
independent review. Meeting due after 54.


## Iteration 54 - WORK-0003 strict synthetic projection contract

Run `goal-public-projection-contract-20261206` on parent
`aa046c57e04e5e28749c8fbc1f4fd816f04646c3`. Defined checked
fixed-point input/output boundary and observed exact integer and
rescale agreement for 70 public fixtures, including recombined
two-contribution arithmetic in one trusted process.
[Evidence](../WORK-0003-privacy-primitive-selection/evidence.md#stage-a-contract-and-two-local-contributions-2026-12-06).
No crypto, backend, privacy/phone acceptance or independent review.


## Meeting after iteration 54 - test APK and arithmetic/quality boundaries

- Read: work/agent-journals/math.md | bytes: 14861 | sha256: 247221b7d87a7f7afc8030cddf399dbd48e5dc399e30fd7eb093099b155b6cf1
- Read: work/agent-journals/research.md | bytes: 13013 | sha256: 06e0deb098d2819b93ce06e1799498c8dc0f213f5d35ecd7153b273311e51fd7

| ID | WORK | GlaDOS question | Respondent | Status and next action |
| --- | --- | --- | --- | --- |
| G54-Q1 | WORK-0006 | What proves the signed pair actually executes, and what differs in Firebase? | Research | Answered: verify signed artifact and require eight exact result cases and raw success marker on authorized ARM64. A hosted test additionally needs approved project and machine, recognizable runner results and a separate device receipt. Infrastructure/parser failure is not JNI failure. |
| G54-Q2 | WORK-0006 | What non-repetitive test can probe meaning without opening the test split? | Research | Answered proposal: preregister a fixed within-language text permutation on the same dev groups, hold menus and objectives fixed, compare actual input vs matched distractor margin and accuracy with grouped uncertainty. It tests input dependence, not learning or generalization. |
| G54-Q3 | WORK-0004 / WORK-0006 | Which Android proofs may share one handset without being conflated? | Research | Answered: signed fixture and authenticated Linux/Android toy tasks get separate receipts. Current APK has no network permission. Only a separate, authorized digest-bound synthetic delivery path could join transport and activation. |
| G54-Q4 | WORK-0006 | What did aggregate repeat establish and what alternative control could falsify the weak Hungarian path? | Math | Answered proposal: it establishes repeated dev totals only. Freeze a crossed input and instruction language control and report HU separately; require practical paired HU improvement and no material EN regression before investigating further. No tuning on this evidence. |
| G54-Q5 | WORK-0006 | What distinguishes exact toy A/B/A from application rollback? | Math | Answered: separate signed build is not even run evidence; A/B/A output is not crash recovery. One app installation must maintain immutable verified generations, survive interrupted commit/relaunch and explicit rollback without stale fallback. |
| G54-Q6 | WORK-0003 | How do two local contributions respect the signed fixed-point contract? | Math | Answered: sum residue projections before centered decode and rescale once, reject type/shape and ambiguous bounds, compare against wide integer oracle. Here only prequantized inputs and deterministic local masks are used; no secure sharing or privacy assertion. |

Research and Math actually replied read-only. This is coordination,
not independent review. The two optional dev experiments are distinct
hypotheses; neither promotes a rubric, opens holdout data, or modifies
the frozen acceptance thresholds. No change to Android or the privacy registry.


## Iteration 55 - WORK-0006 public dev text-substitution control

Run `goal-sib200-text-control-20261206` on parent
`470be7b039a205a32e1bdad2c2d0672465cb0109`. Followed G54-Q2 with one
pinned bilingual, label-blind derangement and matching-arm parity.
[Evidence](../WORK-0006-private-shared-learning/sib200-text-control-20261206.md). No training, final evaluation,
device/privacy evidence or independent review. Next meeting after 57.


## Iteration 56 - WORK-0006 named Android instrumentation report

Run `goal-android-split-report-20261206` on parent
`afbadde28532cdee4e17a15f4d6333c842c1f287`. Followed G54-Q1 by reporting
an explicit named test case without changing the existing eight native
assertions. Host JVM branch tests and pinned Android DEX build passed.
[Evidence](../WORK-0006-private-shared-learning/android-split-instrumentation-report-20261206.md).
No device, Firebase upload/run or independent review. Meeting after 57.


## Iteration 57 - WORK-0006 public dev crossed-prompt control

Run `goal-sib200-crossed-prompt-20261206` on parent
`90f4b5a729dbffc000d4640ede712be138fd887f`. Completed G54-Q4's separately
frozen 2x2 prompt-block diagnostic.
[Evidence](../WORK-0006-private-shared-learning/sib200-crossed-prompt-20261206.md). Matching-language cold aggregate
metrics and six parity checks passed. No training, held-out or device
result. No independent signoff.


## Meeting after iteration 57 - prompt controls, Android, protected projection

- Read: work/agent-journals/math.md | bytes: 14861 | sha256: 247221b7d87a7f7afc8030cddf399dbd48e5dc399e30fd7eb093099b155b6cf1
- Read: work/agent-journals/research.md | bytes: 13013 | sha256: 06e0deb098d2819b93ce06e1799498c8dc0f213f5d35ecd7153b273311e51fd7

| ID | WORK | GlaDOS question | Respondent | Status and next action |
| --- | --- | --- | --- | --- |
| G57-Q1 | WORK-0006 | What separately proves parser success, fixture success and startup/link failure following iteration 56? | Research | Answered: service recognizes exactly one named case with a matched start/terminal, but fixture success additionally requires the same raw invocation's correct terminal marker, count eight, final OK, and no error. Classify linkage or missing result from evidence, not as success or automatically a fixture mismatch. ADB first and separately validate the hosted parser if authorized. |
| G57-Q2 | WORK-0004 / WORK-0006 | Which first two authorized handset tests keep the runtime lanes distinct? | Research | Answered: run isolated signed fixture pair with APK digests/shared signer, physical model/ABI/API and test/cleanup evidence; run the signed or pinned Android ARM64/Linux square probe separately on the approved LAN, binding both peers, tested denial and trusted square 49 with corroboration. Do not equate another device or loopback with two-endpoint A72 acceptance. |
| G57-Q3 | WORK-0003 | What independent Stage B prep is reversible after exact Stage A alone? | Research | Answered: pin an immutable candidate dependency/build manifest and a public-W compiler/oracle contract offline, without registry admission or protocol launch until reviewed. Real preprocessing, authenticated roles, owner-only checks, leakage and abort remain gates, not defaults. |
| G57-Q4 | WORK-0006 | What does the crossed prompt-block screen mean and what contrast could isolate one factor? | Math | Answered before results: even a pass supports only the bundled prompt on this dev cohort. A separate heading-only contrast fixes candidates, neutral prior, input, and scoring; preserve formatting and check the actual changed bytes and token boundaries. Do not choose a prompt from this meeting. |
| G57-Q5 | WORK-0006 | How should the 99-pair one-cycle true-score interval be read? | Math | Answered: paired descriptive dispersion conditional on this donor cycle, not item-wise dominance or independent rows; no estimate across donor cycles. For further uncertainty, predeclare distinct cycles/blocks and use cluster resampling preserving bilingual arms. No repeat is required simply to show a preferred sign. |
| G57-Q6 | WORK-0003 | What field, rounding and disclosure checks separate agreement, privacy and useful offload? | Math | Answered: pin actual field with twice the worst signed accumulator below its prime; check input bounds and nearest-even, compare wide oracle, center and rescale once at owner, no wrap. Keep real preprocessing and authenticated/owner-only/abort proof separate. Compare complete cost against a matched local operation on named hardware. The arithmetic rehearsal's prime does not choose MASCOT security. |

Both respondents replied directly, read-only. Their durable prior
journals were read, not modified on their behalf. No independent review,
Android/hosted run, privacy approval or model promotion occurred.
Continue independent Stage B preparation; remote/generated model data
and any approved-backend claims remain held to their existing gates.


## Iteration 58 - WORK-0003 MP-SPDZ public-W compiler preparation

Run `goal-mascot-public-w-compile-20261206` on parent
`64d164447da7944d574dadb746a72c71f674691a`. Followed G57-Q3/Q6
with an immutable upstream pin and two identical compile-only outputs,
plus four listing regressions. [Evidence](../WORK-0003-privacy-primitive-selection/mascot-compile-probe-20261206.md).
No private computation, native VM execution or approval; actual field,
preprocessing, party binding, output release and native review stay open.
Next meeting after 60.


## Iteration 59 - WORK-0006 Android raw result gate and signed pair

Run `goal-android-split-raw-check-20261207` on parent
`904eb7df77b48e41d9f0a187afa9186f066920b1`. Implemented the strict named
report parser, tested it with the actual Java wrapper under JVM stubs
and rebuilt the signed isolated pair with exactly the previously
verified named DEX and ARM64 JNI bytes.
[Evidence](../WORK-0006-private-shared-learning/android-split-named-pair-20261207.md).
No device, production or hosted execution, and no independent review.
Meeting after 60.


## Iteration 60 - WORK-0006 fixed Hungarian heading control

Run `goal-sib200-heading-only-20261207` on parent
`55ca26f9110a053d8ce0a7308c7a904e4af2c5e8`. Followed G57-Q4 and kept
the Hungarian candidates and original score prior fixed.
[Evidence](../WORK-0006-private-shared-learning/sib200-heading-only-20261207.md). Candidate token tails, three parity
anchors and archived matching metrics passed. No training, held-out
access, device result or exact-revision review.


## Meeting after iteration 60 - raw runtime evidence, compilation and prompt factor

- Read: work/agent-journals/math.md | bytes: 14861 | sha256: 247221b7d87a7f7afc8030cddf399dbd48e5dc399e30fd7eb093099b155b6cf1
- Read: work/agent-journals/research.md | bytes: 13013 | sha256: 06e0deb098d2819b93ce06e1799498c8dc0f213f5d35ecd7153b273311e51fd7

| ID | WORK | GlaDOS question | Respondent | Status and next action |
| --- | --- | --- | --- | --- |
| G60-Q1 | WORK-0006 | What proves the signed pair actually ran and separates the hosted case? | Research | Answered: bind pair digests/signer, authorized device model/ABI/API, run identity/exit, exact named and final markers and scoped cleanup. Hosted adds verified physical/virtual class, runner configuration, matrix result and service recognition of one named test; neither is rollback, Qwen or device interop. |
| G60-Q2 | WORK-0004 | What can reduce interop friction without another loopback trial? | Research | Answered: offline explicit-target preflight/receipt driver checks exact binary pins, ABI/API, intended Linux interface/address and pairing schema/timeouts, prepares commands but does not choose peers or scan. Preserve out-of-band identity and two-endpoint control/results. |
| G60-Q3 | WORK-0003 | What native provenance and observed output still need checking after reproducible compilation? | Research | Answered: pin exact sources/submodules/patches, toolchain/deps/flags, actual protocol parameters, executable and dynamic closure, generated program; run clean rebuild. Genuine fresh preprocessing, authenticated role binding, checked owner-only output and abort/no-leakage still unproved. Upstream tag identity is not a signature assertion. |
| G60-Q4 | WORK-0006 | How can a heading-only effect be read beside the bundled +.2002 macro-F1? | Math | Answered before results: report its conditional effect only; zero overlap is not equivalence without a predeclared band. A sizable shift does not apportion the bundled effect or estimate interactions. Keep the two measurements separate. |
| G60-Q5 | WORK-0006 | How proceed without reusing dev for a product claim or opening the locked test? | Math | Answered: freeze one proposed recipe, comparators and paired thresholds before a one-pass, licensed, independent bilingual dev-confirm slice; check near-identical translations/source clusters and train overlap, report both languages and paired uncertainty. Otherwise label replays as such and avoid further tuning. |
| G60-Q6 | WORK-0003 | What separates input accounting from numeric/disclosure proof and useful cost? | Math | Answered: for the small case verify actual field greater than 2,064,512, exact independent oracle, centered decode and one rescale. Release no result on integrity/auth failure; record genuine preprocessing and successful/failed full cost per verified projection against matched local precision, not compiler counts. |

Both agents actually replied read-only. This is coordination, not independent
review or approval. Keep the handset, model, protected backend, and market
claims gated independently. The next bounded host preflight can proceed with
fixed public test fixtures; no scan, authorization inference or user-data
test was approved.


## Iteration 61 - WORK-0004 exact-target Android/Linux square preparation

Run `goal-noise-pair-plan-20261207` on parent
`77646c646c0ced866a1c32db4eeb3792dae76c0e`. Implemented G60-Q2 as an
[offline command planner and two-endpoint acceptance procedure](../WORK-0004-session-conformance/noise-android-pair-preflight-20261207.md).
Rebuilt exact Android ARM64 bytes and a locked Linux x86-64 probe, then
verified five focused tests and CLI acceptance/rejection with fake endpoint
metadata. No device, ADB, listener, product integration or review.
Next meeting after 63.


## Iteration 62 - WORK-0006 bilingual dev-confirm contamination preflight

Run `goal-dev-confirm-isolation-20261207` on parent
`fda2c0dfa92e3a7002002d159032acf5819ba232`. Followed G60-Q5: stop prompt
tuning on the seen 99 and add an offline train/dev overlap gate with aggregate
output. [Evidence](../WORK-0006-private-shared-learning/dev-confirm-isolation-20261207.md).
Five focused tests passed; the real pinned reference caught deliberate train
and dev copies. No source selected, no locked test, scoring, training or
exact-revision approval. Next meeting after 63.


## Iteration 63 - WORK-0003 recursive upstream source closure

Run `goal-mascot-recursive-source-20261207` on parent
`7406867f441f2062f6f99564f514a7be9c57c0b8`. Verified and locked eight direct
and nine nested dependency paths on exact upstream commits/trees; validated
the [local verifier and checkout](../WORK-0003-privacy-primitive-selection/mascot-native-source-lock-20261207.md)
with four focused tests and a live-source clean/contaminated contrast.
No native MPC runtime or privacy proof. Meeting after 63 below.


## Meeting after iteration 63 - physical pair, source isolation and native provenance

- Read: work/agent-journals/math.md | bytes: 14861 | sha256: 247221b7d87a7f7afc8030cddf399dbd48e5dc399e30fd7eb093099b155b6cf1
- Read: work/agent-journals/research.md | bytes: 13013 | sha256: 06e0deb098d2819b93ce06e1799498c8dc0f213f5d35ecd7153b273311e51fd7

| ID | WORK | GlaDOS question | Respondent | Status and next action |
| --- | --- | --- | --- | --- |
| G63-Q1 | WORK-0004 | What is the shortest real Android/Linux evidence path after offline preflight? | Research | Answered: explicitly authorized arm64/API26+ physical handset and Linux LAN pair, exact build hashes and trusted fresh bilateral identities, isolated authorized unlisted and trusted square 49 with corroborated server evidence; retain model/ABI/API and cleanup without IP/serial/pins. Do not equate ADB forwarding, loopback or another handset with A72 LAN, APK or privacy evidence. |
| G63-Q2 | WORK-0003 | What must be locked after resolving the recursive Gitlinks? | Research | Answered: exact OS/ABI/sysroot, compiler/linker/binutils, flags and actually consumed headers/archives including OT/cryptoTools, GMP, Sodium, OpenSSL and Boost only as used; bind loader, all transitive dynamic paths/hashes, RPATH and link map. Clean reproducible build is not real preprocessing, integrity or disclosure proof. |
| G63-Q3 | WORK-0006 | What independently sourced confirmation corpus could qualify for consideration? | Research | Answered: freeze immutable source group/translation IDs and dates, bilingual label mapping, annotation/QA, exclusions, deltas vs all material used and consent for intended access. Require original source rights chain, translatable text/annotation rights and applicable commercial/export/retention terms, not just repo metadata; quarantine unresolved items. No source chosen. |
| G63-Q4 | WORK-0006 | What can a zero overlap screen mean, and what metrics follow? | Math | Answered: reconcile source/digest, bilingual group and comparison coverage; check exact/near and short-text cases against independent oracle. Separately audit cross-language/semantic source origin. Proposed advance thresholds (not yet a frozen recipe): mean macro-F1 +.03, no language drops more than .02, paired lower bound above zero; report both against unchanged and train-only controls. |
| G63-Q5 | WORK-0003 | What exact field, correctness and owner-only disclosure evidence do source pins leave open? | Math | Answered: actual reviewed p > 2,064,512 for 64x128; decode signed canonical outputs and match all 128 to independent wide-int oracle before rescale once. Real authenticated preprocessing, genuinely fresh masks where applicable, no non-owner plaintext or accepted result on integrity/round-binding loss. This is not a standalone confidentiality proof. |
| G63-Q6 | WORK-0004 | How distinguish identity-specific rejection from an unreachable host? | Math | Answered: bracket the negative with successful authenticated runs on the same pair/port/build; alter only the relevant expected/presented ID and use fresh sessions. Require identity-specific failure on an established transport and no handler result; classify timeout-only or lack of bilateral evidence as inconclusive. |

Research and Math actually responded read-only; peer journals were read and
not modified on their behalf. No independent review or release approval.
Keep the hardware check dependent on authorized real endpoints. Next
reversible backend work is to freeze the native build input closure,
including audit of upstream build-time retrieval, without admitting a backend.


## Iteration 64 - WORK-0003 observed native prerequisites

Run `goal-mascot-native-prereqs-20261207` on parent
`023a41babb7c5d12847c16cd4894138dd3630ae0`. Applied G63-Q2 by running
local independent compile/link probes: GMP and OpenSSL passed; Sodium and
two Boost development headers blocked compilation. The pinned upstream
recipe's build-time fetch and unavailable network isolation separately
block the offline build. [Evidence](../WORK-0003-privacy-primitive-selection/mascot-native-prereqs-20261207.md).
No upstream build, native party or security verification. Next meeting
after 66; keep independent handset and evaluation gates separate.


## Iteration 65 - WORK-0003 signed native dependency staging for small probes

Run `goal-mascot-native-staged-probes-20261207` on parent
`9e6d4326b5a550f0443bf258b71bc1c223edc30f`. Fixed the observed
Sodium/Boost probe gap with seven exact signed Debian package inputs
extracted to scratch, not installed. All five independent C++20
compile/link checks now pass.
[Evidence](../WORK-0003-privacy-primitive-selection/mascot-native-staged-probes-20261207.md).
No full sysroot, upstream build, protocol, privacy or review; libOTe
build-time retrieval and isolation are still open. Next meeting after 66.


## Iteration 66 - WORK-0003 selected OT build-time source dependencies

Run `goal-mascot-ot-build-sources-20261207` on parent
`59de40e83b0e2cf142581397af5396396d818e92`.
[Evidence](../WORK-0003-privacy-primitive-selection/mascot-ot-build-sources-20261207.md).
Verified five pristine local source snapshots and three retrieval edges.
The pinned coproto commit object is available but the unmodified upstream
tag test returned 1; passive source staging alone does not guarantee
offline configuration. Scratch contamination rejected. No native build
or runtime. Meeting after 66 below.


## Meeting after iteration 66 - staged native closure, guarded resolution and model evidence

- Read: work/agent-journals/math.md | bytes: 14861 | sha256: 247221b7d87a7f7afc8030cddf399dbd48e5dc399e30fd7eb093099b155b6cf1
- Read: work/agent-journals/research.md | bytes: 13013 | sha256: 06e0deb098d2819b93ce06e1799498c8dc0f213f5d35ecd7153b273311e51fd7

| ID | WORK | GlaDOS question | Respondent | Status and next action |
| --- | --- | --- | --- | --- |
| G66-Q1 | WORK-0003 | How do signed direct probe inputs differ from actual native closure? | Research | Answered: bind exact compiler/as/ld/sysroot/libc/runtime, actual dependency files/headers and archives from depfiles/link map, resolved interpreter, DT_NEEDED/RUNPATH and recursive shared/runtime-loaded modules, hashes and ABI. Reject undeclared fallback and record clean rebuild apart from runtime. |
| G66-Q2 | WORK-0003 | Which reversible evidence and guard should precede an offline OT build? | Research | Answered: pin upstream/ref resolution to immutable commit/tree, required source bytes/rights and actual options/edges including transitive deps. Fail closed on mutable or unresolved refs, staged mismatch, dirty sources, system/network fallback or unexpected edges. Scope a verified offline cache and leave registry untouched. |
| G66-Q3 | WORK-0004 | What is the next useful exact-pair refinement and minimum real evidence? | Research | Answered: rehearse the explicit serial/interface, role/pin order, bounds and receipt without probing devices; build on existing planner instead of another loopback. On authorized physical arm64 handset/Linux pair, require wrong-pin rejection, fresh trusted square 49 with server completion, pinned builds, ABI/API and scoped cleanup. No raw device/network IDs or A72 claim from other hardware. |
| G66-Q4 | WORK-0003 | What does an integrity rejection show and how should cold and warm cost be reported? | Math | Answered: an isolated authorized test must show the exact integrity-specific abort, no valid output or clear fallback, bounded cleanup, and a fresh valid retry. Cold includes complete setup/preprocessing/transport/check/open. Warm disclose observed successes N, online-only and total including preparation divided by N, retry/failure costs and per-party bytes/RSS. Neither proves secrecy. |
| G66-Q5 | WORK-0006 | What preregistered bilingual exploratory gate handles comparators and weak class support? | Math | Answered: one frozen candidate and unchanged Qwen on paired untouched groups, plus train-only NB strength control; match local/pooled/Fed when attributing federation. Bootstrap paired group with languages and arms intact, freeze seed/draws/class strata. Mean F1 gain at least .03, no language point drop below -.02 and paired mean lower bound above zero; language non-inferiority requires a separate simultaneous confidence gate. Missing pairs or insufficient support are inconclusive. |
| G66-Q6 | WORK-0006 | What distinctly establishes Android build, actual toy activation and useful Qwen behavior? | Math | Answered: ABI pin is linkage only; actual physical toy test must show exact PTD outputs and rejection, durable cold B and rollback A with correct generation/crash cases. Real Qwen requires pinned sidecars, fixed-token fresh/cache tests, untouched bilingual comparisons and measured cold/warm latency, PSS/RSS/energy/crashes. No device or quality proof from toy-only results. |

Both agents actually responded. Read their unchanged durable journals; did not
append on their behalf. No independent exact-revision, hardware, license,
security, or release approval. Continue any verified offline-source work only
under its current scope, with physical device and quality lanes separate.


## Iteration 67 - WORK-0006 source-paired bilingual scoring method

Run `goal-dev-confirm-paired-gate-20261207` on parent
`a0338e6466a8bc2b489c1e5307e8f28fe8c8599e`. Implemented the G66-Q5
[scoring method](../WORK-0006-private-shared-learning/dev-confirm-paired-gate-20261207.md)
with frozen comparators, whole-group stratified resampling, minimum class
coverage and no optimistic handling of missing or degenerate outcomes.
Four test cases and a CLI run used only fabricated predictions.
No corpus selection, real scores, locked test or approval. Next meeting
after 69.


## Iteration 68 - WORK-0004 bounded physical-pair observation checker

Run `goal-noise-pair-observation-20261207` on parent
`5b3d10d6a80c253fa8d8bbb423bd932b793577a7`. Followed G63-Q6/G66-Q3 without
another loopback: verified a strict observation gate for the selected builds,
successful bookends and denial-specific negative evidence.
[Evidence](../WORK-0004-session-conformance/noise-android-pair-observation-20261207.md).
Five focused tests and two fabricated CLI outcomes passed. Known limit:
the old build's silence or timeout alone does not establish explicit
server denial. No handset, network run, ADB or acceptance. Meeting after 69.


## Iteration 69 - WORK-0003 additive build-process socket denial probe

Run `goal-mascot-socket-deny-build-20261207` on parent
`dfef8652afbc7ec57dac451b1fb642b0c9dd3b1f`. Verified Linux x86-64
[wrapper and actual controls](../WORK-0003-privacy-primitive-selection/mascot-socket-deny-build-probe-20261207.md):
descendant socket creation denied, inherited descriptors sanitized,
socket-backed streams refused and harmless local compilation allowed.
Not namespace, filesystem or hostile-code isolation; no upstream configure
or native runtime. Meeting after 69 below.


## Meeting after iteration 69 - build containment and evidence boundaries

- Read: work/agent-journals/math.md | bytes: 14861 | sha256: 247221b7d87a7f7afc8030cddf399dbd48e5dc399e30fd7eb093099b155b6cf1
- Read: work/agent-journals/research.md | bytes: 13013 | sha256: 06e0deb098d2819b93ce06e1799498c8dc0f213f5d35ecd7153b273311e51fd7

| ID | WORK | GlaDOS question | Respondent | Status and next action |
| --- | --- | --- | --- | --- |
| G69-Q1 | WORK-0003 | What CMake configuration controls must be reviewed before a native attempt? | Research | Answered: pin CMake and clean cache; audit effective FetchContent, ExternalProject, custom/Git download and registries; bind verified local checkout overrides, disable update/download explicitly and treat fully disconnected modes as defense in depth. Check resulting trace, link plan and sysroot inputs for unapproved fallback. |
| G69-Q2 | WORK-0003 | What does an inherited build socket filter establish on this host? | Research | Answered: covered socket operations denied in the tested descendant scope, after inherited descriptor/proxy checks. Verify children and io_uring/indirect surface separately; no network namespace, arbitrary IPC/broker, ambient data, hostile code or supply-chain isolation proof. No scope expansion. |
| G69-Q3 | WORK-0004 | What useful diagnostic is missing from the old Linux listener? | Research | Answered: emit a bounded sanitized marker only at an observed unlisted-identity authorization decision, or keep the narrower failure/no-handler claim. Require old/new artifact scope, approved real handset/Linux pair, fresh identities, clear negative and trusted 49 with same-route corroboration and cleanup. |
| G69-Q4 | WORK-0006 | What remains before the synthetic scoring method can support model quality? | Math | Answered: one frozen candidate/artifact and scorer vs unchanged Qwen and train-only NB on truly unused rights-checked source groups with adequate paired bilingual label coverage; one run, no final-test access. Scorer controls alone do not measure model utility. |
| G69-Q5 | WORK-0003 | Which runtime/privacy assumptions survive a green host-build filter? | Math | Answered: still need the exact runtime real preprocessing, actual field/canonical wide-int result, authenticated roles, owner-only checked opening and correct abort before output under an authorized test. Separate collusion, metadata leakage and deployment review; build filter proves none of them. |
| G69-Q6 | WORK-0004 | What makes the negative receipt report an observation, not an expectation? | Math | Answered: separately bind real build/session/pair evidence and both endpoint observations, positive before/after unchanged route; require identity-specific auth/allowlist rejection at the declared stage for the deliberately unlisted fixture, no handler or result. Timeouts alone remain inconclusive. |

Actual peer feedback received read-only; only this journal was edited.
No exact-revision, hardware, runtime, privacy or release approval. Independent
quality and Android lanes continue separately. Next meeting after 72.


## Iteration 70 - WORK-0004 typed listener denial marker

Run `goal-noise-listener-denial-marker-20261207` on parent
`69ae2f1d315a07789796fe1d2b7202317f5cd071`. Implemented the G69-Q3
[typed one-shot diagnostic](../WORK-0004-session-conformance/noise-local-denial-marker-20261207.md)
with no identifier in the marker and no listener termination. The old
receipt artifact pins remain unchanged. No physical pair, device or review
accepted. Next meeting after 72.


## Iteration 71 - WORK-0004 exact typed-denial pair profile

Run `goal-noise-marker-v2-pair-20261207` on parent
`ecf1013bcf536fb98eb15b938c9b408216a4a713`. Bound the listener's
[typed marker to two exact build hashes](../WORK-0004-session-conformance/noise-marker-v2-pair-20261207.md)
and prevented legacy operator reports from satisfying that marker gate.
No phone exposure, physical corroboration, app rollout or security acceptance.
Meeting after 72.


## Iteration 72 - WORK-0006 one frozen prompt-routing candidate

Run `goal-dev-confirm-prompt-candidate-20261207` on parent
`0ca94ada5ee765c7dee0c1a78d08b8a4bdbbc056`. The
[recipe](../WORK-0006-private-shared-learning/dev-confirm-prompt-candidate-20261207.md)
fixes Hungarian input plus the entire English block and its own neutral prior,
reuses English exactly, and fails closed on unstable score paths.
No new cohort chosen/scored, test split, training or promotion. Meeting below.


## Meeting after iteration 72 - confirmation and physical evidence

- Read: work/agent-journals/math.md | bytes: 14861 | sha256: 247221b7d87a7f7afc8030cddf399dbd48e5dc399e30fd7eb093099b155b6cf1
- Read: work/agent-journals/research.md | bytes: 13013 | sha256: 06e0deb098d2819b93ce06e1799498c8dc0f213f5d35ecd7153b273311e51fd7

| ID | WORK | GlaDOS question | Respondent | Status and next action |
| --- | --- | --- | --- | --- |
| G72-Q1 | WORK-0006 | What is one falsifiable path to rights-cleared original bilingual topics and independent clusters? | Research | Answered: propose newly authored texts with explicit original/translation grants, prefreeze topic × original-language balance and minimum independent sources, blind native label and translation QA; independent custodian hashes manifests and dedups before score. Reject missing rights, quotas, QA or overlap conditions. Proposal only, no recruitment or row selection authorized. |
| G72-Q2 | WORK-0006 | What must be frozen before a whole-English-block switch is measurable? | Research | Answered: exact HU route plus neutral prior, unchanged HU control/EN anchor, model/tokenizer/template/runtime and original-train-only NB; prefreeze cohort/group/exclusions and separate digest. Fix paired metric, grouping, thresholds, failure and cache/oracle parity; no decomposition of the combined switch or retrospective rubric choice. |
| G72-Q3 | WORK-0004 | What separates the exact typed-marker builds from proof of physical interop? | Research | Answered: use both new hashes on independent authorized physical arm64 handset/Linux endpoints over the agreed LAN; verify pins out of band and require attributable typed refusal plus client failure and no handler/job, with a separate fresh trusted 49 and server completion. Record sanitized endpoint evidence and ABI/API; no old log/timeout, loopback substitution or privacy claim. |
| G72-Q4 | WORK-0006 | What is the effect of exact English prediction reuse on the frozen gate? | Math | Answered: EN delta exactly zero on point and each draw, mean and interval half HU, mean ≥ .03 implies HU ≥ .06 with lower >0; exact rational point comparison and existing degeneracy rule. EN preservation is by construction, not a new equivalence estimate. Report absolute EN and NB. |
| G72-Q5 | WORK-0006 | Which unit and invalid-run rules protect the confirmation? | Math | Answered: unique independently verified source-origin groups, all paired language/arm predictions, at least 12 per class (a floor), stratified draws. Before outputs bind provenance, rights, mapping, overlap and controls. No dropped rows or selective retries; predeclared identical recovery only without result exposure, else inconclusive. This recipe chooses no automatic retry. |
| G72-Q6 | WORK-0006 / WORK-0004 | What blocks candidate progression, and what claims remain unsupported after a positive result or typed receipt? | Math | Answered: eligible failure does not support progression; upper HU bound below +.06 contradicts the practical claim on that cohort, while wide bounds/ineligible support leave it unconfirmed. Passing is routing, not learning or Android. Typed diagnostic still needs authorized physical paired trial, known-good bookends, no negative result and sanitized receipts; reviewed private compute is separate. |

Both agents actually answered; their durable journals were read without
editing them. No exact-revision approval, deployment, license, privacy
or device outcome inferred. Next meeting after iteration 75.


## Iteration 73 - WORK-0003 fetch-off lower OT build

Run `goal-mascot-lower-ot-build-20261207` on parent
`4080da31f37ec631af153437ea018bbb1f91d536`. The
[scoped configure and archive recipe](../WORK-0003-privacy-primitive-selection/mascot-lower-ot-build-20261207.md)
staged function2 in scratch and produced Macoro and coproto archives with
the additive guard and observed CMake-language package paths. No full
provider/MP-SPDZ native build, runtime, privacy or independent review.
Next meeting after 75.


## Iteration 74 - WORK-0003 pinned cryptoTools dependency and build

Run `goal-mascot-cryptotools-build-20261207` on parent
`2ecbd0f1160c4840e1d90ed8fdc9e50e800457ae`. The
[scoped cryptoTools build](../WORK-0003-privacy-primitive-selection/mascot-cryptotools-build-20261207.md)
uses pristine pinned libdivide bytes, guarded configuration and real compiler
depfile evidence. No MASCOT configuration/runtime, license selection or
privacy approval. Next meeting after 75.

## Iteration 75 - WORK-0004 selected Linux route preflight

Run `goal-noise-linux-route-20261207` on parent
`70054249203c000dd5b82244aa889c4bdefd0fbf`.
The [marker-v2 operator guide](../WORK-0004-session-conformance/noise-marker-v2-pair-20261207.md#optional-linux-route-consistency-check-iteration-75)
now describes how to validate one source-bound route snapshot before the
physical lab. Missing snapshots are explicit, not treated as verified.
No live reachability or device result. An agent meeting is due before
iteration 76; exact-revision review is open.

## Meeting after iteration 75 - open route and native build questions

- Read: work/agent-journals/math.md | bytes: 14861 | sha256: 247221b7d87a7f7afc8030cddf399dbd48e5dc399e30fd7eb093099b155b6cf1
- Read: work/agent-journals/research.md | bytes: 13013 | sha256: 06e0deb098d2819b93ce06e1799498c8dc0f213f5d35ecd7153b273311e51fd7

| ID | WORK | Coordinator question | Respondent | Status and next action |
| --- | --- | --- | --- | --- |
| G75-Q1 | WORK-0004 | Which actual iproute2 release fixtures confirm the source-bound JSON format on intended Linux operator hosts? | Research | Open: source mapping checked; capture sanitized versions on authorized hosts before claiming portability. |
| G75-Q2 | WORK-0004 | What controls distinguish route consistency from evidence that the typed rejection belongs to the intended phone? | Math | Open: preserve fresh trusted bookends and require actual endpoint observations; no physical attribution from the planner. |
| G75-Q3 | WORK-0003 | Which exact libOTe options activate the MASCOT-required OT paths on the staged Sodium build? | Research | Open: inspect pinned configuration and callers before changing the build profile. |
| G75-Q4 | WORK-0003 | Which lower-dependency receipt would distinguish a linked Sodium-enabled libOTe archive from a successful full MASCOT offline phase? | Math | Open: define distinct acceptance observations; never infer protocol or privacy from linkage. |
| G75-Q5 | WORK-0003 | Does the next libOTe configuration introduce additional fetch or dependency paths not covered by the observed cryptoTools trace? | Research | Open: trace against actual frozen inputs before permitting a configure claim; no blind fetch. |

Only the existing durable peer journals were available; no new answer or
approval is recorded. Do not advance dependent physical acceptance or claim
MASCOT configuration/runtime success. Independent source inspection and
existing synthetic regression work can continue without those decisions.

## Iteration 76 - WORK-0003 exact static Sodium prerequisite

Run `goal-mascot-sodium-static-20261207`, parent
`555e02a87e9fbceda583a3ad9fd423386c3ffff1`. The
[static lab check](../WORK-0003-privacy-primitive-selection/mascot-sodium-static-20261207.md)
confirmed stock Sodium supports the scoped Ristretto smoke but lacks the
custom Montgomery symbols. The source observations distinguish the
SoftSpoken/Silent extension from the caller's own base OT. No guarded
libOTe configure, application/privacy claim or peer approval. G75-Q3/Q5
remain open for peer review; next meeting after iteration 78.

## Iteration 77 - WORK-0003 guarded libOTe configuration

Run `goal-mascot-libote-config-20261207` on
`a3d9a3f1932f753a4d4a1bdf199ab8367b3bde6f`. The
[configure receipt](../WORK-0003-privacy-primitive-selection/mascot-libote-config-20261207.md)
binds staged Sodium and checks effective flags, including PPRF despite
the cached OFF value. Missing explicit Sodium input is rejected. A separate
guarded build produced a 33-member libOTe archive; no consumer executable,
protocol, privacy or peer approval. Meeting due after iteration 78.

## Iteration 78 - WORK-0003 scoped native consumer link

Run `goal-mascot-libote-consumer-20261207` on
`6cf7d52d6c3d36972ea8e1d94919088a2a576e61`. The
[separate consumer](../WORK-0003-privacy-primitive-selection/mascot-libote-consumer-20261207.md)
tests one local executable with explicit archive inputs and a missing
Sodium control. No MASCOT party, OT exchange, privacy or approval.

## Meeting after iteration 78 - link evidence and first party boundary

- Read: work/agent-journals/math.md | bytes: 14861 | sha256: 247221b7d87a7f7afc8030cddf48e5dc399e30fd7eb093099b155b6cf1
- Read: work/agent-journals/research.md | bytes: 13013 | sha256: 06e0deb098d2819b93ce06e1799498c8dc0f213f5d35ecd7153b273311e51fd7

| ID | WORK | Coordinator question | Respondent | Status and next action |
| --- | --- | --- | --- | --- |
| G78-Q1 | WORK-0003 | Which MP-SPDZ-only transitive prerequisites and build rules are still outside the consumer link closure? | Research | Open: reconcile pinned Makefile and source lock before running any full build recipe. |
| G78-Q2 | WORK-0003 | Which executable-selection observation will prove the actual party uses the intended extension and checking path rather than merely linking it? | Math | Open: require a separately specified runtime check before attaching any protocol conclusion. |
| G78-Q3 | WORK-0003 | How can native dependency provenance remain reproducible across separate build paths despite embedded debug paths? | Research | Open: compare declared toolchain and debug-path normalization before interpreting digests across hosts. |
| G78-Q4 | WORK-0003 | What is the smallest fixed circuit that exercises a checked real party operation without conflating correctness with privacy? | Math | Open: qualify the disposable fixture and expected output/error boundaries before any party run. |
| G78-Q5 | WORK-0004 | Which operator-supplied receipt still distinguishes the Android peer path from host-only library linkage and route planning? | Research | Open: require the actual paired test with independent endpoints and neither host-only substitute. |

Only existing durable journals were available; no new reply, agreement or
approval. Independent source checks and local synthetic regressions may
proceed. Do not treat unresolved shared questions as acceptance of a party
run, physical-device evidence or a privacy profile.

## Iteration 79 - WORK-0003 actual MP-SPDZ OT adapter object

Run `goal-mascot-matrix-object-20261208` on
`8ad8a7f90818d4948bd82531a4651da4d7b38ea5`. The
[adapter compile check](../WORK-0003-privacy-primitive-selection/mascot-matrix-object-20261208.md)
targets the real caller and checks its generated headers and symbol
references. This is separate from linking the full program; G78
ownership and protocol questions remain open. Next meeting after 81.

## Iteration 80 - WORK-0003 ref10 base-OT partial link

Run `goal-mascot-baseot-ref10-20261208` on
`e3e3a21c8ce9f5e01c3c61ff138ea39108fc86e7`. The
[ref10 build and caller binding](../WORK-0003-privacy-primitive-selection/mascot-baseot-ref10-20261208.md)
resolved all six expected symbols in a partial object; omitting the archive
left them unresolved. No final executable, party or privacy. Outstanding
G78 questions remain open; meeting after iteration 81.

## Iteration 81 - WORK-0003 guarded MP-SPDZ Make build

Run `goal-mascot-party-build-20261208` on
`bc066e23b382434f63f24c5f9b5da7d87f2c150d`. The
[party build record](../WORK-0003-privacy-primitive-selection/mascot-party-build-20261208.md)
distinguishes upstream compiler/link recipes observed under the additive
guard from any protocol or portability result.

## Meeting after iteration 81 - from native build to an authorized lab

- Read: work/agent-journals/math.md | bytes: 14861 | sha256: 247221b7d87a7f7afc8030cddf399dbd48e5dc399e30fd7eb093099b155b6cf1
- Read: work/agent-journals/research.md | bytes: 13013 | sha256: 06e0deb098d2819b93ce06e1799498c8dc0f213f5d35ecd7153b273311e51fd7

| ID | WORK | Coordinator question | Respondent | Status and next action |
| --- | --- | --- | --- | --- |
| G81-Q1 | WORK-0003 | Which direct and indirect shared-object versions must be frozen to make a repeatable isolated MASCOT execution? | Research | Open: reconcile ELF dependencies with the exact staged versus host inputs; do not assume the Make trace observes loading. |
| G81-Q2 | WORK-0003 | With C ref10 base OT selected, which measurement distinguishes verified protocol correctness from one successful output? | Math | Open: bind expected authenticated output, input roles and failure conditions to the existing synthetic experiment. |
| G81-Q3 | WORK-0003 | What command-level evidence rejects implicit fetch, promotion of relaxed flags, or an accidental older libOTe branch in the next build? | Research | Open: audit the exact recipe and binary/loader receipts separately; no substitution. |
| G81-Q4 | WORK-0003 | Which results would falsify the experimental value once exact installed party executables and topology are available? | Math | Open: record fallback criteria, expected outputs and measurement scope before actual protocol access. |
| G81-Q5 | WORK-0004 | Which operator-ready path can capture the missing real Android accepted/denied/accepted sequence without broadening the experiment? | Research | Open: preserve two independent authorized devices, exact paired binaries, no public exposure or real data. |

Only prior peer journals were available; no answer, decision or qualified
approval is inferred. Independent local build/debug work may continue.
Runtime/physical acceptance and privacy claims remain separately gated.

## Iteration 82 - WORK-0003 pin the exact Linux loader result

Run `goal-mascot-party-loader-20261208` on
`cd832eb2c2f25a574def597baacb40b2821d988a`. The
[loader check](../WORK-0003-privacy-primitive-selection/mascot-party-loader-20261208.md)
checks explicit candidate, staged and host dependencies without entering
the party program. No protocol execution, peer review or privacy proof.
G81 party assumptions remain open. Next meeting after iteration 84.

## Iteration 83 - WORK-0003 pin Stage B field and fixture

Run `goal-mascot-public-w-stage-b-20261208` on
`9cd23c2cd43e7329b7ea49164a7fc0b8b8f5daca`. The
[field and fixture preflight](../WORK-0003-privacy-primitive-selection/mascot-stage-b-public-w-preflight-20261208.md)
verified two identical compiler outputs and pinned the signed P0 oracle.
Upstream listeners bind to all IPv4 interfaces; a loopback destination
is not sufficient. No runtime, peer approval or privacy evidence.
Meeting after iteration 84.

## Iteration 84 - WORK-0003 source-pinned local lab networking

Run `goal-mascot-loopback-lab-20261208` on
`975499f6b53d0eb33d7eca61634a604a4a926a26`. The
[lab evidence](../WORK-0003-privacy-primitive-selection/mascot-loopback-lab-20261208.md)
uses the two compiled network objects for a standalone loopback socket check.
The actual patched party executable and protocol remain untested.

## Meeting after iteration 84 - contain the Stage B run

- Read: work/agent-journals/math.md | bytes: 14861 | sha256: 247221b7d87a7f7afc8030cddf399dbd48e5dc399e30fd7eb093099b155b6cf1
- Read: work/agent-journals/research.md | bytes: 13013 | sha256: 06e0deb098d2819b93ce06e1799498c8dc0f213f5d35ecd7153b273311e51fd7

| ID | WORK | Coordinator question | Respondent | Status and next action |
| --- | --- | --- | --- | --- |
| G84-Q1 | WORK-0003 | Is there another socket path linked and exercised by the exact MASCOT flags? | Research | Open: audit the full target and its dynamic dependencies; the two-object probe covers only two paths. |
| G84-Q2 | WORK-0003 | What isolation evidence distinguishes mere loopback binding from safe lab co-residency? | Research | Open: preflight process isolation and capture actual endpoints separately from synthetic fixture integrity. |
| G84-Q3 | WORK-0003 | What direct evidence ties the private P0 result to the successful integrity check and bounds rather than just a print? | Math | Open: require matching signed fixture, joint exits, and observed semantics; no protocol claim at this stage. |
| G84-Q4 | WORK-0003/0005 | How should fresh setup, preprocessing and online costs be reported without double counting or calling a partial trial feasible? | Math | Open: treat shared elapsed time and per-party resource observations separately. |
| G84-Q5 | WORK-0004 | Which actual device run can be performed without conflating the loopback lab with Android–Linux interop? | Research | Open: keep the exact prebuilt pair and physical-machine proof separate. |

Prior journal findings constrain the synthetic scope and independent interop
gate. There are no fresh peer answers to these questions and no independent
approval. Open questions from G81 remain open. Next meeting after iteration 87.

## Iteration 85 - WORK-0003 link the exact loopback lab candidate

Run `goal-mascot-loopback-party-build-20261208` on
`8f4f572fa4d1fd1afc68b7274b0be2913ffc5677`.
The [native build](../WORK-0003-privacy-primitive-selection/mascot-loopback-party-build-20261208.md)
linked both patched translation units into the wired candidate, and
its pinned loader list passed on the same pair. No party launch.
Actual read-only Research and Math responses to G84-Q1–Q4 are
summarized in the [handoff](../WORK-0003-privacy-primitive-selection/mascot-stage-b-agent-handoff-20261208.md)
with implications for the first run. G84-Q5 and qualified review
remain open. Next meeting after iteration 87.

## Iteration 86 - WORK-0003 stage fresh offline TLS role state

Run `goal-mascot-lab-tls-state-20261208` on
`87e1cf88110b36cb26ffa812350e0aac85992188`. The
[TLS staging evidence](../WORK-0003-privacy-primitive-selection/mascot-lab-tls-state-20261208.md)
verified two independent offline local identities and exact per-role
trust/key arrangements under the socket guard. This advances the
Research G84-Q2 recommendation but does not establish handshake,
party isolation or required integrity checks. Default execution
environment refused ptrace; no party was launched. Next meeting
after iteration 87.

## Iteration 87 - WORK-0006 join frozen bilingual dev-confirm arms

Run `goal-dev-confirm-cohort-runner-20261208` on
`a7d457a1eaeeef3148e39f79d883afd1212708c9`. The
[runner record](../WORK-0006-private-shared-learning/dev-confirm-cohort-runner-20261208.md)
connects the overlap preflight, exact Qwen route, train-only comparators
and paired aggregate. A real independent cohort remains unavailable;
no original final test, adaptation or product gate is exercised.

## Meeting after iteration 87 - bind the next runnable evidence

- Read: work/agent-journals/math.md | bytes: 14861 | sha256: 247221b7d87a7f7afc8030cddf399dbd48e5dc399e30fd7eb093099b155b6cf1
- Read: work/agent-journals/research.md | bytes: 13013 | sha256: 06e0deb098d2819b93ce06e1799498c8dc0f213f5d35ecd7153b273311e51fd7

| ID | WORK | Coordinator question | Respondent | Status and next action |
| --- | --- | --- | --- | --- |
| G87-Q1 | WORK-0006 | Which origin and translation provenance can qualify an independent HU/EN cohort under the fixed seven-label mapping? | Research | Open: validate source metadata and rights without selecting a licence or reading scored outcomes. |
| G87-Q2 | WORK-0006 | What support deficit, distribution shift or dependence makes the paired interval inconclusive even with fixed outcomes? | Math | Open: retain all strata and thresholds and review source grouping before scoring. |
| G87-Q3 | WORK-0006 | What minimal exact source and runtime receipt is needed before interpreting the aggregate as a candidate decision? | Math | Open: bind corpus and whole recipe hashes and verify same unchanged baseline across all arms. |
| G87-Q4 | WORK-0004 | Which actual device can run the exact Android/Linux pair without emulation being reported as device evidence? | Research | Open: check authorized physical-device availability and keep the pure synthetic probe separate. |
| G87-Q5 | WORK-0003 | What supported laboratory environment can observe the complete MASCOT process topology while retaining TLS identity and endpoint isolation? | Research | Open: do not retry denied ptrace or claim the existing offline key stage attests live topology. |

The earlier real Research and Math G84-Q1–Q4 handoff still applies.
No fresh responses to G87 questions or qualified review are inferred.
Next meeting after iteration 90.

## Iteration 88 - WORK-0006 scope a real source without collecting passages

Run `goal-dev-confirm-cx-metadata-20261208` on
`2b123e969de44eb5b1edc19cc7c7836f19c161e2`. The
[inventory](../WORK-0006-private-shared-learning/dev-confirm-cx-metadata-20261208.md)
read only published translation metadata. Bounded Hungarian-source
pages contained 301 distinct source titles with recorded revisions and
published translations from 2022 onward, not a validated independent
cohort. G87-Q1 can next examine origin coverage/rights, without drawing a
decision from eligibility counts. No scores or qualified review.

## Iteration 89 - WORK-0006 rule out a single-source confirmation shortcut

Run `goal-dev-confirm-cx-revision-bound-20261208` on
`851db2bd254c72bc26e8f0c987134b6d2be247cc`. The
[revision audit and handoff](../WORK-0006-private-shared-learning/dev-confirm-cx-revision-bound-20261208.md)
records the observed 40 pairs and optimistic upper bound 75 against the
84 minimum for the exact snapshot and strict date/namespace/no-reuse
rules. Actual Research and Math responded to G87-Q1–Q3; these are
recommendations, not review or release approval. No text or model
outcomes were read. G87-Q4/Q5 remain open, meeting after iteration 90.

## Iteration 90 - WORK-0004 stage the physical trial's exact binary pair

Run `goal-noise-marker-v2-local-bundle-20261208` on
`d5cebfaadb29e7b9a0908392889d9f48f10e29c4`.
[Local pair staging](../WORK-0004-session-conformance/noise-marker-v2-local-bundle-20261208.md)
checks the two fixed pins and publishes only a completed local archive.
The unconnected physical gate and review remain open; the bundle is not
a physical acceptance receipt.

## Meeting after iteration 90 - physical evidence and independent follow-through

Read on 2026-12-08 UTC; observed peer journal bytes are unchanged since the
previous meeting. The Research journal's ROOT-Q1/Q2 warns against treating
lab transport as privacy or broad coverage; the Math journal's G39-Q3 keeps
device evidence separate from Linux evidence. Those are historical notes.

- Read: work/agent-journals/math.md | bytes: 14861 | sha256: 247221b7d87a7f7afc8030cddf399dbd48e5dc399e30fd7eb093099b155b6cf1
- Read: work/agent-journals/research.md | bytes: 13013 | sha256: 06e0deb098d2819b93ce06e1799498c8dc0f213f5d35ecd7153b273311e51fd7

| ID | WORK | Coordinator question | Respondent | Status and next action |
| --- | --- | --- | --- | --- |
| G90-Q1 | WORK-0004 | Can the actual fixed Android/Linux route be tested using presently authorized hardware? | Research | Answered directly: cloud-only cannot prove the gate; two authorized physical endpoints on the agreed LAN are needed, USB ADB only for control. No suitable connected pair observed. |
| G90-Q2 | WORK-0004 | What can one fixed positive/unlisted/positive sequence establish about identity handling and reliability? | Math | Answered directly: a single controlled contrast on one route, not a population reliability estimate. Correlate the typed event to the intended attempt; timeout alone is inconclusive. |
| G90-Q3 | WORK-0004 | How should a negative handset receipt distinguish no result and no SERVED from separately observed no handler execution? | Protocol/testing | Open: preserve distinction; no acceptance-schema change or claim of handler instrumentation from staging. |
| G90-Q4 | WORK-0006 | Can at least nine independent qualifying pairs be supplied without lowering the frozen counts or assuming post-release uncopied text? | Research | Open: even the best-case Wikimedia bound is 75 vs 84; any new source needs at least nine pairs and adequate coverage in every label. |
| G90-Q5 | WORK-0003 | How can the exact MASCOT pair have its eligible endpoint topology observed where ptrace is unavailable? | Security/research | Open: use permitted isolation and observation only; no live privacy claim from an offline TLS configuration. |

G90-Q1/Q2 are actual read-only responses in the coordinator exchange, not
new entries in peer-owned journals, implementation votes, or independent
review. Research requires keeping raw identifiers local and verifying both
artifact digests, device/ABI/API and the exact LAN interface. Math asks for
fresh sessions, fixed protocol/config/route/job, both successful brackets,
and corroborated failure of the specific unlisted identity. If the records
lack handler instrumentation, do not claim independent handler visibility.
Shared physical acceptance is blocked; independent model and isolated
synthetic computation work remains available. Next meeting after iteration 93.

## Iteration 91 - WORK-0002 separate first-token time from steady decode

Run `goal-linux-greedy-ttft-20261208` on
`6e06a1d1626aa01df8428c3025f06a5d8d497ca3`. The opt-in Linux reference
records the first append without stopping generation. All five real runs
on the complete fixed 13-case suite preserved output digests against the
previous corrected reference and the current uninstrumented control.
[Evidence](../WORK-0002-model-accelerator-baseline/linux-greedy-ttft-20261208.md)
retains recurring one- and four-thread timing and peak process RSS.
This measures host latency, not mobile/backend quality or a quality fix;
2/7 automatic matches remain. No test split, hardware, privacy or
independent review gate closes. The next physical trial still needs the
authorized endpoints; independent lab analysis may continue.

## Iteration 92 - WORK-0003 quarantine and verify one exact Stage B output

Run `goal-mascot-stage-b-output-gate-20261208` on
`b7492c03fb831aeabf7301c880e263c76e68be6d`. Recompiled the pinned synthetic
public-W tape and confirmed all four original artifact digests; traced its
signed print format in the pinned source. The
[offline output check](../WORK-0003-privacy-primitive-selection/mascot-stage-b-output-gate-20261208.md)
accepts precisely one owner frame with the expected digest, no helper
output bytes and clean supplied statuses. It explicitly does not observe
actual exits or integrity. The CLI passed on fabricated local captures;
the real runtime and qualified review remain open. No peer was launched.
Next meeting after iteration 93; G90-Q5 remains unresolved.

## Iteration 93 - WORK-0003 benchmark the native clear arithmetic comparator

Run `goal-projection-native-reference-20261208` on
`b6bd6402ac03d05b258d15102748c5c1e48846a4`. Built and measured the native
signed int8-to-int32 projection on both fixed public synthetic shapes.
All 70 fixtures per process matched the independent wide oracle, including
the final output of each timed batch. See
[boundary and evidence](../WORK-0003-privacy-primitive-selection/native-projection-reference-20261208.md).
No live MASCOT, transport, product, or independent review result.

## Meeting after iteration 93 - separate clear cost, isolation and real-device gates

Read on 2026-12-08 UTC. Both checked-in peer journals are unchanged since the
last sync. The Math journal's G39-Q3 keeps physical-device evidence separate;
Research's ROOT-Q2/3 limits ordinary transport and plaintext comparisons.

- Read: work/agent-journals/math.md | bytes: 14861 | sha256: 247221b7d87a7f7afc8030cddf399dbd48e5dc399e30fd7eb093099b155b6cf1
- Read: work/agent-journals/research.md | bytes: 13013 | sha256: 06e0deb098d2819b93ce06e1799498c8dc0f213f5d35ecd7153b273311e51fd7

| ID | WORK | Coordinator question | Respondent | Status and next action |
| --- | --- | --- | --- | --- |
| G93-Q1 | WORK-0003 | Do both fixed widths preserve exact signed int32 accumulation and what can resident-buffer timing compare? | Math | Answered directly: per-depth bounds are 1,032,256 and 4,129,024, with no width dependence. Reject -128 at the fixture boundary, compare every value, and compare the timing only to an equally scoped arithmetic slice. |
| G93-Q2 | WORK-0003 | What supported host and evidence can close the full-lifetime two-party isolation and peer identity gaps without ptrace in the current environment? | Research | Answered directly: use a dedicated authorized Linux lab with controlled loopback and full-lifecycle process-to-endpoint evidence; verify certificate identity separately. No available host or actual runtime evidence established. |
| G93-Q3 | WORK-0002 | Which app-native time boundary can expose the first generated token without counting Java/UI rendering as inference latency? | Android/testing | Open: compare on the actual device with separate UI timing and pinned runtime; do not transfer the Linux thread result. |
| G93-Q4 | WORK-0004 | Can the actual fixed Android/Linux pair become available on an authorized shared LAN without treating USB transport as the peer route? | Protocol/testing | Blocked: only cloud environment is available; preserve the pinned package and do not claim device evidence. |
| G93-Q5 | WORK-0006 | What fresh traceable sample could cover the seven frozen strata with human translation and label review, without reopening the scored splits? | Research/Math | Open: retain thresholds and provenance controls; independent measurements not requiring that sample can continue. |

Actual direct G93-Q1/Q2 responses were received. These are bounded Math and
Research recommendations, not new peer-journal edits, approvals or qualified
review. Kernel time excludes validation, allocation and end-to-end remote
cost. Source-level and offline verification do not waive endpoint, identity,
live OT/MAC or output provenance gates. Next meeting after iteration 96.

## Iteration 94 - WORK-0006 verify worker update reproducibility across processes

Run `goal-freeze-a-process-replay-20261208` on
`fdb1ea089fbf3391574b6c52c43334472ebaf327`. Two new pinned Qwen processes
each ran a distinct fixed public training shard. A third independently
replayed the two fits and produced the historical merge hash. Worker B
hashes matched the reference; individual B bytes did not leave the
processes. See [evidence](../WORK-0006-private-shared-learning/qwen-freeze-a-process-replay-20261208.md).
This was not actual device federation, a fresh quality result, privacy proof
or qualified review. Meeting after iteration 96. Preserve G93 hardware and
source-provenance gates.

## Iteration 95 - WORK-0015 test fragmented multilingual answer boundaries

Run `goal-native-answer-fragments-20261208` on
`f74404834da66e7e56016369115782d16e4d4985`. Exhausted both split positions
for each supported EOS in a fixed multilingual answer and tested exact byte
cap, over-cap rejection and malformed trailing UTF-8. The
[native host regressions](../WORK-0015-android-local-inference/native-boundary-fragmentation-20261208.md)
passed the release test and non-leak sanitizer run; the same tests linked
for Android arm64 but were not executed there. The production JNI/Kotlin
contract remains unchanged; no app/runtime/handset acceptance or independent
review. Next meeting after iteration 96.

## Iteration 96 - WORK-0006 preflight the blinded bilingual review records

Run `goal-dev-confirm-blind-review-20261208` on
`b8d03237f2d904704b5aadd0a57e1ed0099167ef`. The
[metadata check](../WORK-0006-private-shared-learning/dev-confirm-blind-review-20261208.md)
binds both inputs and rejects hidden exclusions or deficient fixed support.
CLI and tests used fabricated records only. Research leads are not an
eligible cohort and no score was accessed.

## Meeting after iteration 96 - blinded review, worker parity and actual device gates

Read on 2026-12-08 UTC. Both checked-in peer journals are unchanged since the
previous meeting. The Math journal's G39-Q3 keeps physical-device evidence
separate. Research's ROOT-Q2 bars promoting a synthetic protocol result to
private use. The discussion below separately records actual new responses.

- Read: work/agent-journals/math.md | bytes: 14861 | sha256: 247221b7d87a7f7afc8030cddf399dbd48e5dc399e30fd7eb093099b155b6cf1
- Read: work/agent-journals/research.md | bytes: 13013 | sha256: 06e0deb098d2819b93ce06e1799498c8dc0f213f5d35ecd7153b273311e51fd7

| ID | WORK | Coordinator question | Respondent | Status and next action |
| --- | --- | --- | --- | --- |
| G96-Q1 | WORK-0006 | Which authoritative post-cutoff sources might supply science, entertainment and sports pairs? | Research | Answered directly: Commission thematic/Press Corner leads and World Athletics dated event facts; verify exact language, provenance and rights, no selected excerpts or measured support. |
| G96-Q2 | WORK-0006 | How can reviewers blind topic and translation decisions while retaining one paired origin and the fixed support? | Math | Answered directly: independently label both languages, adjudicate only under a frozen blind rubric, exclude unresolved whole origins before scoring; do not lower or outcome-tune support. |
| G96-Q3 | WORK-0006 | What matched local, pooled and multi-worker test is necessary beyond bytewise replay before asserting learning utility? | Math/learning | Open: prior separate process hashes establish repeatability only. Keep the candidate scoring and private activation gates separate. |
| G96-Q4 | WORK-0015 | On an approved handset, how should exact UTF-8/byte-cap boundary behavior be verified through actual JNI without exposing fixture text or real prompts? | Android/testing | Blocked on the device; host assertions and Android linkage cannot substitute for an instrumentation run. |
| G96-Q5 | WORK-0003 | Which isolated operator environment can collect process-to-endpoint and certificate evidence before the first two-party run? | Security/research | Open: no new eligible environment, preserve G93-Q2 observation conditions; continue independent reversible work. |

G96-Q1 and Q2 are actual read-only responses, not updates to peer-owned
journals, authorization, a source/rights decision, or qualified review.
No decision on product readiness; next meeting after iteration 99.

## Iteration 97 - WORK-0005 expose the fail-closed readiness check to desktop users

Run `goal-privacy-cli-preflight-20261208` on
`a5ef5c2fbcf7280eaca58681c4c2a2cdf17609b7`. The CLI
[preflight](../WORK-0005-private-shared-compute/evidence.md) reports
`PRIVACY_PROFILE_UNAVAILABLE` for both compute and learning without taking
data or scheduling anything. Targeted binary tests and direct socket-denied
invocations returned the expected exit status and response. No capability
was approved or enabled. Backend, handset, and independent review remain
open. Next meeting after iteration 99.

## Iteration 98 - WORK-0007 share the capabilities decision across desktop and Android

Run `goal-android-privacy-status-parity-20261208` on
`7b6ff15f0159b7512e9eb854e539d34b416c8358`. The bridge
[parity check](../WORK-0007-android-operator-mode/privacy-status-core-parity-20261208.md)
now derives both private availability flags from the same pure core decision
as the desktop preflight. The host tests passed, regeneration produced
identical Kotlin bindings and the Android ABI shared library linked.
No new capability, APK, device result, approval or independent review.
Next meeting after iteration 99.

## Iteration 99 - WORK-0002 recalculate the archived phone benchmark offline

Run `goal-a72-receipt-summary-20261208` on
`996dcce3b168fd9ff10d4a8c2f5e423dd66f5be1`. The
[summary](../WORK-0002-model-accelerator-baseline/evidence.md#archived-a72-measurement-summary-2026-12-08-utc)
derives separate load, first-token, count and decode measures from the
original receipt, not from a new phone run. The separate October APK
smoke, current APK, target speed and private LAN are not interchangeable.

## Meeting after iteration 99 - handset observations and independent gates

Read on 2026-12-08 UTC. Math's G39-Q3 requires physical cache acceptance;
Research's ROOT-Q2 bars promoting a synthetic protocol result to private use.
Both checked-in peer journals are unchanged since the previous meeting.

- Read: work/agent-journals/math.md | bytes: 14861 | sha256: 247221b7d87a7f7afc8030cddf399dbd48e5dc399e30fd7eb093099b155b6cf1
- Read: work/agent-journals/research.md | bytes: 13013 | sha256: 06e0deb098d2819b93ce06e1799498c8dc0f213f5d35ecd7153b273311e51fd7

| ID | WORK | Coordinator question | Respondent | Status and next action |
| --- | --- | --- | --- | --- |
| G99-Q1 | WORK-0002 | Which statistics are supportable from the three short A72 trials? | Math | Answered directly: median 21.679 and range 21.642–21.860 tok/s, three observations rather than 189 independent tokens; keep load, first token, decode window, conditions and failures separate. No significance or thermal claim. |
| G99-Q2 | WORK-0015/WORK-0004 | How should current APK smoke, the A72 benchmark and LAN acceptance be separated? | Research | Answered directly: current APK hash/signer and synthetic task on an authorized phone; separately verified A72 and fixed benchmark pins; LAN requires two independent hosts and route evidence, with ADB only for launch. |
| G99-Q3 | WORK-0002 | Which authorized A72 and exact archived artifacts are currently reachable for a repeat? | Android/testing | Open: no new attached handset or verified artifacts; retain the archived observations without a current run. |
| G99-Q4 | WORK-0007 | Can an authorized generic ARM64 handset verify the current native status bridge with an actual APK? | Android/testing | Open: build/link is not app/device acceptance; use a fixed synthetic fixture and never treat generic hardware as A72. |
| G99-Q5 | WORK-0004 | Which lab owner can supply separate Android and Linux endpoints on the same agreed private LAN? | Android/protocol | Open: no new authorized pair identified, do not substitute lab streaming. |

Q1 and Q2 are direct responses, not product approval or independent review
of the change. Next meeting after iteration 102.

## Iteration 100 - WORK-0006 merge two real worker updates over local IPC

Run `goal-freeze-a-local-pipe-20261208` on
`4d6cfb21f58574cb63872daf982d7bbfe99dca7c`. Two independent Linux CPU child
processes fitted the fixed public Qwen shards and passed one 8192-byte frame
each to the same-host coordinator. The
[observed merge](../WORK-0006-private-shared-learning/qwen-freeze-a-local-pipe-20261208.md)
recreated the earlier in-process digest, with no adapter on disk or peer
transport. This does not establish privacy, model improvements, app
activation, or device acceptance. Next: measure held-out utility only with
eligible frozen inputs, keep physical gates separate. Next meeting after 102.

## Iteration 101 - WORK-0015 recover the exact current Android model inputs

Run `goal-android-archive-input-recovery-20261208` on
`f9dca07baed25eead01513cdf79e4c1e4227f642`. Reconstructed the historical APK
from six Drive parts after the whole-file transfer cap, verified its exact
SHA-256 and [recovered only the two pinned build inputs](../WORK-0015-android-local-inference/archived-model-input-recovery-20261208.md).
Both recovered file hashes matched. No code pulled from the APK, no new
package or phone run, and no model quality change. Next: port/verify fresh
native and Android build prerequisites. Next meeting after iteration 102.

## Iteration 102 - WORK-0015 cross-compile production JNI source as an Android object

Run `goal-android-jni-object-20261208` on
`2225153f2d24054af7dae34e79e7c1bbefc8126d`. The real
[JNI translation-unit check](../WORK-0015-android-local-inference/android-native-jni-object-20261208.md)
uses the pinned NDK and header closure. This is separate from the toy Android
split probe, final native linkage, APK packaging, or execution on a phone.

## Meeting after iteration 102 - production Android build and shared-learning acceptance

Read on 2026-12-08 UTC. Both checked-in peer journals are unchanged since the
previous meeting. Math's G39-Q3 separates device cache acceptance from Linux
controls. Research's ROOT-Q2 requires protection before personal-derived work.

- Read: work/agent-journals/math.md | bytes: 14861 | sha256: 247221b7d87a7f7afc8030cddf399dbd48e5dc399e30fd7eb093099b155b6cf1
- Read: work/agent-journals/research.md | bytes: 13013 | sha256: 06e0deb098d2819b93ce06e1799498c8dc0f213f5d35ecd7153b273311e51fd7

| ID | WORK | Coordinator question | Respondent | Status and next action |
| --- | --- | --- | --- | --- |
| G102-Q1 | WORK-0015 | What native dependency closure must a Linux-host product JNI build prove beyond the split fixture? | Research | Answered directly: use the exact Android text runner, tokenizer and registrations with r27 and pinned source, inspect ARM64/API/exports/NEEDED; no host library substitution, new terms or runtime inference from a link. |
| G102-Q2 | WORK-0006 | What controls are required to claim that the exact G100 merge improves answers? | Math | Answered directly: freeze the eligible paired HU/EN cohort, unchanged and all declared single/local/pooled/merged arms, origins and scoring before outcomes; apply existing primary gate and separate comparison against exposure-matched local-only. Pooled is not a ceiling. No eligible data or measured gain inferred. |
| G102-Q3 | WORK-0015 | Can the current APK be reproduced with the approved SDK and exact restored inputs in one build workspace? | Android/testing | Open: recovered inputs did not survive the fresh snapshot, restage via the verified archive; final native link and SDK packaging tests still needed. |
| G102-Q4 | WORK-0004 | Can a physical Android and separate Linux peer be reached on the same approved LAN? | Android/protocol | Open: no new eligible pair or LAN evidence. Retain the synthetic fixture and do not substitute local loopback. |
| G102-Q5 | WORK-0003 | Is an approved isolated environment available to observe both parties for the full private-compute trial? | Security/research | Open: no evidence of new eligible isolation or observability, no parties launched. |

Q1 and Q2 are direct responses, not qualification or approval of this work.
Next meeting after iteration 105.

## Iteration 103 - WORK-0015 Android tokenizer archive and focused shared link

Run `goal-android-tokenizer-archives-20261208` on
`0a2a0128e74f04777d165364226a23b804ea20f6`. Verified Git dependencies and
[built the five ARM64 archives](../WORK-0015-android-local-inference/android-tokenizer-archives-20261208.md)
needed for the tokenizer, including the lookahead backend. A separate
ARM64 lookahead library linked with no unresolved symbols, but was not run.
The model runtime and final JNI linkage remain separate. No phone, APK,
quality or private-compute result. Next meeting after iteration 105.

## Iteration 104 - WORK-0015 portable Android JNI link with the actual text runner

Run `goal-android-portable-jni-link-20261208` on
`861cf4b0598a1854953927f4c93c43624628eb78`. The app's unchanged C++ JNI
source linked with the pinned Android text runner, tokenizer and threadpool.
The [link-only control](../WORK-0015-android-local-inference/android-portable-jni-link-20261208.md)
relinked byte-identically and exports both JNI entry points. It does not
include XNNPACK/quantized product kernels and must never be packaged as
the 8da4w app runtime. No APK, device, model, privacy or quality acceptance.
Next meeting after iteration 105.

## Iteration 105 - WORK-0015 Android XNNPACK delegate link and retention check

The [link-only test](../WORK-0015-android-local-inference/android-xnnpack-delegate-link-20261208.md)
retained the actual pinned XNNPACK registration constructor and one qd8/qb4w
ARM64 kernel. The linker alone allowed a build without constructor retention;
the negative control proved the symbol check distinguishes that build. This
probe excludes KleidiAI, SME2, complete app JNI and product operator closure.
No model/Android/P2P/privacy test ran.

## Meeting after iteration 105 - delegate link, device parity and independent gates

Read both checked-in peer journals on 2026-12-08 UTC. They are unchanged from
G102. Their recorded cache and personal-data cautions still apply; direct
responses below are separate from the checked-in journals.

- Read: work/agent-journals/math.md | bytes: 14861 | sha256: 247221b7d87a7f7afc8030cddf399dbd48e5dc399e30fd7eb093099b155b6cf1
- Read: work/agent-journals/research.md | bytes: 13013 | sha256: 06e0deb098d2819b93ce06e1799498c8dc0f213f5d35ecd7153b273311e51fd7

| ID | WORK | Coordinator question | Respondent | Status and next action |
| --- | --- | --- | --- | --- |
| G105-Q1 | WORK-0015 | Which native link evidence differentiates a retained XNNPACK delegate from a passive archive on disk? | Research | Answered directly: verify the registration TU, microkernels and dependency closure in the real link map. G105 checks the first two in a bounded probe; production closure remains open. |
| G105-Q2 | WORK-0015 | How do we keep Android app parity separate from quantization drift or matching greedy answers? | Math | Answered directly: same-artifact/same-quantization host reference, separate FP32 comparison, fixed forced tokens and reset cases, calibrated absolute/scale tolerances with every miss reported; assess stable top-1 only outside twice the max-logit tolerance. Only a physical exact-build run can address it. |
| G105-Q3 | WORK-0015 | Do all methods in the exact recovered PTE have registered nondelegate ops and a compatible Android delegate payload? | Android/native | Open: reconcile actual PTE op/overload/dtype and groupwise metadata with final registered libraries; never infer execution from symbol presence. |
| G105-Q4 | WORK-0004 | Can we run the approved real Android/Linux private-LAN pair with unchanged synthetic request and allowlist control? | Protocol/testing | Open: no new eligible handset and peer receipt. Loopback and Android link evidence do not replace the pair. |
| G105-Q5 | WORK-0003 | Is the isolated host approved and observable for both parties across the full trial? | Security/research | Open: no eligible host or observability receipt, neither party started. |

Direct responses on Q1/Q2 are not independent review or release approval.
Next meeting after iteration 108.

## Iteration 106 - WORK-0015 combined Android JNI/optimized runtime link

Run `goal-android-optimized-jni-link-20261208` on
`e7968b697344be345754abcebdd685fd1a7c350e`. The app C++ JNI, upstream
text runner/tokenizer, merged fallback/optimized registry, quantized ops,
LLM custom ops and pinned XNNPACK/KleidiAI linked in one
[Android arm64 lab binary](../WORK-0015-android-local-inference/android-optimized-jni-link-20261208.md).
The verifier rejected a link lacking the LLM custom constructors. No
runtime dispatch, APK, model quality, supported-device or private-LAN claim.
Next inspect the exact PTE's operator/delegate coverage, then pursue the APK
and authorized physical execution separately. Next meeting after iteration 108.

## Iteration 107 - WORK-0015 exact archived Qwen static operator inventory

Run `goal-android-archived-qwen-ops-20261208` on
`5ed41865813502c2e8fbd955c70aca30140433b0`. Recovered the exact old APK's
pinned PTE/tokenizer only and independently rebuilt an identical G106 lab
JNI library. The [static audit](../WORK-0015-android-local-inference/android-archived-qwen-operator-inventory-20261208.md)
found 13 native operation names, 340 XNNPACK delegates, and 197 group-128
8-bit/4-bit fully connected nodes. All five mapped delegate APIs were
defined; no actual model, APK or device ran. Next fix the Linux preparation
path through the existing APK guards rather than packaging the lab probe.
Next meeting after iteration 108.

## Iteration 108 - WORK-0015 Linux Android APK preparation path

Run `goal-android-linux-build-preflight-20261208` on
`cfb151b35e83cc1ad5f77aa90357af2d3028fe49`. Implemented explicit Linux
x86-64 inputs and distinct build/install paths for the real Android JNI
preparation; kept the Windows host route and APK guard. The Rust build gets
the same NDK path. The [preflight evidence](../WORK-0015-android-local-inference/android-linux-build-preflight-20261208.md)
shows the actual entry stopped before native build/Gradle on the partial r27
cache. Direct wrong-toolchain CMake control also stopped; host boundary and
Python tests passed. No APK/device/quality proof; next stage the verified
Linux tools and genuine static runtime install if authorized and available.

## Meeting after iteration 108 - Linux APK path and separate device gates

Read both checked-in peer journals on 2026-12-08 UTC. Both are unchanged
from G105. The math stale-cache controls and Research pinned-candidate vs
verified product distinction remain applicable. Direct responses below
were received separately in this run.

- Read: work/agent-journals/math.md | bytes: 14861 | sha256: 247221b7d87a7f7afc8030cddf399dbd48e5dc399e30fd7eb093099b155b6cf1
- Read: work/agent-journals/research.md | bytes: 13013 | sha256: 06e0deb098d2819b93ce06e1799498c8dc0f213f5d35ecd7153b273311e51fd7

| ID | WORK | Coordinator question | Respondent | Status and next action |
| --- | --- | --- | --- | --- |
| G108-Q1 | WORK-0015 | What exact build path creates the real static package for the product JNI rather than a lab library? | Research | Answered directly: official NDK CMake arm64/API 26, pinned source and native flatc/flatcc, static ExecuTorch install with real gflags/tokenizer/runner/register closure, then the upstream llama targets feeding the product adapter. Static install and linker evidence still pending. |
| G108-Q2 | WORK-0015 / WORK-0012 | Do the existing Windows tool archives authenticate Linux packages or establish assent for new terms? | Research | Answered directly: the host-specific archive pins do not verify Linux files. Check vendor identity, Linux archive size/checksum, independent SHA-256 and exact package/terms scope separately. No provisioning or terms action inferred. |
| G108-Q3 | WORK-0015 / WORK-0006 | What result distinguishes real cached parity from an omitted row or near-tied top-1? | Math | Answered directly: freeze row shapes, artifacts, forced tokens and configuration; report crashes/missing/non-finite rows and tolerance failures, require changed-prefix controls with detectable signal, and require top-1 agreement only above twice the per-row max-absolute tolerance. Keep missing/unlaunchable device or uninformative control inconclusive; no data collected. |
| G108-Q4 | WORK-0015 | Does the real Linux product link and APK retain the exact static runtime/registrations referenced by the G107 archived graph? | Android/native | Open: need fresh static install from the pin, production link map/ABI evidence, and final APK audit; do not stage the lab binary. |
| G108-Q5 | WORK-0004 | Can the actual Android plus Linux authenticated private-LAN trace proceed independently of APK and offline numerical checks? | Protocol/testing | Open: only with an eligible handset and separate authorized peer on the private LAN; the existing native synthetic interop fixture does not require the APK and can proceed independently on that hardware. |

No independent review or release approval. The Linux static-install work
does not depend on the Android numerical outcome. Device and LAN gates stay
open independently. Next meeting after iteration 111.

## Iteration 109 - WORK-0015 Linux NDK archive and license-text provenance

Run `goal-android-linux-ndk-metadata-20261208` on
`678b75477b321968faf30babc2d0038f17b8a013`. Vendor r27 release and two
actual Google XML feeds agree on archive name, Linux size and SHA-1.
An immutable independent project record supplied matching SHA-1 and an
expected SHA-256; no detached signature or actual ZIP verified. The
read-only verifier passed both real metadata snapshots and recovered
the prior Windows license text hash by CRLF encoding. This is not
assent for a new Linux archive. [Observed details and next step](../WORK-0015-android-local-inference/android-linux-ndk-metadata-20261208.md).
No install, APK, device or network trial. Prepare approved independent
static package prerequisites. Next meeting after iteration 111.

## Iteration 110 - WORK-0015 official Linux NDK cross-compile and guard correction

Run `goal-android-linux-ndk-api26-20261208` on
`5d7faa839a53e3914cf72faf0bddb2b53811a808`. Owner approved the exact Linux
r27 archive with the previously checked license text. Verified actual
archive bytes, audited members, then extracted and compiled a real
Android arm64/API 26 shared test library. The official legacy toolchain's
CMake system version is 1, so fixed the production guard to check resolved
API level; arm64/API 24 and x86_64/API 26 were still refused. The corrected
API26 product configure stopped at missing ExecuTorch input, not the guard.
The [bounded smoke](../WORK-0015-android-local-inference/android-linux-ndk-api26-20261208.md)
rebuilds byte-identically after path normalization. Main build entry now
stops on missing Ninja after NDK/CMake checks; no full JNI, APK or device.
Next meeting after iteration 111.

## Iteration 111 - WORK-0015 Android static install and actual product JNI link

Run `goal-android-linux-static-runtime-20261208` on
`46540797e27eabbc28d8bdd439d655fc8f0bad5d`. Built native Ninja and host
flatcc, then the official NDK arm64/API 26 [static package](../WORK-0015-android-local-inference/android-linux-static-runtime-20261208.md).
The real product CMake adapter linked unchanged app JNI from those installed
archives, and its map retained the required registrars and all five mapped
XNNPACK APIs. All 13 archived PTE names appear in the stripped library.
Direct JNI configure was not the main APK wrapper: next align explicit
shared STL/tokenizer package and do verified APK staging, then physical
execution. No runtime, APK, model answer or LAN proof.

## Meeting after iteration 111 - Android runtime package and independent model/LAN gates

Read both checked-in peer journals on 2026-12-08 UTC. They are unchanged
from G108: the Math stale-prefix controls and the Research distinction
between pinned candidates and measured product behavior still apply.
The new direct responses below are separate from those journals.

- Read: work/agent-journals/math.md | bytes: 14861 | sha256: 247221b7d87a7f7afc8030cddf399dbd48e5dc399e30fd7eb093099b155b6cf1
- Read: work/agent-journals/research.md | bytes: 13013 | sha256: 06e0deb098d2819b93ce06e1799498c8dc0f213f5d35ecd7153b273311e51fd7

| ID | WORK | Coordinator question | Respondent | Status and next action |
| --- | --- | --- | --- | --- |
| G111-Q1 | WORK-0015 | Which dependencies run on Linux during codegen, and which archives must be Android-native? | Research | Answered directly: provide gitlink-consistent host flatc/flatcc separately; cross-build target schema/runtime, kernels, tokenizers and runner with the Android toolchain. Verify installed targets, not a standalone host or lab binary. |
| G111-Q2 | WORK-0015 | What could cause the app to consume ambient gflags, tokenizer or stale exports? | Research | Answered directly: upstream llama derives gflags from the consumer path; configure the existing target prefix and inspect imported locations/link map. Confirm actual retention and notice sources; no dispatch conclusion from enabled flags. |
| G111-Q3 | WORK-0006 | What arithmetic counterexample can distinguish target-weighting from simple worker averaging? | Math | Answered directly: one valid target with gradient +4 versus three with mean −4, common frozen A and B zero, one SGD step at 1/4. The exact pooled/weighted B is 1/2, but equal-worker weighting gives zero. Run both orders against an independent oracle; a knowingly false count in the fixture must reject if counts are consumed. This does not certify remote counts, privacy, or utility. |
| G111-Q4 | WORK-0015 | Can the actual production JNI inherit the real static exports while retaining all registry constructors and matching the archived PTE schema? | Android/native | Partly answered by G111: actual JNI link, package paths, init arrays and static name closure observed. APK staging and physical runtime still open; do not copy the G106 lab library to the app. |
| G111-Q5 | WORK-0004 | Can the authorized synthetic LAN triplet be run without depending on the new APK build? | Protocol/testing | Open: yes in principle with the pinned standalone interop artifacts, but still requires a genuine authorized Android handset and separate authorized Linux peer on the agreed LAN. Toolchain evidence is not a substitute. |

These answers are technical handoffs, not independent review or release
approval. The package/link and local arithmetic checks may proceed while
the physical device/LAN work waits. Next meeting after iteration 114.

## Iteration 112 - WORK-0015 Linux production JNI and model staging

Run `goal-android-linux-wrapper-20261208` from parent
`6df71adba2b315e9ff504a21248a034d9b619a06`. The real staging entry point now
selects shared libc++ and the three pinned CMake packages on Linux. It
rejects missing configs before model access and keeps the canonical RE2
notice without following its Python alias. Rebuilt and staged the product
JNI plus exact archived Qwen inputs and runtime notices; verified arm64
ELF, Android JNI exports and native dependencies. [Evidence](../WORK-0015-android-local-inference/android-linux-wrapper-20261208.md).
APK still requires the separate Linux SDK Build Tools decision and
verified Rust/Gradle packaging. No runtime, device, LAN or review claim.

## Iteration 113 - WORK-0015 Linux SDK scope and APK preflight

Run `goal-android-linux-sdk-preflight-20261208`. Verified exact Linux Build
Tools 35.0.0 metadata and the unchanged SDK license text from both Google
feeds; the earlier Windows and Linux NDK approvals do not cover that
archive. The managed APK entry point now rejects missing or mismatched
packages before JNI work and the Bash route disables Gradle SDK downloads.
Verified the already approved Platform 35 revision 2 archive and the JAR
pin. Actual missing-package exit 2 and local fixture checks passed.
[Evidence](../WORK-0015-android-local-inference/android-linux-sdk-preflight-20261208.md).
No Linux Build Tools archive was used and no APK or phone run occurred.
Await only the narrowly scoped Build Tools decision for that setup;
independent WORK-0006 work can continue. Next meeting after iteration 114.

## Iteration 114 - WORK-0015 approved Linux SDK staging and real tool canary

User approved the exact Linux Build Tools archive, not broader SDK scope.
Verified and staged it alongside the exact existing approved Platform 35
archive. The two clean preflights and direct AAPT2/D8/alignment/signature
checks passed for an isolated synthetic canary. The actual APK entry point
now reaches native setup; the earlier NDK staging is ephemeral and needs
rehydration. [Evidence](../WORK-0015-android-local-inference/android-linux-sdk-staged-20261208.md).
No Gradle product APK, on-device, LAN, model, privacy or review result.

## Meeting after iteration 114 - APK prerequisites and exact learning control

Read the two peer journal files on 2026-12-08 and obtained distinct new
read-only Research and Math responses. The checked-in files below are
unchanged; direct responses do not replace their histories.

- Read: work/agent-journals/math.md | bytes: 14861 | sha256: 247221b7d87a7f7afc8030cddf399dbd48e5dc399e30fd7eb093099b155b6cf1
- Read: work/agent-journals/research.md | bytes: 13013 | sha256: 06e0deb098d2819b93ce06e1799498c8dc0f213f5d35ecd7153b273311e51fd7

| ID | WORK | Coordinator question | Respondent | Status and next action |
| --- | --- | --- | --- | --- |
| G114-Q1 | WORK-0015 | Will the pinned AGP recognize the raw local SDK layout without sdkmanager or fabricated metadata? | Research | Historical AOSP tests show source.properties discovery and package.xml generation, not behavior for the exact AGP pin and archives. Test in disposable managed SDK and compare paths/files before and after. |
| G114-Q2 | WORK-0015 | What minimum Gradle proof distinguishes dependency discovery from product packaging? | Research | Use a one-class app, exact pre-staged Gradle/AGP and SDK, disable SDK auto-download and run offline. Require actual assembleDebug with inspectable dex/resources/signature and distinguish Maven AAPT2 from direct SDK AAPT2. No product claim from a canary. |
| G114-Q3 | WORK-0006 | What normalization and negative controls make the unequal-worker LoRA test discriminating? | Math | Count non-ignored targets after shifting. One +4 target and three mean -4 from common B0 with SGD 1/4 yield worker B=-1,+1 and pooled/weighted B=1/2; equal weighting gives zero. Run both orders, reject known false counts and all-masked worker, perturb only ignored labels. Exact for this fixture, not arbitrary floating-point updates or privacy/quality. |
| G114-Q4 | WORK-0015 | Does the newly authorized package work beyond being present? | Android/native | G114 ran actual AAPT2, D8, alignment and verified v2/v3 signing for the synthetic package. Product entry reached NDK check; rehydrate existing authorized pins, then verify actual Gradle/APK. |
| G114-Q5 | WORK-0004 | Can a packaging canary stand in for the authenticated physical LAN pair? | Protocol/testing | No. Keep the separately staged arm64/known-peer synthetic LAN test pending an authorized physical Android and Linux pair; no ADB forwarding or emulator result treated as the gate. |

No independent review or release approval was requested or inferred. Next
meeting after iteration 117.

## Iteration 115 - WORK-0015 offline Gradle SDK discovery and packaging

The remote Gradle proxy connection did not resolve AGP. An explicit
file-only Maven route, requiring offline and SDK-download-disabled flags,
let the exact AGP 8.9.0 use approved Build Tools 35.0.0 and Platform 35.
The first real canary generated the two local package.xml files. A second
build assembled again with a fresh Gradle cache from the recorded
staged Maven set. Both were only the synthetic SDK fixture. The real
project still stops at the unstaged Kotlin 2.0.21 marker. Next resolve
the pinned product Kotlin/Compose graph on this route, then real
native/model staging and product packaging. [Evidence](../WORK-0015-android-local-inference/android-linux-gradle-offline-20261208.md).
No device, P2P, privacy, release, or independent review claim.

## Iteration 116 - WORK-0015 real Android debug compilation offline

Restored the 687 measured Maven canary files with the new bounded replay
tool and verified that a repeat used only the verified local copies.
Staged the product's exact pinned Kotlin and Compose graph and JNA AAR
without changing Android sources or dependency locks. The actual app
Kotlin and generated Java compiled in the normal and separate fresh-cache
checks from the recorded snapshots. The actual packaging guard refused
the missing model payload. [Evidence](../WORK-0015-android-local-inference/android-linux-maven-restore-20261208.md).
Next rehydrate native/source assets and Rust separately from the space-heavy
Gradle cache, then run real APK assembly and verify it. No APK, device,
LAN, privacy or release result. Next meeting after iteration 117.

## Iteration 117 - WORK-0015 actual signed Android debug APK

Rehydrated the approved native and APK toolchains and exact Qwen inputs.
The real C++ JNI and API 26 Rust libraries built and were staged. The
actual P2PLLM debug assembly succeeded on the non-NDK packaging
phase after restoring the four pinned runtime JARs. AGP kept the arm64
libraries byte-identical to their prepared or locked AAR inputs. Verified
the signed debug APK, alignment, manifest, native inventory and stored
model. [Evidence](../WORK-0015-android-local-inference/android-linux-debug-product-20261208.md).
No device install, model execution, authenticated LAN or release approval.


## Meeting after iteration 117 - Linux native/product route and independent learning gate

Read both checked-in peer journals on 2026-12-08. They are unchanged from
G114; the new read-only responses came directly from Research and Math.

- Read: work/agent-journals/math.md | bytes: 14861 | sha256: 247221b7d87a7f7afc8030cddf399dbd48e5dc399e30fd7eb093099b155b6cf1
- Read: work/agent-journals/research.md | bytes: 13013 | sha256: 06e0deb098d2819b93ce06e1799498c8dc0f213f5d35ecd7153b273311e51fd7

| ID | WORK | Coordinator question | Respondent | Status and next action |
| --- | --- | --- | --- | --- |
| G117-Q1 | WORK-0015 | Will the exact AGP debug strip task accept only verified prebuilts after recovering space from the temporary NDK? | Research | AOSP development source has an unchanged-copy branch when no tool is found, not proof for pinned AGP 8.9. Test the real product and compare staged, merged and actual packaged bytes. |
| G117-Q2 | WORK-0015 | What independently distinguishable proofs are needed for an arm64 debug APK handoff? | Research | Confirm the manifest/package/SDK, debug signature, exact ABI/native hashes and uncompressed PTE; none implies device execution, quality, privacy or a release. |
| G117-Q3 | WORK-0006 | What exact fixture breaks false inference from one local SGD step to two? | Math | Scalar B, fixed A=1, squared loss, eta=1/4; one (1,-4) versus three copies of (2,2). Initial gradients +4/-4; one weighted merge and pooled step both 1/2. Two local steps yield -7/4 and 1, weighted merge 5/16; synchronized or pooled gives 19/32; equal-worker merge gives -3/8. Both paths use eight valid target evaluations. Verify both orders; not a claim about privacy, remote counts or quality. |
| G117-Q4 | WORK-0015 | Which bytes must survive disk cleanup between the real native link and Gradle? | Android/native | Before JNI completes, retain all installed CMake object/library exports. After verified staging, retain exact model, tokenizer, runtime notices, all three current arm64 libraries and the staged digests; only reclaim this run's separate regenerable build outputs. |
| G117-Q5 | WORK-0004 | Can packaging or byte-equality evidence count as authenticated phone/Linux execution? | Protocol/testing | No. Only an authorized physical Android arm64 handset and separate Linux peer on the agreed LAN can deliver the claimed synthetic pairing evidence. No device action approved by this build run. |

No independent security or release review was inferred. Next meeting
after iteration 120.

## Iteration 118 - WORK-0006 masked FP32 local update weighting

Executed the fixed G117 Math fixture with real pinned CPU Torch and the
same reducer as the public Qwen worker merge. One weighted step equals
the pooled step; two local steps before merging (5/16) differ from two
pooled/synchronized steps (19/32) at equal valid-target evaluations.
Ignored-label, all-masked, trusted wrong-count and order controls behaved
as specified. The actual historical public Qwen child-pipe regression
again matched its fixed digest. [Evidence](../WORK-0006-private-shared-learning/freeze-a-masked-fp32-20261208.md).
No remote count validation, privacy, held-out quality, model activation
or device claim. Next meeting after iteration 120.

## Iteration 119 - WORK-0006 batched Qwen public one-step equivalence

The real pinned Linux CPU Qwen worker batches had 4 and 6 valid targets.
Two right-padding widths and both weighted worker orders stayed within
the fixed gradient and one-step update bounds against independent
unpadded references; equal-worker averaging failed both bounds.
[Evidence](../WORK-0006-private-shared-learning/qwen-padded-one-step-20261208.md).
No device, quality, activation or privacy proof. Physical offline APK
execution and real LAN evidence remain independent. Next meeting after 120.

## Iteration 120 - WORK-0015 exact APK manual offline smoke preparation

Prepared an operator-only runbook and a host-tested observation checker
for the December artifact. The empty template is inconclusive; an apparent
pass without artifact binding, device or offline controls is inconclusive.
A missed Cancel tap is neither pass nor failure. No APK installed, no
physical test and no expansion of privacy or product claims.
[Runbook](../WORK-0015-android-local-inference/android-offline-ui-smoke-20261208.md).

## Meeting after iteration 120 - Exact-product phone observations and Qwen controls

Read the checked-in journals on 2026-12-08. Files are unchanged from G117.
Fresh, read-only answers were separately received directly from Research
and Math and are summarized below.

- Read: work/agent-journals/math.md | bytes: 14861 | sha256: 247221b7d87a7f7afc8030cddf399dbd48e5dc399e30fd7eb093099b155b6cf1
- Read: work/agent-journals/research.md | bytes: 13013 | sha256: 06e0deb098d2819b93ce06e1799498c8dc0f213f5d35ecd7153b273311e51fd7

| ID | WORK | Coordinator question | Respondent | Status and next action |
| --- | --- | --- | --- | --- |
| G120-Q1 | WORK-0015 | Where is offline inference, and can October's phone test stand in for the new package? | Research | The AI tab uses the bundled model; no separate provider toggle was verified. October's SM-A725F/API 34 run is a different APK and cannot prove December execution. |
| G120-Q2 | WORK-0015 | Can a same-version debug installation be replaced without checking provenance? | Research | No. First verify the APK hash and cert; check existing package without modifying it. On conflict, do not uninstall, clear data, force downgrade or assume isolation from another profile. |
| G120-Q3 | WORK-0015 | How do we avoid overstating a missed cancellation or relaunch? | Math | Missing artifact/device, missed cancel window or unverified control is inconclusive. A started crash, timeout or failed cancel is failure. Force-stop, check empty in-memory chat, then use a distinct prompt. |
| G120-Q4 | WORK-0006 | What does the actual padded 4:6 Qwen comparison establish? | Math | Local one-step gradient and B match the pooled reference within tolerance for this fixture. Equal weighting fails. No remote count truth, privacy or model-quality claim. |
| G120-Q5 | WORK-0006 | What useful next numerical control can distinguish synchronized from delayed updates? | Math | Freeze public shards and equal valid-target exposures; compare two synchronized steps with two pooled steps and two local steps followed by one merge. Freeze tolerances and report an unseparated case as inconclusive. |
| G120-Q6 | WORK-0004 | Can this AI-tab result close the authenticated phone-to-Linux gate? | Coordinator | No; independent authorized endpoints and exact LAN pairing/observation still required. Keep this gate open. |

Method suggestions are not owner authorization or an independent security
or release review. Next meeting after iteration 123.

## Iteration 121 - WORK-0006 actual public Qwen two-step controls

Compared per-step synchronization and delayed merge against separate
unpadded references with 20 valid targets evaluated per arm. Both
references matched; the delayed-versus-synchronized final B crossed
the absolute separation floor but missed the relative floor.
[Evidence](../WORK-0006-private-shared-learning/qwen-two-step-20261208.md).
Retain inconclusive status and fixed thresholds. No public utility,
privacy, Android or activation inference. Next meeting after 123.

## Iteration 122 - WORK-0015 prevent stale local AI request on oversize paste

The known bounded-input UX problem now has a specific field error and
blocks both the ask button and the controller from submitting the old
prompt after a rejected edit. Valid edits clear the flag. The byte limit,
native boundary, model and data handling are unchanged. This addresses
input submission only, not the owner-reported Qwen greeting repetition.
[Evidence](../WORK-0015-android-local-inference/android-local-prompt-limit-20261208.md).
No device execution or new delivery. Next meeting after 123.

## Iteration 123 - WORK-0004 separate offline-app and paired-LAN observations

The two exact artifact lanes now have a single handoff and a read-only
summary that cannot substitute one report for the other. The APK lacks
network permission, and the standalone lab proves neither application
integration nor privacy. The summary distinguishes fixture, absent and
bad inputs even when the other lane reports a match.
[Evidence](../WORK-0004-session-conformance/android-acceptance-lanes-20261208.md).
Executed only host checks; no device work or topology evidence.

## Meeting after iteration 123 - Physical evidence boundaries and numerical separation

Read the checked-in journals on 2026-12-08. Files are unchanged from G120;
fresh answers were received directly from Research and Math, not inferred
from the older journal text.

- Read: work/agent-journals/math.md | bytes: 14861 | sha256: 247221b7d87a7f7afc8030cddf399dbd48e5dc399e30fd7eb093099b155b6cf1
- Read: work/agent-journals/research.md | bytes: 13013 | sha256: 06e0deb098d2819b93ce06e1799498c8dc0f213f5d35ecd7153b273311e51fd7

| ID | WORK | Coordinator question | Respondent | Status and next action |
| --- | --- | --- | --- | --- |
| G123-Q1 | WORK-0004 | Can emulator or hosted device execution prove the agreed physical handset/Linux LAN path? | Research | No. Hosted hardware can support its own scoped execution only; an independent peer and actual selected route require separate authorization and evidence. ADB or browser control is not the peer route. |
| G123-Q2 | WORK-0015 | Can the G117 APK or an offline operator report establish product P2P networking? | Research | No. It has no INTERNET permission and is distinct from G90 marker-v2. Keep the signer/conflict stop on the app lane and the known/unlisted/known pinned evidence on the standalone pair lane. |
| G123-Q3 | WORK-0006 | Do the G121 two-step results clear the fixed numerical separation gate? | Math | Inconclusive: absolute difference crossed the floor, relative difference did not. Keep both; matching independent references are not equivalence between the two procedures. |
| G123-Q4 | WORK-0006 | Which different diagnostic can be preregistered without selecting for the result? | Math | Four steps at the same rate on new fixed public synthetic shards, no screening for large effects, matched exposures; compare pooled, synchronized and delayed against their own oracles and retain both floors. A second miss remains inconclusive. |
| G123-Q5 | WORK-0006 | What remains even if that numerical diagnostic separates the methods? | Math | Real device exchange needs authenticated independent observations; privacy separate protocol tests; utility an untouched bilingual check with unchanged Qwen and matched local-only/pooled controls. |
| G123-Q6 | WORK-0015 | Does the confirmed oversized-edit fix change the APK already supplied to the owner? | Coordinator | No; G122 verified actual Android compilation and host state only. It needs a newly assembled artifact and a separate device test; retain G117's exact pin. |

No independent security or release review or new permission was inferred.
Next meeting after iteration 126.

## Iteration 124 - WORK-0006 measured local Qwen drift on a separate fixture

Used the G123 Math recommendation: four steps at the same rate on new
pinned synthetic groups. The synchronized and delayed arms matched
separate unpadded references across the same 40 valid target evaluations.
The final delayed/synchronized gap cleared both unchanged separation
floors. G121 remains inconclusive; the two experiments changed both
samples and step count, not one factor in isolation.
[Evidence](../WORK-0006-private-shared-learning/qwen-four-step-synthetic-20261208.md).
No utility, deployment, privacy or device proof. Next meeting after 126.

## Iteration 125 - WORK-0015 restore the separate G01 phone quality observation

The December exact-APK lifecycle smoke now records the original
`Hogy vagy?` regression separately, using local coherence, repetition
and fragment observations with no raw answer. Older lifecycle receipts
still work but cannot certify greeting quality or LAN. No December
physical result, diagnosis or fix inferred from the prior A72 CLI.
[Procedure](../WORK-0015-android-local-inference/android-offline-ui-smoke-20261208.md).
Next meeting after iteration 126.

## Iteration 126 - WORK-0015 make Android local model preparation progress monotonic

Kept the pinned hash/size, fsync, atomic same-directory rename and cancellation
checks, including full staged-file readback. The app now budgets warm-cache
verification, copying and readback separately, emitting only increasing
percentages. Neither the APK already supplied nor its device evidence has changed.
[Evidence](../WORK-0015-android-local-inference/android-preparation-progress-20261208.md).

## Meeting after iteration 126 - Android asset preparation

Read the peer journals on 2026-12-08. Recorded fresh direct Research and
Math replies separately from the checked-in journals, without editing their
notes or treating a peer calculation as independent commit approval.

- Read: work/agent-journals/math.md | bytes: 14861 | sha256: 247221b7d87a7f7afc8030cddf399dbd48e5dc399e30fd7eb093099b155b6cf1
- Read: work/agent-journals/research.md | bytes: 13013 | sha256: 06e0deb098d2819b93ce06e1799498c8dc0f213f5d35ecd7153b273311e51fd7

| ID | WORK | Coordinator question | Respondent | Status and next action |
| --- | --- | --- | --- | --- |
| G126-Q1 | WORK-0015 | Where does current Android preparation regress or finish prematurely? | Research | Each copy and verification previously reused the full band; a corrupt same-size cache adds a third pass, while tokenizer verification can report 100 before its digest and rename. Assign separate slots. |
| G126-Q2 | WORK-0015 | Can integer byte arithmetic overflow at the pinned size? | Math | The pins total 480,056,126 bytes and percentage products exceed Int. Use Long until the bounded result is converted. |
| G126-Q3 | WORK-0015 | When can preparation show 100? | Math and Research | Only after both exact assets are ready. Keep preparation below 100 and reserve 100 for the next phase; no claim that inference has completed. |
| G126-Q4 | WORK-0015 | What keeps cache repair honest without disabling revalidation? | Research | Reserve a separate initial cache-check slot, budget recopy and staged readback separately, and skip remaining slots after a valid cache hit. Do not mask the error with a high-water clamp on the old algorithm. |
| G126-Q5 | WORK-0015 | Does hashing during copy substitute for the existing readback? | Coordinator | Not for this change. Preserve the staged on-disk readback and sync-before-rename; keep it in the third slot. Test corrupt cache, bad length/digest, and cancellation on disposable fixtures. |
| G126-Q6 | WORK-0015 | Does cancellation or this review prove current APK behavior? | Research | No. Cancellation remains cooperative and terminal only after worker completion. UI behavior still requires a newly built artifact and a phone; no release or independent approval. |

Next meeting after iteration 129. Physical offline UI, G01 and authenticated
Android/Linux pair gates remain separate; no owner cache or handset touched.

## Iteration 127 - WORK-0002 run the exact archived Android Qwen on Linux

Recovered the pinned PTE and tokenizer from the verified old APK and used
only the exact Linux ExecuTorch 1.5.1 wheel. Stock fails with three observed
missing operator names; adding its verified quantized library removes the
embedding error, while custom SDPA and cache update remain missing. Adding
the same wheel's verified custom-ops library enables actual G01 generation.
Two fresh processes agreed outside elapsed time: 267 trimmed bytes and
trigram repetition 11, above the failure threshold of 3. This materially
reproduces the symptom outside Android without reproducing the old phone
answer bytes (258 bytes, count 38). See the [bounded observations and
receipts](../WORK-0002-model-accelerator-baseline/archived-qwen-greeting-linux-20261208.md).
No APK or phone ran. Keep the current G01 phone gate and candidate quality
comparison separate. Next meeting after 129.

## Iteration 128 - WORK-0002 measure the full fixed pilot on the exact packaged Qwen

Used the G127 host path and exact same assets for the existing G01/HU01–HU12
pilot, two sequential runs with a fresh process per case. Both finished all
13 cases with byte-identical sanitized outputs: 0/7 exact/JSON checks passed,
six cases repeated, no directive/protocol flag. The other six require human
review; the earlier FP32 2/7 is a distinct reference, not a causal quantization
comparison. G01 matches the G127 host digest; no test of the December APK or
Android hardware was inferred. The [full pilot receipt](../WORK-0002-model-accelerator-baseline/archived-qwen-pilot-linux-20261208.md)
is the unchanged-model host baseline for a separately pinned candidate.
Next meeting after iteration 129.
