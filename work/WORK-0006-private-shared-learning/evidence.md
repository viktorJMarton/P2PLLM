# WORK-0006 evidence

No implementation, model benchmark or security evidence yet. Add reproducible commands/results when executed.

## Frozen-factor aggregation and synthetic learning probe, 2026-12-05

Run `goal-freeze-a-round-20261205`, baseline `dee710355ece094a17f8c794e0624e37dc645baf`.
Linux x86_64, Python 3.12.16; no third-party packages, model artifacts, user
records or network. `python tools/check_freeze_a_round.py` exited 0.
`python -m unittest discover -s tests -p test_freeze_a_round.py` passed 4 tests.

1. With the exact same base, starting B, fixed A and scale s, normalized
   accepted-cohort weights satisfy `s * (sum(p_i * B_i)) * A = sum(p_i * s * B_i * A)`.
   It also holds for increments relative to a shared starting B. Tested with
   signed rectangular matrices and unequal weights against the dense oracle.
   Separate averaging of two moving factors produces cross terms, including
   the tested sign-flip case (individual deltas both 2; naive aggregate 0).
2. A deliberately small linear fixture uses two non-overlapping feature
   partitions, frozen A, and one gradient step per participant. On two
   untrained magnitudes, mean squared error is 16 unchanged, 8 per local
   adapter, 4 combined; the factor and full-delta aggregates agree exactly.
   The combined fixture sees both partitions; it is not an equal-total-data
   comparison or evidence of improved Qwen, model generalization, or privacy.

Research and Math separately investigated the method and cross-checked the
aggregation property and restrictions before this probe. They used
[Freeze-A LoRA (ICLR 2024)](https://proceedings.iclr.cc/paper_files/paper/2024/hash/4e243e95c913b367775d71d7182b99d9-Abstract-Conference.html)
and [FLoRA (NeurIPS 2024)](https://proceedings.neurips.cc/paper_files/paper/2024/hash/28312c9491d60ed0c77f7fff4ad86dd1-Abstract-Conference.html):
stacking two moving factors can be exact but grows rank. Freeze-A instead
limits the trainable subspace, a quality tradeoff to measure. This research
exchange did not independently review the code or approve a privacy profile.

Next: pin model/tokenizer, adapter layout, base/starting adapter, frozen-A
bytes, scale and disjoint public corpus manifests. Before an actual Qwen run,
freeze HU/EN holdouts and regression metrics. Compare unchanged, local-only
with the same training budget, and combined, with a pooled public-data
control where feasible. Report paired quality and resource observations.
Stage a passing candidate on Android, verify it offline after restart,
and restore the previous immutable composition under a failure/rejection
test. Do not equate transport, arithmetic or signatures with privacy: in
a two-contributor round a recipient knowing its own contribution and the
aggregate can recover the other. Retain the block on personal-derived
updates pending a qualified profile, cohort/collusion analysis and review.
