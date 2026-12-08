# The pinned Wikimedia inventory cannot supply the locked seven-topic minimum

WORK-0006 iteration 89, run `goal-dev-confirm-cx-revision-bound-20261208`.
Parent `851db2bd254c72bc26e8f0c987134b6d2be247cc`. This follow-up
to the [bounded title inventory](dev-confirm-cx-metadata-20261208.md)
joins exact revision metadata as a feasibility check, not as a
confirmation cohort, external process or source rights decision.

Use the original HU→EN metadata snapshot, byte-identical to the
first page from iteration 88. Use a cutoff of **2025-07-27 00:00 UTC**,
the first full UTC date after the public date of the
[exact pinned Qwen repository revision](https://huggingface.co/Qwen/Qwen3-0.6B/commit/c1899de289a04d12100db370d81485cdf75e47ca).
This conservative filter is not a training-data cutoff or a new
benchmark gate. Require translation publication and both exact
revisions on or after that date, revisions no later than their recorded
translation publication, main article namespace in both editions,
and no reuse of any edition's page ID. The
[revision API](https://www.mediawiki.org/wiki/API:Revisions/en) was
queried with `revids` and `rvprop=ids|timestamp` only. No article
content was requested. Explicit missing IDs are distinguished from
missing response coverage; mismatched or unaccounted revision lists
fail the audit. Only aggregate values are committed.

| Outcome | Records |
| --- | ---: |
| Translation publication met filter | 107 |
| At least one exact revision missing | 35 |
| At least one resolved page outside article namespace | 25 |
| At least one revision older than cutoff | 7 |
| Both article revisions resolved and met chronological checks | 40 |

The retained 40 pairs had 40 distinct page IDs in each edition.
Even treating all 35 unresolved records as distinct eligible pairs,
this snapshot supplies **at most 75**, below the locked minimum
of 84 (12 groups in each of seven topics) **under this conservative
screen**. Topic labels, shared events, native fluency and actual
origin/rights checks could only lower the eligible count. This
does not eliminate a different source or a separately justified
design. It does eliminate this exact snapshot as the sole source
under these checks. Do not relax the class floor, count multiple
extracts as independent, or start a model run to compensate.

Six read-only batch response digests in sorted offset order for
reproducibility (no raw metadata committed):

- HU: `468d7b292b1280256f0337c31a9be47a8e285be7be698762f670d4bee3eeceed`,
  `c1aa2c960b01891ebbdc650d5e3a2dcce6e2c89e952c9eeb2a5195c18d261719`,
  `b0734268766acbff63e868fddd1e58d59c19cf0916c22de5d7cc778c5e61135d`.
- EN: `a5e69e0bcfb506edc9a2758e5995dcc5072de3ee62c076a273c15cc304c0c482`,
  `82311ac24d9d79e2ae83516ecbecb4eb1d2bbe3d1fd8b9979e4402199edde994`,
  `2c1c4037d41301c0fe510755601bd2f8762e754309eb4e3ba98199479405de79`.

```sh
python3 tools/audit_dev_confirm_cx_revisions.py CX.json --hu HU0.json HU40.json HU80.json --en EN0.json EN40.json EN80.json
python3 -m unittest discover -s tests -p test_audit_dev_confirm_cx_revisions.py -v
```

## Actual Research and Math feedback

- **Research (G87-Q1, read-only):** pin both edition/page/revision IDs,
  parent history, and original attribution and independently documented
  provenance. A first visible revision cannot settle imports, merges,
  earlier copies or translated ancestry. Verify reuse and attribution
  under [Wikimedia's terms](https://foundation.wikimedia.org/wiki/Policy:Terms_of_Use#7._Licensing_of_Content)
  for each selected excerpt and its imports, separately for intended use
  and redistribution. Require independent native HU and EN review of
  alignment, naturalness and single frozen-topic label, and count only
  independently grouped examples past all exclusions. This screen did not
  read text, choose terms, or carry out that QA.
- **Math (G87-Q2/Q3, read-only):** a verified newer revision excludes only
  that exact revision record from a previously immutable checkpoint, not
  its wording in earlier revisions, mirrors or translations. Without
  evidence of first availability of the scored content, worst-case
  prior exposure of selected clusters can still be 100%. The paired
  intervals are conditional on the frozen cohort and origin grouping,
  not corrected for contamination, coverage, or shift. With exact
  English reuse, the mean interval is half the HU interval. Class support
  and unresolved ancestry are judged before, not after, outcome access.

Two focused tests passed plus the exact live metadata join.
No model inference, article text, locked SIB-200 test, corpus selection
or qualified review. Keep an independent cohort blocked until a
separate defensible source can meet the existing criteria.
