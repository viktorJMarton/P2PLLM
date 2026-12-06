# WORK-0006: Full Linux Qwen one-token cached split probe

Run `goal-qwen-full-cached-split-20261206`; base `9e764b1c9c15963e824186207a945541602e554b`.
This is a fixed synthetic CPU experiment, not a model, Android,
privacy or release acceptance change.

## Frozen comparison

- The checkpoint, export/runtime lock and 28-layer topology are unchanged.
  The candidate captures the pinned non-fused KV-cache path with one fixed
  `[1, 1]` token input, an explicit `[1]` position input, and context limit 16.
  It keeps tied FP32 embedding/output and targets the same 196 XNNPACK
  dynamically quantized block matrices, with only fixture B external.
- Reuse the [previous fixed five-token artifact](qwen-full-block-split-20261206.md)
  as the uncached comparator. Compare the ordered executed packed codes and
  BF16 scales by digest, and require byte equality of the two PTDs.
- Two fixed five-token sequences differ in their first two tokens and share
  the final three. Each cached call copies its output before the runtime
  can reuse output memory. Compare all vocabulary logits at each position,
  per arm and for paired `B - A`; top-1 agreement is reported separately.
- A/B/A reopen occurs in separate runtime processes. Within a process, replay
  the second context by overwriting positions from zero. Compare it to a
  fresh process with that context. As a sensitivity control, intentionally
  keep the first context's first two cached slots and feed only the shared
  suffix: it must match the old context and differ from the fresh context
  above the frozen signal floor. This is diagnostic misuse of local synthetic
  state, not a test of a production stale-handle guard.

## Reproduce

Use the existing pinned local interpreter/lock and previously verified
uncached artifact directory. No artifact or model download happens in the
probe.

```text
python -I -B tools/qwen_full_cached_split_probe.py \
  --model-dir MODEL --params PARAMS --reference UNCACHED_ARTIFACT \
  --artifact-dir NEW_CACHED_ARTIFACT --receipt NEW_RECEIPT.json
```

Metrics on the two synthetic prefixes cannot establish numerical acceptance
for the model, token generation quality/speed, or cache correctness on a real
Android app. Product use requires a verified session and adapter identity
binding, reset behavior and representative device measurements.

## Result and disposition

The full 28-layer one-token PTE ran on Linux with 196 executed weight
code/scale pairs in the same order and with the exact two existing
8,448-byte PTDs. Fresh A/B/A restored A bitwise; rewriting the second context
on an existing method matched it in a fresh process bitwise. Leaving the
old prefix produced the old result bitwise. Against a clean second context,
this stale prefix moved the three shared-suffix logit vectors by 6.8592,
5.7338 and 6.6563 maximum absolute units, respectively. B-minus-A was
nonzero on both contexts (maximum absolute 0.6745 and 3.0240).

Matching packed weight bytes did **not** make cached and uncached numerics
equivalent. On prefix P the largest absolute differences were 0.7455 for A
and 0.7942 for B, and paired B-minus-A differed by up to 0.4109. Prefix Q
stayed under 1.82e-5 even for the paired comparison. All 20 top-1 comparisons
agreed, but these two inputs are not a quality evaluation. The result does
not isolate cache arithmetic from one-token vs five-token kernel geometry.
Retain the uncached baseline; do not promote this candidate.

An exploratory run and a separate run of the committed entry point produced
identical PTE/PTD hashes, bitwise output hashes, and all reported non-timing
comparison metrics. The Linux PTE was 850,491,264 bytes.

The export graph included 56 cache buffers. The initial Torch export
signature reported zero explicit buffer-mutation outputs; the ExecuTorch
emitter recognized in-graph mutation, and the old-prefix intervention
demonstrates runtime state. No assumed reset beyond the measured
position-zero rewrite and fresh process. Cache contents, token logits and
model artifacts were not committed. See the [sanitized receipt](qwen-full-cached-split-20261206.json).

Next: find the first divergence on prefix P while also carrying prefix Q as
a near-exact negative control. Use a matched one-token vs five-token
same-input projection replay and an independent identical-Q/K/V causal
attention check to distinguish quantized geometry from mask/KV indexing.
Separately verify app-layer cache lifecycle and an actual Android run.
