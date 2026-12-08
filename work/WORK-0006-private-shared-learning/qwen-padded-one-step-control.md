# Public Qwen padded-worker one-step control (v1)

Use the unchanged pinned Qwen, two exact SIB-200 train files, group selection,
fixed A/B0, full vocabulary, FP32 CPU, seed, threads and SGD rate described in
[qwen-one-step-control.md](qwen-one-step-control.md). Keep the 4 and 6
supervised targets, in disjoint groups. Never open dev or test files.

New experiment: run each of the two worker shards as one right-padded batch.
Use valid-prefix attention masks; use token 0 for padding. All prefix
positions except the last active position have label -100. Project only
sequence columns at which some row has a supervision target; gather per-row
positions from that projection and count valid targets from the label mask.
Compare with an independently computed cross-entropy over individual
unpadded prefixes, both per worker and for the sorted pooled union. Repeat
each padded worker with seven extra wholly masked columns, holding all
targets fixed. In both padding arms, compare the token-weighted gradient and
one-step B against the pooled reference in both worker orders, using the
shared trusted-local reducer. Require every comparison to satisfy the v1
limits (max absolute <= 1e-5 and relative L2 <= 1e-4; nonzero reference).
Require the equally weighted gradient to fail at least one of those limits.
Check exact B0, unchanged frozen A and base. Do not write raw inputs, logits,
gradients or weights. No quality, network, privacy, Android or activation
claim follows.
