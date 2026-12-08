# Train-only Qwen Freeze-A replay in independent Linux processes

WORK-0006, iteration 94, run `goal-freeze-a-process-replay-20261208`.
Parent `fdb1ea089fbf3391574b6c52c43334472ebaf327`. This is a reproducibility
control for the [existing fixed two-step recipe](qwen-multistep-dev-control.md),
not a new learning comparison or a private federation implementation.

Run two independent fresh pinned Linux processes sequentially, then one
separate reference process. Each worker fits only its selected 14
public bilingual rows (seven paired groups) for two steps from B=0 and the
same immutable A. Worker programs can read the original pinned public
train files to establish the required shard mapping; these are not
data-separated hosts. The third process repeats both fits locally and
calculates the same exposure-weighted merge as the previous in-process
experiment. The control checks the historical merged B digest and each
worker's update digest versus its shard in the reference. The only inter-run
inputs to the comparison are hashes/scalars, not the workers' adapter bytes.

```sh
for role in worker-1 worker-2 reference; do
  HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 "$PINNED_PYTHON" -I -B \
    tools/qwen_freeze_a_process_check.py fit "$PINNED_SIB200" "$PINNED_QWEN" \
    "NEW-$role.json" --role "$role" || exit $?
done
python3 tools/qwen_freeze_a_process_check.py compare \
  NEW-worker-1.json NEW-worker-2.json NEW-reference.json
```

The check reuses the same fitting computation as the historical development
experiment, so agreement isolates process replay and does not provide an
independent implementation proof. The receipts are local program outputs,
not authenticated reports from remote peers. The new path never loads dev
or test data and does not evaluate quality, G01, physical Android or privacy.
No gradients, model or adapter weights, target rows or prompts are saved.

## Observed

All three actual pinned Qwen CPU processes exited 0, as did the comparison.
The worker selected-shard and B digests matched their independently executed
reference fits byte-for-byte; the reference merge digest was
`ff17d3ab570475e20ae8928a1010c75cc21835ef098e6220baee8fc8223e7fdf`,
identical to the earlier single-process federated arm. Both workers fitted
28 token exposures on their separate selected shards; all three runs retained
the same base-model and frozen-A digests. The
[scalar and hash receipt](qwen-freeze-a-process-replay-20261208.json)
includes each process's timing and peak process RSS. Eleven targeted
Freeze-A checks passed, including bad role order, changed digests and budgets,
base runtime mismatch, and reference merge drift checks. Replaying a known
update across processes does not show that the update improves the model
or that actual updates can safely cross devices.
