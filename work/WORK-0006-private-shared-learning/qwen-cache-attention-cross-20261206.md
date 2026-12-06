# WORK-0006: Crossed layer-12 cache attention replay

Run `goal-qwen-cache-attention-cross-20261206` on Linux CPU. Base
`0e1221ece00e53501f646333373163b98455f056`. The earlier
[residual trace](qwen-cached-boundaries-20261206.md) showed P first crossing
0.001 at layer 12, token 4 (all indices zero-based) and Q staying below
that diagnostic threshold. This check does not change any product path.

## Controls

1. Recover both path's exact five incoming rows from the independently
   verified tapped PTEs and confirm both trace digests. No tensor bytes are
   kept on disk. A has a zero synthetic adapter; the l12 calculations are
   upstream of the B attach point. Retain the original P and Q streams.
2. On each independently recovered input, compare Q/K/V performed one
   row at a time (all five real rows still supplied to attention) versus
   in one five-row batch. Reuse the pinned normalization and RoPE.
   Requantize only the canonical four l12 projection weights and verify
   code/scale identity with the original executed XNN dispatch.
3. For identical post-RoPE Q/K/V, compare five queries and five valid rows
   with a single position-4 query and those exact five rows, then compare
   physical history widths five and sixteen on that single query. Both
   sixteen-row comparisons use eleven masked rows, with two distinct
   finite sentinel perturbations. Compare against an independent FP64
   direct-softmax projection. Explicitly write five rows into the pinned
   nonfused cache helper and check against the same indexed manual layout.
4. Cross the O projection as one row or batch independently before adding
   the same input residual. Report the two geometry-vs-source contrasts and
   their interaction. Reconstructed standard-mode rows must match actual
   program taps before making a cause claim. The 5e-5 check is diagnostic,
   not a passed parity gate.

The pinned [attention code](https://github.com/pytorch/executorch/blob/3b60683923245cf472b7323426920e15623ba361/examples/models/llama/attention.py)
uses [1,8,16,128] K/V storage and repeats K/V to 16 heads. At pos4,
the cached boolean mask is five allowed and eleven masked. The uncached
method uses five queries and a five-by-five causal mask. Both use the same
Q/K normalization and rotary frequencies with different selection geometry.
The tested flavor is non-fused, fixed-shape Linux, not Android or the product.
The local cache helper check cannot attest where the full runtime wrote;
that requires taps immediately before SDPA in the actual model artifact.

## Result and attribution limit

On P at token 4, the original residual difference after l12 attention was
0.00143230 maximum absolute (0.00027219 RMS). The exact incoming five rows
already differ by up to 3.81470e-6. Crossing isolated same-input Q/K/V,
attention shape, and O-projection geometry did not recreate the observed
gap: all standard-geometry same-input differences at the residual were
bitwise zero. Crossing upstream inputs under each fixed geometry produced
1.90735e-6 maximum absolute and zero source/geometry interaction. The largest
same-tensor row-5 vs row-16 attention difference was about 1.8e-7 in the
indicated cached-source cell; masked finite filler had no effect and the
isolated explicitly indexed K/V helper matched the manually assembled rows.

The standalone standard cached reconstruction matched its actual traced
residual within 5e-5. The standalone standard uncached reconstruction
**did not** match its corresponding P tap. Q reconstructed both standard
paths within the diagnostic bound, with zero observed l12 position-4 gap.
Thus the standalone geometry is insufficient to explain what happened in
the original P graph. A claim that cache indexing, padding, projection
batching, or any particular kernel caused the full gap would be unsupported.
Next tap actual full-graph pre-SDPA Q/K/V and post-SDPA input to O on P/Q;
preserve full logits and packed-byte identities before attributing a cause.
A predeclared additional prefix is needed before any portable mechanism
claim, and real-device, privacy, and quality gates remain open.

Independent corrected runs reproduced the standalone artifact hashes and all
reported P/Q metrics. The second additionally audited the actual emitted
XNN packed code and scale bytes of each of the four projections for both
one- and five-row geometries against the full program.

An initial scaffold used a K/V-style padding tuple on a 2-D boolean mask;
the true runtime rejected shape 12x5 against expected 1x16. Corrected the
mask to pad only its key dimension, then reran. No weak fallback.
[Metrics](qwen-cache-attention-cross-20261206.json).
