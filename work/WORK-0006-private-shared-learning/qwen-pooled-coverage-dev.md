# Public Qwen pooled data coverage diagnostic (v1)

Fixed before training: maintain the pinned model and common rank-2 A, zero
B, scale 1, same projection, input rendering, label mask, plain full-vocab
SGD, global order and rates of the pooled budget diagnostic: two steps at
0.2 and six at 0.8. Each step receives 28 target-token exposures, total
224. Train only, dev only for evaluation; never open test.

For each of the two frozen train shards and each of the seven classes,
sort FLORES IDs. A block chooses the same ordinal in each stratum and
includes both languages, then sorts by ID/language. Use four disjoint
blocks, ordinals 1 through 4. Block 1 is the exact prior sample.
Narrow sequence 1,1,1,1,1,1,1,1 repeats 14 paired groups; broad sequence
1,2,3,4,1,2,3,4 visits 56 paired groups. Both start from the same first
step (clone the result) and score the same 99 bilingual dev groups from a
fresh forward pass. Check exact narrow B identity and recheck prior
classification summaries; unchanged predictions must reproduce the
previous baseline digests. Report input-prefix tokens and timings, as
target-token matching does not imply matching FLOPs or elapsed time.

Primary contrast: broad versus narrow, paired by group, language and arm.
Also compare both versus unchanged; use prior bootstraps and signal
thresholds without change. Report seven-class macro-F1 and accuracy,
aggregate flips, full-vocab CE, seven-label conditional CE, probability
penalty outside the eligible set, target margin and B norm. Conditional CE
plus outside-set penalty equals full CE. Do not retain row-level data or
weights. A positive fixed coverage result would justify additional
evaluation, not a held-out, privacy, Android or network claim. This fixed
block policy is not evidence that any arbitrary extra data would help.
