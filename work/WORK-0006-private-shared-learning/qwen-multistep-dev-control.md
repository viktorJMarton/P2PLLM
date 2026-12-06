# Public Qwen multi-step dev control (v1)

Fixed before training: from each existing training shard, take the smallest
FLORES group ID in each of the seven classes and include both translations.
Use the same pinned CPU/Qwen/Freeze-A layer, A, B0 and label rules as the
one-step control. Run two plain SGD steps with learning rate 0.2; each arm
has 56 supervised-token exposures. No tuning, dropout or optimizer state.

- Unchanged: verified previous dev baseline, recomputed on the same host run.
- Pooled: two steps, each over all 28 bilingual rows in sorted group/language order.
- Federated: both clients take two local steps on their own 14 rows, then
  merge by valid target count (14 each). One simulated aggregation on one host.
- Local only (each client separately): two steps, each over its own 14 rows
  repeated twice in order, hence 56 exposures but half the unique rows.

Use the frozen 99 paired dev groups and finite seven-logit argmax; test
is never opened. Compare macro-F1 and accuracy, including paired groups,
and report update norms, exposure and timings. Any development-set
threshold crossing is exploratory, not a held-out result or a rollout gate.
No raw inputs, predictions, weights, gradients, or updates written. G01
quality, Android restart/rollback, and privacy remain independent.
