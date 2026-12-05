# WORK-0006 — Private adapter round and local activation

Status: in_progress

Synthetic arithmetic reference only; product acceptance remains open.
Requirements: REQ-004, REQ-006, REQ-008
Roles: learning, security, mathematical-modeling, testing
Dependencies: WORK-0002, WORK-0003, WORK-0004

## Objective and scope
Specify adapter aggregation, protected round, quality/DP criteria, local activation and restart recovery.

## Acceptance
Reproducible quality and privacy evidence; dropout handling; no individual-update exposure outside profile; crash-safe rollback; mobile feasibility explicitly tested.

## Verification
Follow relevant RFCs and tests/conformance-matrix.md. Capture exact command, environment, exit status and evidence. Any unavailable device/backend is a blocker. Review binds to exact code revision. Apply root AGENTS.md.

## Boundaries
No external publication, license selection, arbitrary remote code, personal-data lab fixtures, automatic weak privacy fallback or fabricated passing results. Record research uncertainty explicitly.

## Coordination and autonomous continuation
Use the [agent meeting contract](../../docs/operations/agent-meetings.md): your
own MD journal, at most 3 iterations between peer-journal meetings, at least 5
concrete questions with respondents and real response references. Routine
reversible implementation/research within this brief is autonomous. Missing
hardware/review blocks only acceptance and dependent capabilities; keep useful
independent work moving. Do not infer approval from unavailable peers.
