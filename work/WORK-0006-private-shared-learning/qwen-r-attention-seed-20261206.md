# WORK-0006: Exchange the entering block-9 row 2 on synthetic R

Run `goal-qwen-r-attention-seed-20261206`, parent
`d03b2e1115b5b4bfcc563bb702a00c328ffc4383`. Pinned Linux CPU
ExecuTorch/XNNPACK, forced five-token synthetic R, arm A. The archived
cached and uncached programs had to reproduce their duplicate contexts,
logit digests and complete trace digests. Tap 17 is the block-9
attention input and tap 18 is the post-attention residual, zero-based.
Match the block-9 Q/K/V/O executed packed entries `63:67` in both full
archives and the compact one- and five-row projection exports.

At a fixed recipient route, keep all token positions and other residual
rows unchanged. Replay both natural routes before replacing precisely row
2 with the other route's observed input, once in each direction. The
five-row SDPA uses a triangular mask; one-row SDPA uses the corresponding
prefix mask at each actual query position and updates the indexed cache
in order. O projection retains the full five rows on the batch route and
one row on the cached route. Each identity exchange must reproduce the
natural replay bitwise and rows 0/1 must be unchanged under substitution.
Reject causal interpretation unless each natural replay agrees with its
archived output within 5e-5 max absolute across all rows.

## What ran, and where it stopped

Both natural archived routes and four ordered packed pairs matched their
bindings. Each identity replay passed bitwise. Native row 3 and row 4
post-attention gaps were 0.014842927 and 0.012278605. The compact replay's
per-route maximum error on those two rows was below 1e-6. However row 0 had
the **same 6.103515625e-5 maximum replay error** on both routes, above the
predeclared all-row 5e-5 threshold:

| Route | Row 0 | Row 1 | Row 2 | Row 3 | Row 4 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Cached | 6.1035e-5 | 2.3842e-7 | 1.6689e-6 | 4.7684e-7 | 4.7684e-7 |
| Uncached | 6.1035e-5 | 2.3842e-7 | 9.5367e-7 | 9.5367e-7 | 7.1526e-7 |

The probe stopped before forward/reverse substitution as intended. It did
not relax the gate, discard row 0, or establish that row 2 caused the
difference. Next capture the actual row-0 pre-O and post-O stages at
block 9 in both pinned routes to localize this common error, or use
whole-graph residual intervention that preserves native no-op outputs
and all 196 executed weight commitments. Independent review remains open.

Reproduce with unchanged pinned export environment and archived artifacts:

```sh
MALLOC_ARENA_MAX=2 MALLOC_TRIM_THRESHOLD_=65536 python -I -B \
  tools/qwen_r_attention_seed.py --model-dir MODEL --params PARAMS \
  --traced-uncached FULL_BOUNDARIES --traced-cached CACHE_BOUNDARIES \
  --receipt NEW.json
```

[Aggregate receipt](qwen-r-attention-seed-20261206.json). No tensor or
model bytes were retained in the repository. This is not a cache patch,
Android test, answer-quality test, or adapter-privacy proof.
