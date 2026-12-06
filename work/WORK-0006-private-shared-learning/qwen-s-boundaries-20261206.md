# WORK-0006: Predeclared S contrast for the R residual trajectory

Run `goal-qwen-s-boundary-holdout-20261206`, parent
`eceb1f21cff6b1be5331967b9245c7ba780811bc`. The Math agent proposed S
`(17,117,1206,32,741)` before it ran, recorded at the previous meeting.
It swaps the first two synthetic token IDs of R but retains the suffix; it
is a nearby held-out contrast, not an independent sample from a population.

Use the same pinned ExecuTorch/XNNPACK runtime, cache/full tap and original
programs, arm A, exact PTE/PTD commitments and two fresh tapped processes.
Both duplicate contexts must be bitwise and every traced logit byte must
match its own untapped same-path output. No re-export or threshold edits.
For each metric separately, “first above” means first of 56 taps strictly
above 0.001, for each token position: max abs and RMS divided by uncached
row RMS (minimum denominator 1e-8). “Same pattern” compares both metrics
at all positions independently; it does not compare the underlying tensor
values or infer common mechanism.

| Position (zero-based) | First max-abs crossing | First scaled-RMS crossing |
| --- | --- | --- |
| 0 | None | None |
| 1 | Block 18 attention (0.00223470) | Block 19 attention (0.00288448) |
| 2 | Block 19 attention (0.03314805) | Block 19 attention (0.00230823) |
| 3 | Block 19 attention (0.02379560) | Block 19 attention (0.00195546) |
| 4 | Block 19 attention (0.02808762) | Block 19 attention (0.00167108) |

S does **not** repeat R's block-8 MLP → block-9 attention crossing
sequence. S's entering layer-12 max absolute gap is 1.91e-6 (R was
0.36612), yet final S logits still differ by 0.52250 max and 0.09381 RMS
across the full five rows. Only the absence of a threshold crossing at
position 0 matches across both metrics and both fixtures. This evidence
bounds the R diagnosis to the examined context; it does not refute R's
observed isolated MLP amplification or establish a cause for S.

Retain both fixtures as regression evidence. Test R's proposed block-9
causal relay separately; for S, establish native block-18 and block-19
attention anchors before any attribution. No baseline replacement.

This Linux result does not diagnose the origin of the upstream delta, read
delegate activation codes, test arm B, or prove reproducibility on Android.
Actual device quality and privacy remain open.

```sh
MALLOC_ARENA_MAX=2 MALLOC_TRIM_THRESHOLD_=65536 python -I -B \
  tools/qwen_r_boundary_localization.py --prefix s --model-dir MODEL --params PARAMS \
  --uncached-reference FULL_ORIGINAL --cached-reference CACHE_ORIGINAL \
  --traced-uncached FULL_BOUNDARIES --traced-cached CACHE_BOUNDARIES \
  --receipt NEW.json
```

[Aggregate receipt](qwen-s-boundaries-20261206.json). Live replay exit 0. Three focused contract tests and the workflow profile (195 tests, four skipped, exit 0) passed. No raw tensors retained.
