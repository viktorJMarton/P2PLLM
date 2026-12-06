# Packed weight and scale control for the Linux full Qwen graph

WORK-0006. This is a fixed five-token, batch-one comparison on the prior
[uncached full-block fixture](qwen-full-block-split-20261206.md), not a mobile
or accuracy acceptance test. No new model format, package, trained adapter,
or changed threshold.

```sh
MALLOC_ARENA_MAX=2 MALLOC_TRIM_THRESHOLD_=65536 \
  "$EXPORT_VENV/bin/python" -I -B tools/qwen_full_block_scale_control.py \
  --model-dir "$PINNED_QWEN_DIR" --params "$PINNED_EXECUTORCH_QWEN_PARAMS" \
  --artifact-dir "$VERIFIED_BLOCK_SPLIT_DIR" --receipt "$NEW_RECEIPT"
```

1. Verify the exact prior PTE, then read the bounded program FlatBuffer
   and the 196 named delegate segments. Resolve the filter ID and scale
   buffer index for each XNNPACK FC and check actual named segment bytes,
   sizes and hashes. Do not copy the full model into Python or re-lower.
2. Rebuild the TorchAO reference from the same pinned HF safetensors.
   For each of its 196 known weight FQNs, independently repack signed
   int4 codes into low/high consecutive nibbles (zero point offset 8),
   and round its group-128 FP32 scales to BF16. Check the **paired**
   multiset of shape, packed-code SHA and BF16-scale SHA against the PTE
   (no assumption that the serialized delegates retain source FQNs,
   no deduplication by hash).
3. Reopen the prior artifact with each synthetic sidecar and require the
   exact earlier output hashes. Reproduce the earlier maximum differences
   against the unrounded TorchAO graph. Measure A, B and paired B−A after
   substituting the verified rounded scales in TorchAO. Keep the codes,
   grouping, input sequence and adapter fixed. Report max/RMS by arm, plus
   per-position maxima and top-1/margins for actual logits.

The [pinned XNNPACK visitor](https://raw.githubusercontent.com/pytorch/executorch/3b60683923245cf472b7323426920e15623ba361/backends/xnnpack/operators/node_visitor.py)
rounds group scales at serialization. The comparison varies only that
parameter of the reference graph; it does not claim both dynamic activation
encoders and accumulation paths are equivalent. If residuals persist after
alignment, isolate them on identical inputs at the first differing linear,
using the grouped integer dot and exact activation quantizer conventions.
Follow with a suffix substitution check for nonlinear amplification rather
than extrapolating one projection to the whole model. These sequential
controls are not a calibrated parity gate or a quality test. The earlier
single-projection exact-zero failure remains open.

## Observed

The prior exact PTE contains 196 paired payloads: 220,200,960 packed
weight bytes and 3,440,640 BF16 scalars (6,881,280 scale bytes).
The observed shape / packed-code / rounded-scale multiset matched TorchAO
in all 196 occurrences. This checks coverage and paired contents, not
identity of the source FQN attached to each serialized delegate.
The prior unrounded maxima and both runtime output digests reproduced.

| Error vs. ExecuTorch on the five-token fixture | Unrounded TorchAO max / RMS | BF16-aligned TorchAO max / RMS |
| --- | ---: | ---: |
| A | 1.48347 / 0.21746 | 1.04312 / 0.14581 |
| B | 1.50079 / 0.21350 | 1.34239 / 0.15018 |
| B−A | 0.63961 / 0.10929 | 0.66129 / 0.10959 |

Matching scales reduced A/B RMS by 32.95% and 29.66%. It did **not**
explain the adapter-effect gap: the paired RMS was slightly higher
and its maximum increased to 0.66129. The first token's residual became
small (below 0.00011 for either arm), while later positions did not.
The top-1 agreed at all five positions after alignment, but only
one position per arm had a reference margin above twice its measured
supremum error. This is a useful diagnostic, not numerical parity.

Next split the residual between same-input dynamic activation arithmetic
and later sequence-position computation. A targeted quantized projection
control should hold codes and scales fixed, while a portable attention
or fixed-prefix suffix check should test whether the gap emerges outside
that linear. The first-token observation alone does not choose between
these hypotheses.

For the next matched-input control, ExecuTorch's pinned checkout points
to [XNNPACK revision 92a7ad5](https://github.com/google/XNNPACK/tree/92a7ad501b9516f9fecae119e0146dd1f58e54c1).
Its [asymmetric qd8 helper](https://github.com/google/XNNPACK/blob/92a7ad501b9516f9fecae119e0146dd1f58e54c1/src/xnnpack/quantization.h)
uses reciprocal scale and an endpoint-based zero-point choice. Compare
explicitly against TorchAO's pinned per-token affine path, including
degenerate ranges and values near a rounding boundary. This source
inspection does not identify which architecture-specific kernel actually
ran or imply that activation arithmetic accounts for the observed gap.

Two independent runs reproduced every shared receipt field. The second
also checked row shape, signed weight zero points, canonical BF16 storage,
and total byte counts. See the [aggregate receipt](qwen-full-block-scale-control-20261206.json).
