# Synthetic XNNPACK 8da4w split control — 2026-12-06

Scope: fixed FP32-input synthetic linear branch with dynamic int8 activations
and packed int4 weights; one portable FP32 offset tensor, not a trained LoRA
or Qwen. Run on the existing hash-locked Linux export environment. The
quantizer settings follow the pinned
[8da4w transform](https://github.com/pytorch/executorch/blob/3b60683923245cf472b7323426920e15623ba361/examples/models/llama/source_transformation/quantize.py)
and [groupwise linear tests](https://github.com/pytorch/executorch/blob/3b60683923245cf472b7323426920e15623ba361/backends/xnnpack/test/ops/test_linear.py),
with HQQ-scale-only weights and groups of 128. Only the fixed 256-by-4
linear operation is quantized/delegated. The broader product extended-ops
partitioner is not enabled. The fixture has a zero row and two fixed
off-grid rows.

The script checks the quantized TorchAO export graph first, then decodes
the preprocessed delegate's pinned FlatBuffer schema: actual dynamic
int8 activation and groupwise packed int4 filter, two groups per output,
with eight BF16 scales stored with the foundation. The plan must contain
one XnnpackBackend call and a separate portable FP32 addition, with
only the offset tensor marked external. This is stronger than checking
whether the runtime merely registers XNNPACK.

```sh
"$EXPORT_VENV/bin/python" -I -B tools/executorch_quantized_split_probe.py \
  ./new-synthetic-8da4w-split-receipt.json
```

A is zero offset and B adds (1, -4, 2, -1). Three fresh worker processes
run the same hash-bound PTE with separate sidecars A→B→A. Require B minus A
to equal that offset within 1e-6 absolute and reopened A to match its first
output bit for bit. Separately report max absolute TorchAO-quantized-vs-
FP32 difference per row and XNNPACK-vs-that-TorchAO-reference difference
per row; the latter diagnostic gate is 0.005 absolute, with no relative
allowance. This is an implementation comparison, not an independent
integer-accumulation oracle or a Qwen quality threshold. Nonzero drift
relative to FP32 alone is not proof of quantization. No Qwen, Android,
durable activation, runtime performance, or privacy evidence follows.

## Observed

The [sanitized receipt](xnnpack-8da4w-split-control-20261206.json) records
the identical 3,088-byte PTE emitted with either sidecar and two distinct
272-byte PTDs. The fixed branch has 512 packed weight bytes and 16 bytes
for eight BF16 scales inside the PTE; the PTD contains only the separate
FP32 offset. Three fresh opens produced a bit-exact reopening of A, with
B-minus-A max absolute error 5.96e-8.

The zero row matched both references exactly. The two off-grid rows had
TorchAO-to-FP32 max absolute deviations 0.26305 and 0.07667. XNNPACK to
the quantized TorchAO reference differed by 0.02011 and 0.03009,
**not meeting** the 0.005 absolute reference gate. This preserves the
split-artifact result without claiming numerical agreement. The script's
exit 0 means the guarded artifact experiment was observed; the separate
receipt field explicitly marks the failed reference gate.

The first metadata run caught an incorrect preflight assumption of
four-byte scales. Pinned XNNPACK source and the actual delegate bytes
show two-byte BF16 scales; the check was fixed, not waived. A separate
matched-scale comparison rounded only the TorchAO weight scales to BF16
then back to FP32 for the diagnostic, checked the exact rounded bytes
against the delegate scales, and restored the original scales before
export. XNNPACK-versus-aligned-reference maximum fell below 9.54e-7.
Scale rounding explains the measured discrepancy on this fixture; the
original comparison remains recorded as failed, and this result has not
been generalized to other graphs, dtype settings or target libraries.

Next try one verified, real Qwen projection from pinned safetensors with
an actual rank-2 synthetic A/B branch, without loading a legacy pickle
adapter. If that path works, separately check real Qwen fixed-prefix
logits and full-graph partitioning. The Android app still does not
exercise a verified sidecar path, and the real Qwen extended-ops graph
may handle constants differently.
