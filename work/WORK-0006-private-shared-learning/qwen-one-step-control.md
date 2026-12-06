# Public Qwen one-step numerical control (v1)

Freeze this recipe before computing gradients. Use only the two exact SIB-200
train files and two pinned shards; in ascending FLORES ID choose the first 2
groups of client 1 and the first 3 of client 2, both languages each. No dev,
test or G01 training samples. The input and masks are the frozen bilingual
protocol. The pooled arm replays the same ten examples in ascending FLORES
ID then language order, independently of local computations. No batching
across examples or truncation; one valid target per example. Use CPython 3.12,
pinned Qwen and CPU wheels, FP32 CPU, four intra-op/one inter-op threads,
torch deterministic algorithms enabled and torch seed 0.

Attach just one rank-2 factor to `model.layers.27.self_attn.o_proj`
(the base layer weight has shape 1024×2048). A is 2×2048 in row-major
FP32: A[r,i] = (+1 if bit r of i is zero else −1) / 32. B0 is a
1024×2 matrix of FP32 zeros. The scale is 1. Verify the byte checksums for
both before any gradient. Freeze base and A, keep model in eval mode and
add B(Ax) to the selected layer output. The B0 forward on the first input
must produce the same logits as the original model exactly.

Compute full-vocabulary cross entropy from the last prefix logit and the
one label target, sum losses and divide by counted supervised targets.
Take one SGD step with learning rate 1/100, no optimizer state, extra loss,
clipping or dropout. In one process compare mean pooled gradient and
pooled B update against the token-weighted mean of the independently
computed client means and updates. Compare in FP64 for reporting only.
Both comparisons require max absolute difference <= 1e-5 and relative L2
<= 1e-4 (denominator max(reference norm, 1e-12)). Reject nonfinite or zero
pooled gradient, missing supervision, mutated A or any mutated base tensor.
No model weights or raw gradients may be written or exchanged.

This is numerical implementation equivalence on public data. It does not
test networks, useful model improvement, mobile feasibility or privacy.
