# Linux Qwen full-model intervention on a single early residual row

WORK-0006. Run goal-qwen-full-seed-intervention-20261206. Parent
3580b9d2ca7e7ff9ad8e06977fb1df9fa620b1ff. This is a causal intervention on one
fixed five-token Linux trace with the same two synthetic B sidecars and the
BF16-scale-aligned reference. It is not a deployable fix, cache test, release,
mobile test or privacy/learning acceptance.

## Reproduction and safeguards

Use the [locked Linux environment](linux-split-export-preflight-20261206.md)
and [digest-bound prior tapped artifact](qwen-full-boundaries-20261206.md).
The private artifact directory must not already exist. Run:

    MALLOC_ARENA_MAX=2 MALLOC_TRIM_THRESHOLD_=65536 \
      python -I -B tools/qwen_full_seed_intervention.py \
      --model-dir <pinned-local-qwen-snapshot> --params <pinned-executorch-config> \
      --tapped-dir <prior-private-tapped-artifact> \
      --artifact-dir <new-private-probe-directory> --receipt <local-receipt.json>

Select exactly the block-0 post-MLP residual in the strict captured FX graph,
by matching the original residual operand chain. Expose a same-shaped FP32
replacement and a bool row mask as two additional local runtime inputs.
Insert a true select operation, not a floating add/subtract approximation.
Keep distinct raw and selected residual taps plus the next attention/MLP
residuals. Every stage uses the same fixed teacher-forced tokens, positions,
attention mask, shape, scales and sidecar, with no KV cache. The only persisted
results are aggregate metrics and artifact hashes; the known public-fixture
intermediate tensors travel solely in memory between local processes.

Compare both directions: substitute the aligned reference's block-0 token-3
row into native ExecuTorch and substitute the native row into the reference.
Also select a future row (token 4) and confirm that rows before each
intervention do not change. Check that selecting the implementation's own
row is bitwise identical to selecting no row. Verify unchanged original A/B
logit hashes under a false mask, two next-block native residual taps and
original block-0 native tap, the 196 executed ordered packed weight/scale
fingerprints and both sidecar digests. Native A/B/A reopens are independent.

Define baseline error d = native − aligned reference, and for each one-sided
intervention report response vectors in the same orientation as d. Report
remaining max/RMS by position, directional gain and RMS suppression
1 − RMS(remaining)/RMS(d). Suppression can be negative and is not explained
variance; do not report the ratio for negligible baseline signal. Also
compare the two implementations' B−A effect and top-1 agreement without
substituting any sampled continuation.

## Observed: a large early effect, but only a partial final correction

False-mask runs reproduced both original full-model logits bitwise and
the original early native taps. The new PTE preserved all 196 executed
ordered packed filter/scale pairs and both original sidecars. Native A
reopened after B with every intervention result identical. Self-patching
was bitwise identical to no patch in both backends. Applying either mask
left earlier tokens bit-identical throughout each measured path.

Replacing **only token 3** almost eliminated the discrepant next-block
attention residual at both affected positions, regardless of adapter:
the max change between backends dropped from 0.004597/0.002430 at tokens
3/4 to at most 4e-6, suppressing more than 99.96% of the RMS discrepancy.
The reverse patch also suppressed more than 99.96%, and the next MLP
showed more than 99.99% RMS suppression in both directions. The small
token-4-only control left the earlier outputs unchanged and did not
produce a comparable next-block correction. This is causal evidence on
the fixed trace that the one early row contributes to an error at a
later position, not merely a correlation across model layers.

The table reports final logits, patched native compared with the
unpatched aligned reference. Positions are zero-based, and A/B are
the two synthetic B sidecars in the same graph.

| Final logit comparison | Token 3 RMS before → after | Token 4 RMS before → after | Largest absolute gap, all tokens |
| --- | ---: | ---: | ---: |
| A | 0.15664 → 0.11406 (−27.2%) | 0.21772 → 0.20847 (−4.2%) | 1.04312 → 0.97920 |
| B | 0.13835 → 0.11426 (−17.4%) | 0.24082 → 0.16790 (−30.3%) | 1.34239 → 0.87468 |
| B−A effect | 0.08551 → 0.06798 (−20.5%) | 0.20566 → 0.17353 (−15.6%) | 0.66129 → 0.56647 |

The reverse intervention (native row replacing reference row) also
reduced comparison RMS, but by different amounts: A positions 3/4
−27.4%/−28.1%, B −21.8%/−21.9%. Therefore propagation depends on the
backend/suffix path. Errors for positions 1 and 2 were not reduced,
all 5 top-1 decisions were already equal on this fixed fixture, and
large final residuals remain. Replacing only the later control row on the
native path worsened its token-4 RMS by about 5.8% (A) or 5.9% (B).
Neither a top-1 quality gain nor whole-model parity follows from this patch.

This test inserts a reference activation that a deployed runtime would
not have. It measures the consequence of eliminating a particular
difference; it is **not** a proposed patch. A production candidate must
be bench-tested as a self-contained arithmetic choice against the pinned
packed baseline, resource and quality measurements, and real-device
criteria. Exact-zero and cache lifecycle failures remain separately open.

[Complete aggregate receipt](qwen-full-seed-intervention-20261206.json).

Two separate exports and fresh-process runs reproduced every shared
receipt field, including the PTE SHA and all numerical metrics. The second
also checked the portable selection operator, exactly three serialized
method inputs, and two distinct finite replacements with the mask off.
The focused synthetic export test passed on the pinned export runtime.
