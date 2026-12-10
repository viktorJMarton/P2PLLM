# WORK-0009 journal

## run-20261022-workflow-01

Owner: primary agent. Started before implementation. User authorized automatic
project work after discussing uniform department testing and packaging.

- Base: work/WORK-0001-bootstrap, 3dc5d2b; pre-existing modification is the
  owner's WORK-0001 assessment journal. Do not revert it.
- Connected GitHub comparison still reports Termux branch 11 ahead / 0 behind.
  No remote mutation or source synchronization performed; colleague's files
  remain outside this task's ownership.
- Found working Python 3.12.0 at the explicit Python312 installation path;
  the WindowsApps alias had failed in the earlier assessment. Rust 1.88.0,
  Android SDK/NDK and physical-device verification remain unavailable here.
- Parallel work will use disjoint file ownership in this shared checkout;
  no shared journal/manifest writes by delegated agents. This bounded tooling
  change does not touch product modules or colleague-owned Android tooling.

### Implementation and intermediate observations

- Created local branch work/WORK-0009-workflows without altering the colleague's
  branch. Delegated disjoint runner/tests and workflow-documentation files;
  independent_review owns a separate review report. Owner alone updates logs,
  shared profiles and source manifests.
- Added common Python profiles, CI invocation and a department handoff template.
  Storage, independent interop, device and privacy profiles are unavailable,
  never passing substitutes for future product acceptance.
- Initial package validation returned exit 1, 295 checks: raw source hashes
  differed after Windows checkout line-ending conversion and the manifest was
  stale. Added shared source inventory with explicit utf8-lf-v1 hashing and
  portable slash paths; built artifact hashes remain exact-byte SHA-256.
  Validator/updater now use explicit UTF-8.
- Intermediate unittest run: exit 0, 18 tests, one skipped due Windows symlink
  privilege 1314. Junction rejection passed. This is superseded by final tests
  after process cleanup/source snapshot changes.
- Independent review reproduced child processes surviving timeout. Runner author
  is adding process-tree lifetime handling; taskkill failed under this sandbox,
  prompting a Windows Job Object implementation. No timeout reliability claim
  is accepted before the regression test passes.
- Rust profiles now use rustup run 1.88.0 without --install; Android checks that
  toolchain first. Clarified that build tools can restore locked dependencies
  and pinned Gradle distributions: no offline-build guarantee or SDK provision.

### Review and frozen-source verification

- Independent review resolved timeout/provisioning findings; 20 tests yielded
  19 passes and one ordinary-symlink privilege skip. Windows junction and child
  lifetime regression checks passed. Reviewer also verified .bat invocation in
  a spaced path. This is a trusted check harness, not a hostile-process sandbox.
- First real-root probes exposed Windows safe.directory formatting; fixed the
  provenance command to use a slash path. New reports identify base HEAD and
  uncommitted state correctly.
- local-workflow-001 test subprocess passed but the complete profile failed
  because the review report changed concurrently. This is expected fail-closed
  source-stability behavior. After all source writers stopped, local-workflow-002
  passed with a bundle; local-unavailable-002 returned 2 without a bundle.
- Rust profile returned 1 without downloading Rust: 1.88.0 is not installed;
  later steps were not_run. This is a named environment blocker, not Rust
  implementation validation. Detailed command/results are in evidence.md.
- Preparing source manifest, final docs check and local implementation commit.
  No push, remote CI claim, merge, APK publication or product capability change.

### Completion

- Implementation committed locally as 3590c89bee31651a60e258124857d6c8019bdaf1
  on work/WORK-0009-workflows. Independent reviewer confirmed 17 reviewed source
  hashes and clean tracked state at this exact commit; no blocking findings.
- Package/source validation passed 319 checks. On clean 3590c89, docs and
  workflow profiles both returned 0 with stable before/after fingerprints;
  workflow ran 20 tests, 19 passed / one Windows symlink privilege skip.
  Verified both actual ZIP manifests against archived bytes and clean HEAD.
- WORK-0009 is verified for this local tooling scope. Final metadata/inventory
  commit records these observed results; it does not expand product support.
  No Rust 1.88 build, Linux CI, Android APK/device or private AI acceptance
  is claimed. Next departments must take separate bounded WORKs and isolated
  ownership, using the common workflow and their applicable unavailable gates.

## dep-20261210-01

Owner: `dep-coordinator`, Accountable delivery coordinator (orchestrator).
WORK-0009 / REQ-009 / ADR-007 and ADR-011. The owner requested DEP-001 review
and execution on 2026-12-10. Canonical integration still requires exact-revision
independent review. Clean integration base
`0abf67411a2dc4bb6977b4c88b34fb9a0477c8ab`. The owner proposal
`51696572712fecbf0c7bc38625fe1ca7df4ef856` is one commit ahead. The GitHub
default branch is the older WORK-0001 bootstrap branch. Use draft
`docs/dep-001-review-20261210` targeting `work/goal-mvp-development`.
Use the baseline checkout at `/root/projects/p2p-g0` for clean source
verification. The review worktree owns only the plan, AGENTS.md link, journal,
agent journal and source inventory. The original checkout stays separate.

Contract review against PRODUCT, TECHNOLOGY, GOVERNANCE, ADR-001–013, the
WORK index and latest receipts found four changes needed for adoption. Bind the
baseline to its actual SHA and record the 13-case exact-export quality result
and the partial Stage B state. Start with G0 source, receipt and profile checks
and keep the physical M0 procedures distinct. Preserve all accepted requirements
when deferring optional features. Fix the diagram links to the existing files.
The timing, scoring and target architecture remain proposals subject to the
existing briefs and ADRs. In particular, ADR-002 and ADR-013 retain the
pinned mobile route, and ADR-003, ADR-005 and WORK-0008 retain the privacy,
learning, activation, rollback and release gates.

See [the coordinator journal](../agent-journals/dep-coordinator.md) for run
results, ownership and escalation. No peer was reachable in this session's
agent list. Historical journal entries were available; they supply prior
evidence and no independent approval of this work.

### G0 observations and disposition

Host: Linux arm64/PRoot, Python 3.13.3, Rust 1.88.0. The baseline reports
bound the clean source inventory to SHA-256
`33534739a4fe35711cb31877d1edac6de250b75c2c15cee84695c8984c5292b3`.
Cargo.lock SHA-256
`5e1f965531ce1ca9e1a7c1a8924da667515aa7a07016e8729a464b7877d75581`;
Android Gradle lock SHA-256
`b6b9e8c0f8bb9ce43122553cce7f56ce7fcb2ca78dc8e1896ed056388d06e72e`.

| Run and executable profile | Observed outcome |
| --- | --- |
| `dep-20261210-g0-01`, docs, WORK-0009 | Exit 0. Package and meeting-policy passed. |
| `dep-20261210-g0-01`, Rust, WORK-0001, Cargo offline | Exit 1. Format passed; the cache lacked the locked rusqlite index entry. |
| `dep-20261210-g0-02`, Rust, WORK-0001 | Exit 0 after locked registry resolution. Format, Clippy, workspace tests and CLI build passed. |
| `dep-20261210-g0-02`, workflow, WORK-0009, system Python | Exit 1. One test-module import error from missing pip and one test failure from a mocked x86-64 SDK route on arm64. 411 tests discovered, 8 skipped. |
| `dep-20261210-draft-01`, docs and workflow, WORK-0009, isolated Python | Both exit 0 on the draft snapshot. Workflow ran 435 tests with 8 skips. The isolated venv used bundled pip 25.0. |
| `dep-20261210-interop-01`, interop-lab, WORK-0004 | Exit 0. Rust lab build and 3 Rust tests, then 15 separately implemented Python peer tests. Scope is synthetic host loopback. |

Commands use `python3 tools/run_checks.py --profile PROFILE --work-id WORK
--run-id RUN --bundle`; the draft uses the venv interpreter. Local report
paths follow `.artifacts/checks/<WORK>/<RUN>/<profile>/report.json`.
Both privacy preflights on the built `p2p-node` returned exit 3 with
`PRIVACY_PROFILE_UNAVAILABLE`. `p2p-node status` returned exit 0 with networking
disabled; `diagnostic run` with a fresh SQLite file and a synthetic task ID
returned exit 0 and state `succeeded`, version 2. `jobs list` in a fresh
process returned the persisted diagnostic, exit 0. The tested host CLI SHA-256
is `2e8000988761ed126a4c59a4a655d6c27a4053cf44e09b86928b7ae66576ebbf`.

The test fixture in `tests/test_prepare_android_inference.py` now explicitly
selects the Linux x86-64 path under test, keeping the production wrapper and
the existing negative-path and shared-NDK assertions. The native SDK metadata
probe returned exit 0 with `metadata_verified_only`; no provisioning, license
acceptance, APK rebuild or installed-device claim follows.

The [existing receipt](../WORK-0015-android-local-inference/android-linux-debug-product-receipt-20261208.json)
records APK SHA-256
`10f0ef9217b5386e8c682ce19447fc90ca4422c9f245afeebd7de20d010e3dbf`
and signing certificate SHA-256
`f290beea96a5ca09041eb97110a47c028001767d76fc0441f96fbb92c0b2b41d`.
The corresponding file was unavailable in the searched paths, so the digest
was read from the receipt, with no fresh byte verification. The local SDK's
x86-64 ADB initially could not start its daemon under emulation. A foreground
daemon on a dedicated local port allowed enumeration, exit 0 with zero targets.
That daemon was then stopped.

| Blocker | Owner | First observed / age | Evidence and next action |
| --- | --- | --- | --- |
| Exact-revision review | Independent PR reviewer / coordinator | 2026-12-10 / day 0 | Review the draft against the integration base. Hold integration and G0 acceptance until the required independent review and applicable checks pass. |
| December offline smoke and G01 | Android operator | 2026-12-08 / follow-up at two-day threshold | Run the exact APK on the authorized handset using the [existing procedure](../WORK-0015-android-local-inference/android-offline-ui-smoke-20261208.md). Escalated on December 10 with a request for the sanitized lifecycle and G01 receipt. No host substitute. |
| Physical LAN readiness | Protocol and device operators | 2026-12-08 / follow-up at two-day threshold | Identify separate authorized endpoints on the approved LAN and use the [existing marker-pair procedure](../WORK-0004-session-conformance/android-acceptance-lanes-20261208.md). Host-only fallback passed and leaves the physical gate open. |
| Model usefulness | Qwen model owner | Existing gate, exact Linux export failure 2026-12-08 | Use the [frozen pilot](../WORK-0002-model-accelerator-baseline/archived-qwen-pilot-linux-20261208.md) for a separately pinned candidate comparison. Preserve strict predicates and independent grading. |

Verdict: G0 and M0 remain open. Submit the verified delta for review as a
development draft. Direct Git push dry run returned 128 because HTTPS offered
no local credentials. The review PR is the remote verification and exact
commit status record. Capability, privacy, release and WORK statuses stay
with their existing acceptance owners.
