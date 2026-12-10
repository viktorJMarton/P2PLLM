# P2PLLM — Upstream Concept Synthesis (UCS-001)

Date: 2026-12-10. Status: architecture proposal for review, companion to ../operations/DELIVERY-EXECUTION-PLAN.md (DEP-001). Role: Systems architect and contract steward. Run: ucs-20261210-01. No external code imported, no runtime dependency selected, no capability or security gate closed. This is a self-contained implementation direction, not a collection of upstream links.

## 1. Strategic decision

Build a local-first, heterogeneous, privacy-gated cooperative execution platform. Use a single shared node runtime and independent per-request orchestration rather than a global master or mandatory blockchain. Borrow proven mechanisms from distributed inference, mobile clusters, decentralized training and protected computation. Do not copy their incompatible trust assumptions. Maintain Android ARM64 and Linux x86_64 as initial targets; retain accepted Qwen/ExecuTorch pins until evidence supports an ADR change.

The primary optimization is useful work delivered within resource and privacy budgets. Pooling memory, reducing single-request latency, increasing aggregate throughput and reducing owner CPU/energy are DIFFERENT objectives. Never claim one from another. Prefer local execution when it meets the declared objective; distribute only when feasible and beneficial. An authenticated peer is not necessarily trustworthy. Personal-derived activations, gradients, cache and weights remain protected under an approved local profile or never leave the owner. Synthetic lab traffic is segregated.

## 2. Source-to-decision matrix

The project names identify conceptual provenance from public project descriptions reviewed on 2026-12-10; these are not copied algorithms or validated compatibility claims. No external repository links or source snippets are needed to implement this document.

| Reference | Adopt as a P2PLLM design concept | Do not transplant | WORK / timing |
|---|---|---|---|
| Petals | Expiring peer advertisements, session-local route planning, contiguous compatible spans, alternate route on failure, cache-aware capacity | Exposed activations, Python stack, arbitrary public-swarm trust | 0004 now; 0005 after gate |
| DistAI | Mobile resource benchmark, memory headroom, local discovery, minimum viable node count, keep sampling/output processing on owner where appropriate, compare replicas vs partitioning | Unauthenticated RPC, compulsory wake locks, blanket claim that pooling speeds generation | 0002/0004/0007 |
| prima.cpp | Heterogeneity-aware placement including disk, memory and CPU/GPU; bounded prefetch and memory pressure feedback | Mandatory ring topology, assuming mmap eliminates RAM pressure, replacing backend without evidence | 0002/0005; advanced prefetch later |
| EXO | Topology graph with measured edge costs, choose parallel strategy from hardware/network constraints | Apple-specific RDMA assumptions or tensor parallelism across ordinary Wi-Fi by default | 0004/0005; advanced strategy later |
| PhoneBorg | Health, session affinity, admission, independent replicas, queueing, thermal-aware withdrawal and failover | Permanent central gateway, remote device provisioning as public protocol | 0007/0005 |
| Pooled | Explicit opt-in enrollment UX, capability negotiation across unlike devices, bounded model assets, host-owned generation boundaries | Browser rewrite, room membership as cryptographic authorization, plaintext hidden-state handoff | 0007; browser later |
| Hivemind | Expiring decentralized membership, bounded cohorts, progress without global barrier where semantics permit, explicit dropout | Unprotected update exchange or assuming identity count implies honest majority | 0004/0006 |
| OpenDiLoCo | Compare periodic local steps and synchronization; communication budget as explicit experiment dimension | Treating delayed updates as equivalent, assuming old framework is maintained | 0006 research |
| Flower | Round-based protected aggregation, declared threshold and dropout behavior, separate local training/evaluation | Central coordinator trust or secure aggregation as inference privacy/DP | 0006 after privacy review |
| SPRINT | Separate DP training and protected inference claims, numerical/quality/privacy accounting for each | Assuming its MPC trust profile fits anonymous mobile peers, unreviewed approximations | 0003/0005/0006 |
| CryptGPU | Backend-specific profiling of protected operators, separate arithmetic/communication costs, host accelerator reference | GPU prototype as production or Android support | 0003/0005 research |
| MP-SPDZ | Real reviewed MPC preprocessing and exact arithmetic oracle, explicit corruption and output assumptions | Toy preprocessing, default security claims, homemade cryptography | 0003 existing plan first |
| OpenFHE | Public-weight exact homomorphic projection as separate cost comparator | Equating confidentiality with malicious-worker correctness, generic decryption interface | 0003 optional comparator |

## 3. Shared target architecture and boundaries

Keep current Rust domain and storage contracts; extend them only for a real vertical slice. Android Kotlin/UniFFI/JNI and Linux CLI remain adapters. Preserve ADR-012/013 until tested migration. Modules are responsibilities, not a mandate to create empty crates.

~~~mermaid
flowchart TD
 A[Android / Linux CLI] --> R[Node runtime]
 R --> L[Local inference adapter]
 R --> S[Task ledger and recovery]
 R --> P[Local authorization policy]
 R --> Q[Resource admission and scheduler]
 Q --> D[Peer directory and topology]
 Q --> M[Measured resource profiles]
 P --> E[Approved operation backend]
 E --> T[Authenticated bounded transport]
 R --> U[Learning round and model registry]
 U --> P
~~~

Invariant: every remote execution path must pass local owner authorization AND worker admission before payload processing. An execution plan is bound to an immutable model/operation/profile and session. The transport carries only authorized payload classes; discovery is never execution authority. No remote arbitrary executable graphs or dynamic code. Local diagnostics, synthetic lab, and approved private operations are separately labeled capabilities.

## 4. Peer directory and topology (Petals, Hivemind, EXO, DistAI)

Implement first a bounded in-memory directory for the two-node authorized lab. Explicit configured peers and opt-in LAN discovery are sufficient initially. Introduce a distributed directory only when multi-peer tests justify it. Discovery records are hints, not global truth.

Record peer identity bound to authenticated session; protocol compatibility; supported operation and immutable model composition IDs; approved-profile offers (untrusted); coarse capacity; advertised expiry; locally measured reachability and latency. Separate local measurements from remote assertions. Use bounded record count, per-peer update budget, monotonic expiry, deduplication and backpressure. Do not advertise private data, device serials, exact personal usage or unrestricted telemetry. Avoid global periodic full broadcasts. Reconnect invalidates stale execution authorization. Relay availability is not compute trust.

Acceptance: authorized nodes discover/reconnect; incompatible/expired offers never reach eligible set; stale and excessive records remain bounded; no automatic authorization or personal-data exchange. Independent peer interoperability evidence remains mandatory. WORK-0004; synthetic first.

## 5. Resource admission and scheduling (prima.cpp, EXO, DistAI, PhoneBorg, Petals)

Resource profile is operation/model/backend-specific, not a generic FLOPS score. Measure free memory minus OS/runtime reserve, peak working set and KV/cache budget, compute time distribution, cold load, disk bandwidth where relevant, link throughput and RTT, queue delay, thermal state, battery/charging policy and availability horizon. Use platform thermal status and operator policy rather than a universal temperature cutoff. Record uncertainty, age and provenance; stale or missing critical values deny placement or require fresh profiling.

Admission order:
1. Check operator opt-in, allowed operation, approved local privacy policy, exact composition compatibility and backend coverage.
2. Check deadline, memory/thermal/energy/network quotas, bounded concurrent slots and valid participant assumptions.
3. Compare feasible local and remote choices for the declared objective. Cost includes preparation, queue, preprocessing, transfer, rounds, compute, verification, recovery and uncertainty; retain existing stricter utility gate.
4. Reserve a bounded lease; revalidate on worker; release on completion, expiry, cancellation or loss. Avoid unnecessary repartition by hysteresis and minimum dwell time; never override resource withdrawal.

A local fit does not always dominate aggregate throughput, but remote execution must show measured benefit for its objective. Favor whole-operation or independent replica routing before layer splits; only if compatible with privacy policy. A partitioned pipeline increases reachable model capacity but may increase decode latency. Compare local, independent replicas, contiguous spans and tensor parallelism separately; only introduce graph optimization when simple deterministic selection is insufficient. Model partitioning is a synthetic-only lab until exact protected backend coverage exists. For an eligible multi-span operation, use a small acyclic graph of operation boundaries and measured costs; require complete coverage, sufficient cache memory and compatible profiles. Prefer fewer hops when other costs are equivalent. Do not assume arbitrary ExecuTorch graph slicing is supported.

Acceptance: fixed synthetic cases exercise local winner, remote eligible winner, stale/overloaded/incompatible peer exclusion, privacy denial despite lower cost, deterministic ties, quota exhaustion and release. Measure single-request latency separately from throughput; include p50/p95, failures and peak memory. WORK-0002/0004/0005; no speculative scheduler framework before actual session works.

## 6. Stateful execution, failure and backpressure (Petals, PhoneBorg)

A request owns a bounded execution plan; no permanent centralized master. Keep session affinity only while the resource lease, exact composition and privacy profile remain valid. Bind task/step ID, request digest, accepted operation, deadline and model identity as RFC-0002 requires. Track bounded in-flight work and cache ownership. Separate control/cancel from bulk traffic. Preserve diagnostic ledger rules and add AI state only with reviewed migrations; never persist raw prompts or activations in diagnostic metadata.

On timeout or peer loss, stop accepting results from invalidated attempts, release resources, determine whether exact backend/profile permits restart or checkpoint recovery. Re-authenticate and re-authorize replacement; if protected state cannot be safely reconstructed, abort or restart as a new authorized task. Never copy raw KV cache to an unapproved replacement or silently replay stateful steps. Duplicates with equal digest use bounded cached status/result or expired outcome; conflicting digest rejects. Retry budget and deadline are finite. A circuit breaker is local scheduling evidence, not a global reputation or trust score.

Acceptance: synthetic disconnect, cancel, expiry, duplicate/conflict, late result and restart scenarios; no double accepted result, leaked lease or hidden mode downgrade. Physical Android/Linux run and independent review remain separate gates. WORK-0004 then WORK-0005/0007.

## 7. Mobile runtime and operator experience (DistAI, prima.cpp, PhoneBorg, Pooled)

One owner-facing dashboard: actual local model state, contribution mode, supported operations, current task/lease, resource headroom, thermal/battery policy, network stop and learning opt-in. Show unavailable capabilities explicitly. Master network stop prevents new remote work and cleans active jobs while local inference may continue. Platform lifecycle, foreground service and battery policy must comply with Android; no hidden persistence, automatic exemption or continuous wake lock. Resource withdrawal is expected and propagated.

Pin model/tokenizer/export identity and verify exact assets before activation. Use bounded cache and storage budget, atomic staging/activation and tested rollback. Profile cold versus warm generation; consider prefetch or memory mapping only if supported by the pinned backend and demonstrated to reduce cost without memory/thermal regression. Keep tokenization/sampling local where operation and privacy contract permit; avoid transferring unnecessary full logits. Never claim this alone protects hidden state. Cross-platform browser enrollment and alternate backends are later optional ADRs, not MVP work.

Acceptance: actual handset lifecycle, oversize input, cancellation, process restart, resource stop, offline functionality, corrupted artifact rejection and memory pressure behavior. Separate exact APK build from physical execution and quality. WORK-0015/0007/0002.

## 8. Cooperative learning (Hivemind, OpenDiLoCo, Flower, SPRINT)

Use bounded asynchronous enrollment followed by explicit versioned rounds. A round specifies immutable base, adapter layout, trainable parameters, optimizer/update semantics, weighting, participant set and approved aggregation profile; local inputs stay local. Define whether local steps are synchronized, delayed or mixed; never average incompatible versions. Compare periodic local training against per-step synchronization using fixed fixtures and held-out evaluation. Communication savings must be measured alongside drift and utility. Existing four-step Qwen experiment is a counterexample to interchangeability, not evidence that either is more useful.

Use protected aggregation with reviewed collusion threshold, membership assumptions, dropout semantics and output disclosure. Abort if required conditions fail. Identity count is not evidence of independence. Secure aggregation, differential privacy and poisoning defense solve separate problems; do not claim one from another. Any DP claim needs clipping/noise/accounting and exact threat scope reviewed. Aggregation produces a candidate adapter only. Evaluate, approve locally, activate immutable version with crash-safe rollback. LoRA delta semantics must be exact; averaging factors is not generally equivalent to averaging their products. No raw records, personal adapter or unprotected gradient upload. No arbitrary peer answer becomes training truth.

Acceptance: first reproduce existing reference trajectories, then independently compare weighted delta oracle; test dropout, incompatible versions, threshold failure, candidate regression and interrupted activation. Real protected round with reviewed profile and useful held-out result required before claiming REQ-004. WORK-0006; do not implement distributed training before prerequisite security and session gates.

## 9. Protected execution (SPRINT, CryptGPU, MP-SPDZ, OpenFHE)

Keep a backend-neutral operation descriptor with explicit numerical semantics, profile/version, participants, input/output disclosure, resource bound and supported graph. Do not claim general private Qwen. Start with existing WORK-0003 exact synthetic projection plan, real backend/preprocessing and independent oracle. Compare alternative backend only under its distinct threat model. A public-weight homomorphic comparator does not automatically provide malicious-worker correctness. A GPU MPC prototype does not establish phone feasibility. Do not design new cryptographic primitives.

Progress only from primitive correctness to reviewed privacy profile to useful model subgraph and measured system utility. No personal-derived task with empty approved registry. Separate computation confidentiality, integrity, metadata leakage, collusion, abort, DP and update poisoning in evidence. Preserve existing PRODUCT private compute AND learning requirements and ADR-003 fail-closed behavior. If no approved feasible path, declare NO-GO and retain offline/synthetic demonstrator as separately labeled milestone, not full MVP.

Acceptance: existing WORK-0003 stage gates and exact profiles prevail; WORK-0005 must show named useful AI operation, numerical/quality evidence, measured owner benefit under matched security and independent qualified review. No benchmark fabrication or weaker fallback.

## 10. Delivery backlog — implement only in dependency order

| ID | Priority | Deliverable | Definition of bounded completion |
|---|---|---|---|
| UCS-01 | P0 | A72 exact APK and Linux baseline | Existing smoke and bilingual quality evidence, resource profile |
| UCS-02 | P0 | Authorized physical synthetic session | Existing physical LAN procedure, independent protocol tests |
| UCS-03 | P0 | Minimal peer directory and admission | Bounded expiry, compatibility and deny tests |
| UCS-04 | P1 | Shared task execution and resource leases | Real Android/CLI synthetic vertical slice, cancel/recovery |
| UCS-05 | P1 | Measured local vs remote scheduler | Fixed objective, uncertainty, quota and denial tests |
| UCS-06 | P1 parallel research | Real protected primitive | Existing WORK-0003 next unmet backend stage |
| UCS-07 | P1 conditional | Useful protected AI operation | Existing WORK-0005 utility/security gates |
| UCS-08 | P2 conditional | Protected learning round | Existing WORK-0006 utility/security/rollback gates |
| UCS-09 | P2 conditional | Multi-peer routing and recovery optimization | Measurable improvement over simple baseline; only approved operations |
| UCS-10 | Deferred | DHT at scale, browser, tensor parallel, MoE, speculative decode, advanced prefetch | Separate ADR and demonstrated bottleneck, not MVP prerequisites |

These IDs are traceability labels, not new canonical WORK statuses. Map them to existing WORK briefs and DEP-001 gates; do not create a duplicate project management system. UCS-01/02/06 are immediate independent lanes; no more than three active lanes. Do not postpone physical testing in favor of wrappers or research prose. Existing review, meeting and push procedures remain mandatory. Timebox research and stop repeated failures per DEP-001. Update existing diagrams and RFCs only when reviewed contracts change.

## 11. Benchmark decision matrix

For every optimization compare against the simplest valid baseline using same model/composition, fixture, context, output budget, hardware/network context and security profile. Record wall time including startup/preprocessing, TTFT, decode rate, aggregate throughput, owner CPU, peak RSS, transfer bytes, failures and thermal state; report energy only if measured. Keep synthetic and production evidence distinct. Define sample count and uncertainty method before experiment. A speed gain with degraded quality, security or incompatible conditions is not a pass. No external benchmark numbers are imported as P2PLLM targets.

## 12. Handoff and adoption

Coordinator: read AGENTS.md, PRODUCT.md, TECHNOLOGY.md, existing RFC/ADR, threat model, DEP-001, WORK index and latest evidence. Reconcile this proposal with current HEAD; select first unmet gate and implement a bounded vertical slice. No source copying, dependency installation or backend switch is authorized by this document. Any future dependency/code reuse requires separate provenance/license/compatibility and review. Preserve canonical requirements. Link this document in coordinator routing only after review, regenerate inventory and run applicable docs/workflow checks. Authoring is a proposal upload, not a completed sprint. Independent review, inventory validation, canonical integration and runtime/device testing remain pending.
