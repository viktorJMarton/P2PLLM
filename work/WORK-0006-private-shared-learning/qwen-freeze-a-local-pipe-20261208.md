# Public Freeze-A update merge from actual local child processes

Iteration 100, WORK-0006, run `goal-freeze-a-local-pipe-20261208`.
Parent `4d6cfb21f58574cb63872daf982d7bbfe99dca7c`. The
[previous replay](qwen-freeze-a-process-replay-20261208.md) compared hashes
but did not combine bytes produced by separately executing workers.

The new local-only command runs the original two disjoint public training
shard workers sequentially as separate processes. Each emits one 8192-byte
little-endian FP32 B frame over a child stdout pipe. The child redirects normal
stdout and stderr before loading the model; the frame is available only in the
local pipe path after verifying the frozen base and A. No model or adapter file
is emitted. The parent checks fixed settings, shard, exposures and digest
against the earlier single-process reference receipt, then requires exact byte
length, digest and finite values before merging. It compares the final digest
with the fixed previous in-process result. The comparison is an
implementation/provenance control, not an independent training algorithm.

Inputs for the run: the existing pinned Qwen and SIB-200 train snapshots, pinned
CPU PyTorch/Transformers, and the original `reference` entry extracted from
[qwen-freeze-a-process-replay-20261208.json](qwen-freeze-a-process-replay-20261208.json).
Each worker uses 14 public rows, two SGD steps, and 28 supervised exposures.
The coordinator output and worker receipt files contain scalar facts and
hashes, not adapter bytes or raw samples.

```sh
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 "$PINNED_PYTHON" -I -B \
  tools/qwen_freeze_a_process_check.py merge-local "$PINNED_SIB200" "$PINNED_QWEN" \
  NEW-scratch-subdir ORIGINAL-reference.json
```

This is not a network protocol and cannot accept arbitrary peer payloads. Both
workers execute on one trusted host. A digest check is not remote identity or
proof of honest training. No personal-data training, protected aggregation,
parameter deployment, device work, or dev/test evaluation is authorized or
claimed. Quality and crash-safe activation gates remain separate.

## Observed

The two actual pinned CPU fits and the merge completed with exit 0. Both
8192-byte frames matched their named reference shard and combined into
`ff17d3ab570475e20ae8928a1010c75cc21835ef098e6220baee8fc8223e7fdf`.
See [scalar and hash receipt](qwen-freeze-a-local-pipe-20261208.json).
Six focused host tests passed, including unavailable/mismatched frames and
refusing an ordinary file as the worker's destination. This proves that the
local coordinator used both produced updates for this fixed recipe, not that
the result improved any answers. A matched held-out comparison is still
needed; do not activate or transmit these updates across devices.
