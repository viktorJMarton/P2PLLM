# Public synthetic Qwen four-step control (v1)

This separate test follows the meeting after G123. The new original
[bilingual synthetic fixture](qwen-four-step-synthetic-fixture.json) was
written and pinned before measurement, with no case selection by model
outputs. Use the existing topic code render/target boundary. Read no
external dataset, dev/test cohort, or prior Qwen outputs. Both languages
appear per group; two disjoint shards hold 2 and 3 groups (4 and 6
supervised targets). The order is shard and row index, then the pinned
language order. No row or target changes between arms.

Hold the G121 pinned CPU environment, Qwen revision, initial projector
and A/B0, plain SGD rate 1/8, seven extra masked columns and four
comparison arms fixed. Increase this different fixture to four
steps in every arm. Forty valid targets per arm are evaluated, not
forty independent examples. Compare synchronized B at all four steps
with the independent pooled reference; compare delayed final B with
the unpadded FP64-merged delayed oracle. The existing per-reference
maximum absolute 1e-5 and relative L2 1e-4 bounds both apply.
Keep the G121 separation rule unchanged: delayed vs synchronized
must exceed 1e-5 absolute and 1e-3 relative. Missing either remains
inconclusive. No after-the-fact rate, cohort, threshold, or step-count
adjustment; no persistence, device or utility claims.
