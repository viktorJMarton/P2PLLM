# WORK-0006: Tap native cached R block-9 attention operands

Run `goal-qwen-r-cached-attention-row0-20261206`, parent
`65554b03ec39c50026577f2fa0d1f06ba530037f`. Pinned Linux CPU
ExecuTorch/XNNPACK, forced synthetic R, arm A, cached route only. This
is the counterpart to the [uncached operand probe](qwen-r-attention-row0-20261206.md),
not a relaxation of the [whole-replay gate](qwen-r-attention-seed-20261206.md).

The new outputs are the real Q/K/V after GQA layout, the exact 16-slot
mask, pre-O, O, residual input and residual. One fresh cached method consumes the five
fixed tokens in order with explicit positions, copying all outputs before
advancing each step. A second fresh worker must repeat the whole witness byte-for-byte; both original
taps and the archived logits are independent anchors. Compare all
196 ordered executed cached packs and both PTD hashes. Retain the
pinned compact shape and weights and report each downstream stage
from its own actual inputs. Change only masked K/V slots to test that
the isolated SDPA respects the real mask.

## Observed

The final serial run exited 0. Both fresh raw tapes matched; original
cached logits, archived taps 17/18, all 196 executed ordered packs, both
PTDs and five causal masks bound the result. Across the five positions,
the maximum absolute error is 0 for each of:

- Native Q/K/V/mask → compact SDPA pre-O.
- Native pre-O → compact packed O.
- Native O plus native residual input → native residual.
- The attention replay with alternate nonzero values in masked K/V slots.

The original compact-input reconstruction residual discrepancy is unchanged:
row-0 max 6.103515625e-5, exceeding the frozen 5e-5 gate. Using actual
operands removes that gap in this stage comparison; the exact origin of
the cached compact operand error was not located. Iterations 41 and 42
now provide separate native-operand baseline controls for the same
synthetic R. They do not prove which native K/V slot caused the later
cached-vs-uncached gap. No donor swap, cache fix, Android or product
test was run.

The initial attempt still selected the uncached SDPA owner and stopped
at capture (`ValueError`). The overlapping corrected attempt was killed
(exit 137, no receipt). Only the corrected serial run produced the
receipt below. Workflow profile: 205 tests, four skipped, exit 0.
Independent review remains open.

Reproduce with unchanged pinned export environment and archived artifacts:

```sh
MALLOC_ARENA_MAX=2 MALLOC_TRIM_THRESHOLD_=65536 python -I -B \
  tools/qwen_r_cached_attention_row0.py --model-dir MODEL --params PARAMS \
  --cached-reference ORIGINAL_CACHED --traced-cached CACHE_BOUNDARIES \
  --receipt NEW.json
```

[Aggregate receipt](qwen-r-cached-attention-row0-20261206.json). No raw
tensors or model bytes are retained. No Android execution, privacy
approval, answer-quality test or release claim.
