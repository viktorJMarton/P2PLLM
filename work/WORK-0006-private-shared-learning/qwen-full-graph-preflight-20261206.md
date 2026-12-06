# Linux Qwen3-0.6B full-graph preflight

WORK-0006; public/synthetic host fixture. No change to Android, release
or privacy contracts.

## Pinned setup

Use the isolated Linux x86_64 CPython 3.12 export closure in
[`config/qwen-linux-export.requirements`](../../config/qwen-linux-export.requirements)
and verified official Qwen checkpoint revision
`c1899de289a04d12100db370d81485cdf75e47ca`. Verify every listed local input and
the official [Qwen architecture config](https://raw.githubusercontent.com/pytorch/executorch/3b60683923245cf472b7323426920e15623ba361/examples/models/qwen3/config/0_6b_config.json)
before loading. The probe verifies five key installed Python sources against
pinned SHA-256 values; it does not claim whole-environment isolation. Torch
save/load and Python pickle class resolution are denied for this run, offline
settings are on, and no upstream LoRA loader is called. The Windows reference
and dependency lock are untouched.

```sh
timeout 180 "$EXPORT_VENV/bin/python" -I -B tools/qwen_full_graph_preflight.py \
  --model-dir "$PINNED_QWEN_DIR" --params "$PINNED_EXECUTORCH_QWEN_PARAMS" \
  --receipt "$NEW_RECEIPT"
```

The converter can tie an omitted head, but this exact checkpoint has both
`lm_head.weight` and `model.embed_tokens.weight`. The two BF16 payloads
were checked for bitwise equality before combining their storage for the
FP32 eager probe. Strict assignment verifies original keys and shapes;
noncheckpoint buffers come from the normal eager constructor.

## Gates

- Batch size 1, 28 real layers, FP32 CPU, two threads, fixed literal token
  prefixes of lengths 5 and 7, no generated tokens. Compare every logit at
  every position to local, verified HF eager. Absolute error cap: 0.0005.
- Inject only the frozen parity rank-2 A and synthetic zero/nonzero B at
  `layers.27.attention.wo`. Check zero-B equals untouched eager bitwise.
  Compare cache-on stepwise logits against cache-off full context with
  the same tokens, positions and B, error cap 0.0005. The reusable
  context is 16 tokens in this probe; cache K/V is zeroed for each
  prefix/arm including after a different prefix length. Confirm A→B→A
  restore bitwise and signal at least 0.001 for B. This is test-only
  in-process tensor substitution, not restart, file authentication or
  an Android cache API.
- Strict `torch.export` capture of the length-5 uncached graph, with all
  28 layer query weights and the fixed projection present plus exactly
  one buffer each for A and B. Re-run the in-memory exported program
  with A→B→A; require bitwise restoration, B signal and reference parity.
  This is capture before ExecuTorch lowering, not a PTE/PTD artifact.

The signal is a plumbing test, not intelligence or utility. The final layer's
output projection is downstream of its K/V formation. The test is not a
stale cache handle negative and does not infer cache invalidation from K/V
differences. The previous quantized projection's exact-zero failure remains
open. Any adapter-derived personal data stays blocked pending an approved
privacy profile.

## Observed results

The [aggregate receipt](qwen-full-graph-preflight-20261206.json) records the
following under the fixed limits; no logits, model bytes, prompts or adapter
tensors are saved to the repo:

| Check | Result |
| --- | --- |
| Full FP32 eager vs HF max absolute error | 0.0000138283 and 0.0000095367 |
| Cache stepwise vs same-prefix full recomputation across all arms | Worst 0.0000224113, below 0.0005 |
| Zero-B eager vs untouched base; cache-reset A vs restored A | Both bit-identical |
| Synthetic B max logit signal | 0.661384 and 0.308670 |
| Strict uncached full-model capture | 2,770 graph nodes; eager A exactly matched; B changed output; restoring A was bit-identical |
| Negative control | Appending a byte to config stopped in pin validation, exit 1 |

An initial loader assumption that the official artifact omitted the tied head
failed before candidate construction. Corrected only after inspecting the
exact pinned file's key layout and verifying the duplicate contents. The same
numerical bounds and prefixes were used before and after the correction.

For lowering, a generic dynamic-only partitioner is not enough:
[the pinned extended-ops route](https://raw.githubusercontent.com/pytorch/executorch/3b60683923245cf472b7323426920e15623ba361/examples/models/llama/export_llama_lib.py)
can add a broader FP32 pass; the [real projection experiment](qwen-projection-8da4w-split-results.md)
already showed the generic first pass can capture adapter linears. Carry
fixed FQN ownership into quantization and delegate selection, keep the adapter
portable, and inspect the emitted B key, dimensions and bytes. Only runtime
tests with a real whole-model artifact can answer deployment. No full Qwen
quantized program or Android package was produced here.
