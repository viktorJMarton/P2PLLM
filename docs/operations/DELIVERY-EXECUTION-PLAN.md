# P2PLLM — Delivery Execution Plan (DEP-001)

**Status:** owner-requested execution overlay submitted for independent review. Canonical integration and any WORK, security, or release approval follow their existing procedures.
**Date:** 2026-12-10. **Baseline:** `work/goal-mvp-development` at `0abf67411a2dc4bb6977b4c88b34fb9a0477c8ab`, December 8 evidence. **Run:** dep-20261210-01. **Authoring role:** architecture / Systems architect and contract steward.
**Audience:** accountable delivery coordinator, implementers, independent reviewers and owner.

## 0. Mission and authority

Deliver a useful, demonstrable Android + Linux cooperative AI system in finite time. Optimize for verified user-visible behavior and reduction of critical uncertainty, not commits, agent cycles, documents, tests of mocks or number of crates. Retain the full PRODUCT.md mission: private cooperative compute AND private cooperative learning. A narrower demo is an intermediate milestone, never a renamed MVP. No personal-derived remote work until the exact local profile is approved. No security, license or release shortcuts.

This document is an execution proposal subordinate to [AGENTS.md](../../AGENTS.md), [PRODUCT.md](../../PRODUCT.md), [TECHNOLOGY.md](../../TECHNOLOGY.md), [GOVERNANCE.md](../../GOVERNANCE.md), accepted ADRs, [WORK queue](../../work/INDEX.md) and [threat model](../security/threat-model.md). If a conflict exists, preserve the canonical contract and record a proposed ADR; never silently change scope. Load this file at the start of each coordinator session after canonical integration. The AGENTS.md link takes effect with the independently reviewed patch and regenerated source inventory. No automatic execution or review follows merely from this file.

## 1. Ground truth; do not restart completed investigations

| Area | Observed baseline | Remaining gap |
|---|---|---|
| Local model | Qwen3-0.6B PTE 468,633,472 bytes; historical A72 pilot 0/7 exact matches; the exact packaged export on the pinned Linux wheel failed all seven strict predicates and triggered six repetition flags in each 13-case run; the 2.55 GB alternative took 92.172 s for G01 and remains an unshipped diagnostic | Useful English/Hungarian quality, compactness, numerical/backend/device evidence |
| Android | Historical A72 lifecycle smoke; Dec 8 APK 501,491,449 bytes, version 0.3.0, ARM64, no INTERNET permission; artifact verification passed | Exact December artifact not run on handset; later prompt-limit/progress fixes source-only |
| Local Rust | node-core, node-cli, android-bridge, storage-sqlite, protocol-session; diagnostic ledger, CAS version, event transaction and ownership lease | Shared AI runtime and AI task integration absent |
| Protocol | Synthetic loopback Rust/Python interoperability; standalone Noise lab binaries built for Android/Linux | Physical LAN trial, independent authenticated product protocol, app integration, protobuf contract |
| Privacy | Plaintext projection reference, staged MASCOT party and Stage B compile/output-check preparation observed; live Stage B and qualified review unresolved | Approved profiles empty, exact threat/collusion bounds and real protected operation |
| Learning | Dec 8 four-step Qwen synthetic single-process comparison distinguished delayed vs synchronized updates | No private aggregation, distributed training, held-out benefit or activation/rollback |
| Governance | Pinned tooling, check profiles, journals and push rules exist | Integration branch/default branch divergence, exact-revision review, release/legal gates |

Evidence: [exact-export Linux pilot](../../work/WORK-0002-model-accelerator-baseline/archived-qwen-pilot-linux-20261208.md), [MASCOT Stage B status](../../work/WORK-0003-privacy-primitive-selection/mascot-stage-b-output-gate-20261208.md), [model checkpoint](../../work/WORK-0002-model-accelerator-baseline/handoff-quality-checkpoint.md), [APK receipt narrative](../../work/WORK-0015-android-local-inference/android-linux-debug-product-20261208.md), [acceptance lanes](../../work/WORK-0004-session-conformance/android-acceptance-lanes-20261208.md), [privacy plan](../../work/WORK-0003-privacy-primitive-selection/experiment-plan.md), [learning experiment](../../work/WORK-0006-private-shared-learning/qwen-four-step-synthetic-20261208.md). Refresh from the actual integration HEAD before acting. Existing diagrams live at [components](../architecture/diagrams/components.puml), [session](../architecture/diagrams/session.puml), [learning](../architecture/diagrams/learning.puml) and [task lifecycle](../architecture/diagrams/task-lifecycle.bpmn) per [architecture overview](../architecture/overview.md); update when contracts change, not as substitute for implementation.

## 2. Delivery calendar and scope control

Planning estimates, not guaranteed deadlines. Assume owner provides an authorized A72 and separate Linux endpoint, pinned build environment, sufficient compute, and access to independent/qualified reviewers. Calendar starts on adoption; budget in elapsed working days. No background agent execution is implied. At day 1 confirm resources and re-estimate. Review weekly.

| Milestone | Target window | Demonstrable exit |
|---|---|---|
| M0 Baseline | Days 1–2 | Exact source/artifact identities; physical offline smoke and LAN readiness verdict; assigned work and explicit missing prerequisites |
| M1 Useful local AI | Weeks 1–2 | Tested offline Android + desktop inference on pinned supported model; quality/resource evidence; known failures visible |
| M2 Two-node demonstrator | Weeks 2–4 | Physical authenticated synthetic Android/Linux exchange, independent peer conformance, product-integrated local/remote task status and cancellation; NO personal data |
| M3 Protected compute feasibility | Weeks 2–6 parallel | Real protected primitive with reviewed assumptions and measured cost; go/no-go for useful subgraph |
| M4 Protected AI + learning | Weeks 5–10 conditional | Useful bounded protected AI operation and protected adapter round, utility/security review, safe activation and rollback |
| M5 MVP decision | Weeks 10–12 conditional | All PRODUCT gates verified on integrated revision or explicit NO-GO; no automatic release |

M2 is a realistic initial engineering demonstrator target, not a promise. M4/M5 are research-dependent decision windows, not commitments that cryptography or performance will succeed. If they fail, ship nothing under the full MVP claim; propose a separately labeled offline or synthetic demonstration only if owner and governance permit. Defer new optional features until M2. Review proposed REQ-011–017 and AUD-001–100 from the separate draft branches and map them to WORK and test ownership through their existing review tracks. The calendar leaves every accepted requirement in force. No NFT, token incentives, global marketplace, general model partitioner, arbitrary model catalog, extra OS targets or UI redesign on the critical path.

## 3. First executable sprint (start here, no new planning cycle)

Start with G0: capture source and lock identity, verify the existing artifact receipt and run applicable baseline profiles. In parallel where prerequisites allow, take the following operator-dependent and bounded actions. Keep G0 open until its exact-revision review and evidence are recorded. The M0 physical trials also require their separate device and LAN receipts. The coordinator selects existing WORK IDs and fresh run IDs, records branch/HEAD, owners and exact acceptance tests. Use work/goal-mvp-development as candidate integration base, not an instruction to force-update any branch. Compare current refs and resolve divergence through normal reviewed changes. Never merge default or force-push. Preserve uncommitted changes. Follow department-workflow and project memory.

1. WORK-0015 / Android + testing: follow the existing exact-package offline smoke procedure on the owner-authorized handset. Record artifact digest, lifecycle, separate G01 greeting verdict and sanitized evidence. If unavailable, request one concrete operator action (device, exact APK, procedure); do not spend another cycle building equivalent receipt wrappers.
2. WORK-0004 / protocol + desktop + Android: use existing staged binaries and separate authorized physical LAN acceptance procedure. Keep standalone and product evidence distinct. No external targets, personal inputs, public scanning or claims based on USB tunneling. If unavailable, capture blocker and proceed with host-only conformance within scope.
3. WORK-0002 / model: freeze a bilingual quality and resource rubric before comparing candidates. Use the existing pinned host greeting and frozen pilot receipts. For any new comparison, isolate template/tokenizer/export/quantization/backend variables one at a time. Preserve prior failed evidence. Do not equate exact-match divergence with semantic failure without the declared rubric.
4. WORK-0003 / security + research: advance the existing synthetic projection plan to the next unmet real-backend stage only in an authorized isolated environment, with qualified review of assumptions. Do not substitute simulation, transport encryption or a new document for the required experiment.
5. WORK-0006 / learning: preserve the four-step result, specify exact adapter delta and weighting semantics; prepare held-out synthetic evaluation and dropout/rollback tests. No personal-data training or private claim until dependencies pass.
6. Coordinator: consolidate actual results, next tests and unresolved questions, request independent exact-revision review, update work journal, run applicable checks and push reviewed bounded changes as required by AGENTS.md. Do not label this plan as a completed sprint.

## 4. Architecture: one runtime, not a distributed monolith

Keep a modular monolith per node and a distributed protocol between nodes. Preserve core independence from SQLite, platform, transport and inference libraries. Android and CLI are composition roots; move general orchestration into shared Rust runtime only when a real vertical slice needs it. ADR-013's direct Kotlin/JNI offline path remains valid until a tested migration; no wholesale rewrite. Do not create speculative empty crates. Introduce ports as actual consumers appear.

~~~mermaid
flowchart TD
    UI[Android UI / CLI] --> RT[Shared Node Runtime - target]
    RT --> D[Domain and task rules]
    RT --> S[Storage port / SQLite]
    RT --> I[Inference port / local adapter]
    RT --> P[Local privacy policy]
    P --> T[Authenticated transport port]
    P --> C[Protected compute backend]
    RT --> L[Learning and model activation]
~~~

Target boundaries: platform lifecycle/permissions in platform adapter; task state, resource leases and authorization in shared runtime; model and operation identity immutable during execution; protocol separate from execution backend; no arbitrary peer code; policy checked locally before dispatch and rechecked at worker admission. Separate data/control streams logically; bounded frames, cancellation, deadlines, duplicate/reconnect semantics per RFC. No mandatory full mesh or central trust authority assumed. Model registry and learning activation use immutable compositions with crash-safe rollback. Do not persist prompts in diagnostic ledger or log sensitive payloads.

Integration order: first local inference port contract and one caller; then synthetic remote execution through shared runtime under explicit lab mode; then approved protected operation; then learning. Keep legacy offline path until parity and lifecycle tests pass. Use existing Rust task rules, not a second inconsistent state machine. Local ACID and idempotent request handling do not imply distributed exactly-once. Make resource withdrawal and peer loss normal outcomes. No runtime-level claim until actual Android and Linux evidence.

## 5. Acceptance gates and falsifiable definitions

Numerical targets below are proposed sprint budgets or rubric candidates, not existing accepted requirements or achieved benchmarks. Freeze them with relevant owners before measurement, never move thresholds after seeing results. Existing stricter WORK gates take precedence. Record median, p95, failure count, peak RSS and device/thermal context where applicable. No energy claim without energy measurement.

| Gate | Work / requirements | Required evidence |
|---|---|---|
| G0 Reproducible baseline | 0001, 0009, 0012 / REQ-009 | exact revision, locks, source and artifact hashes, applicable profile results, independent review |
| G1 Local usefulness | 0002, 0015 / REQ-001,005,010 | frozen >=20 public bilingual fixtures (proposed 10 HU + 10 EN), strict critical cases including G01, semantic rubric and independent grading; propose >=80% usable answers and zero critical repetition/crash; explicit numerical tolerance and resource budget per device; cold/warm timing and cancellation/restart |
| G2 Transport | 0004 / REQ-002,005,007 | physical authorized Android/Linux pair + independent implementation, authentication and capability negotiation, bounded synthetic task, cancellation, expiry, incompatible versions, duplicate/conflict handling, reconnect; separate host/device receipts |
| G3 Shared runtime | 0001,0007,0015 / REQ-005,006 | same core rules through Android and CLI, real UI status, resource stop, crash recovery, offline regression suite and product-integrated synthetic route; no private data |
| G4 Protected primitive | 0003 / REQ-003 prerequisite | existing experiment stages, exact oracle, real backend/preprocessing, bounded adversary assumptions, fault/abort behavior, full cost; qualified review; primitive pass alone is not useful AI |
| G5 Useful protected AI | 0005 / REQ-003 | named real AI subgraph/operation, exact approved profile and coverage, owner/peer measurements under matched quality/security; existing stricter paired latency/owner CPU benefit rule; no plaintext fallback |
| G6 Protected learning | 0006 / REQ-004,008 | versioned base/adapter, exact delta semantics, protected aggregation, independent evaluation and held-out benefit, dropout/poisoning considerations, DP accounting only if claimed, crash-safe activation/rollback; qualified review |
| G7 Integrated MVP | 0008 / all REQ | all canonical gates, independent review of integrated commit, verified user controls, documentation, unresolved blockers = NO-GO, separate owner/legal release decision |

For G1, proposed initial device budget: <=120 seconds for the bounded 128-token response, no OOM or thermal shutdown over a declared sustained test, UI remains responsive. This is a feasibility ceiling, not a good UX target. Record shorter interactive target from measured baseline before next sprint. Never replace the strict reference regression or existing acceptance tests with the new semantic rubric. Test desktop separately. Candidate changes require model revision/hash, licenses, and compatibility review. No automatic switch from ExecuTorch; compare alternate runtime/model only through documented controlled experiments and an ADR if changing accepted direction.

## 6. Timeboxing and agent operating model

- Maximum three active delivery lanes: local/runtime (WORK-0002/0015), interoperability (WORK-0004), privacy feasibility (WORK-0003; learning preparation only when independent). One coordinator integrates. Assign available real agents; role names are not evidence of agents running.
- Each lane has one next falsifiable test and one bounded patch. Target one working day per iteration; research spikes <=2 working days before a recorded go/no-go or explicit owner-approved extension. Long builds can have measured justified budgets; do not cancel them blindly.
- After two substantially identical failures or two iterations without new capability/uncertainty reduction, stop that approach, preserve evidence and choose an alternative or escalate with a decision memo. No repeated identical benchmark, wrapper, evidence checker, docs expansion or dependency restoration if an existing validated route suffices.
- Mandatory 3-iteration / 5-question meetings remain unchanged: actual journals and peer responses, no fabricated agreement. Unavailable reviewer blocks approval, not independent reversible work. No self-review. Use existing checks and templates, not a new coordination framework.
- Prioritize physical operator-dependent actions early. Bundle requests into one concise list: exact artifact, device/authorization, procedure, expected sanitized receipt, fallback and what is blocked. Do not ask for approvals already granted, and do not infer new authority.
- Every iteration ends with one of PASS (bounded acceptance evidenced), FAIL (observed), BLOCKED (missing prerequisite), or NO-GO (hypothesis rejected). Use canonical WORK statuses separately. New code/tests must advance a named gate; administrative work justified only when it unblocks a gate or fixes actual failure.
- Keep an explicit blocker ledger: owner, first observed date, required evidence, next action, fallback, age. At 2 working days without progress coordinator reassigns or escalates. At weekly review cut noncritical scope, not security requirements. Never extend an experiment merely to obtain a favorable result.

## 7. Engineering and privacy constraints

Follow existing [ADR-003](../decisions/ADR-003-privacy-gate.md), [privacy plan](../../work/WORK-0003-privacy-primitive-selection/experiment-plan.md), RFCs and qualified review. Authentication is not input confidentiality; hashes are not correctness proofs; secure aggregation is not DP or poisoning resistance; peer identities are not independent owners. Evaluate exact assumptions, allowed outputs and failure behavior. Keep the approved registry empty until proper acceptance. No weaker remote fallback, arbitrary execution, public/private mode confusion or sensitive logs. Preserve model pin, sanitized evidence, cancellation semantics and lifecycle ownership. Limit research to authorized test environments and public/synthetic fixtures.

Compare end-to-end remote versus local using the existing mathematical plan: setup, preprocessing, queue, transfers, RTT, compute, verification, recovery, resource use. If no useful operation beats the existing utility gates, report the result honestly and propose a revised architecture/operation through ADR; do not declare speedup from raw peer FLOPS. For learning preserve exact LoRA delta semantics; averaging factors is not generally equivalent to averaging weight deltas. Freeze evaluation before runs.

## 8. Release discipline and coordinator output

Use [department workflow](department-workflow.md), [meetings](agent-meetings.md), [memory](../../agents/MEMORY.md). For each bounded change: own WORK/run, inspect diff, applicable checks (including docs/source inventory where changed), exact-revision independent review, commit, push authorized development branch, verify remote SHA, record evidence. No force push, default merge, release or legal decisions. Review cannot be invented. Failed checks or unavailable hardware remain visible. Distinguish built, installed, executed, evaluated, independently reviewed and approved.

At the end of each cycle, publish a concise handoff in existing journal:
- Baseline HEAD / WORK / run / owner / active milestone.
- One delivered capability or reduced uncertainty, linked actual evidence and command exit.
- Gate table: current verdict, missing evidence, next owner.
- Blocker ledger and any real owner decision needed.
- Next one bounded executable action per active lane.
- Commit / branch / remote verification / independent review status.
- Meeting counter and open questions if applicable.

At each weekly review report milestone forecast, gate throughput (closed verified gates, not commit counts), oldest blocker, changes to critical path and any proposed ADR. If no useful progress in a week, stop low-value activities and request an explicit direction decision with alternatives.

## 9. Session bootstrap instruction

After owner adoption, the coordinator should read AGENTS.md, this plan, current WORK index, relevant WORK briefs, memory, latest journals and current Git status. Reconcile December baseline with current evidence. Select first unmet gate and run the first available executable action in section 3, not another roadmap. Preserve independent review and security boundaries. Continue bounded reversible work only while the environment permits; if tools or physical equipment are unavailable, deliver a concrete blocker and next action rather than promise execution. No external side effects beyond existing authorization.

## 10. Authoring handoff

This proposed overlay was authored from GitHub source/docs and previous audit; no product code, toolchain, test, physical device, privacy registry or canonical status was changed. Independent review, owner adoption, docs validator/source inventory refresh and canonical integration are pending. Proposed timeline, rubric and crate boundaries are planning choices, not validated performance targets. Repository upload is a review artifact, not successful sprint closure. On adoption the coordinator must attach the proposal to the appropriate existing WORK or record a new bounded WORK per canonical process, update inventory intentionally, and run docs/workflow checks before integration.

The owner requested review and execution on December 10. The [review patch and baseline run](../../work/WORK-0009-department-workflows/journal.md#dep-20261210-01) are tracked under WORK-0009 and follows the department integration procedure; keep the integration branch pending until the exact reviewed revision and required checks are recorded.
