# WORK-0006: Localize the cached R residual gap

Run `goal-qwen-r-boundary-localization-20261206`, parent
`9ab332c778c371b89c3a58d400c7f92de3610cfd`. Pinned ExecuTorch/XNNPACK,
Linux CPU, predeclared synthetic R `(117,17,1206,32,741)`, arm A only.
Reused the archived 56-boundary graphs and both original untapped programs.
Every executed PTE and PTD is size/hash checked before load. Two duplicate
contexts and two fresh tapped processes per path agree bitwise; tapped logits
match their respective untapped logits. The published layer-12 incoming,
post-attention and final-logit R gaps must all reproduce exactly. No new
graph export or quantization change is performed.

| Token position (zero-based) | First crossing in both metrics | Max abs | Scaled RMS |
| --- | --- | ---: | ---: |
| 0 and 1 | No crossing across all 56 taps | — | — |
| 2 | Block 8 MLP residual | 0.03188705 | 0.00505533 |
| 3 | Block 9 attention residual | 0.01484293 | 0.00534677 |
| 4 | Block 9 attention residual | 0.01227861 | 0.00414394 |

For position 2 a small nonzero delta already exists at block 0 attention
(max 6.56e-7). Its first large divergence is directly upstream of the
other two later positions' crossings. The last-position residual eventually
reaches max abs 6.01447 at the block 27 MLP tap; final logits max abs is
0.790063 across all rows, a different output scale. Next split fixed
block-8 MLP inputs from arithmetic, then test whether the row-2 change
accounts for the block-9 late-position attention discrepancies. Compare
same-input down replay and a single-row cached/uncached swap against sham
and reverse controls; do not infer R uses P's layer-12 O mechanism.

These are first **observed** crossings of the separate fixed `0.001` gates
(max absolute and RMS divided by uncached RMS), not a claim that the
previous tap is byte-identical or that the first crossing is the cause.
No A/B/A sidecar experiment, causal intervention, Android run, quality
improvement, privacy approval or product acceptance is claimed.

Reproduce with the pinned export environment and the same archived
artifacts, using a fresh receipt path:

```sh
MALLOC_ARENA_MAX=2 MALLOC_TRIM_THRESHOLD_=65536 python -I -B \
  tools/qwen_r_boundary_localization.py --model-dir MODEL --params PARAMS \
  --uncached-reference FULL_ORIGINAL --cached-reference CACHE_ORIGINAL \
  --traced-uncached FULL_BOUNDARIES --traced-cached CACHE_BOUNDARIES \
  --receipt NEW.json
```

[Aggregate receipt](qwen-r-boundaries-20261206.json). Exit 0. All four wire-format tests passed; the workflow
profile ran 189 tests, 4 skipped, exit 0. Only numerical summaries and hashes persisted; no tensor or model bytes enter this commit.
