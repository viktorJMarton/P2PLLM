# WORK-0006: Predeclared R holdout for layer-12 packed O

Linux CPU run `goal-qwen-attention-r-holdout-20261206`, parent
`50bae25308c3e8d9f45f20c32b00b9aed934c042`. The P/Q controls and their
packed O jumps were reproduced before interpreting R. R was
`(117,17,1206,32,741)`, declared before this run. Reused the previously
pinned four runtime artifacts and original sidecars. This new check used
only **arm A**: duplicate R contexts matched bitwise and original untraced
cached/uncached logits were preserved. No new R result for B/A reopen is
claimed. The reconstructed projection matched exact archived executed packed
bytes and the actual uncached O outputs. No tensor bytes were retained.

| Frozen diagnostic | Observed |
| --- | ---: |
| R raw cached vs uncached residual entering layer 12, max abs | 0.3661213 |
| R raw entering residual RMS | 0.03009575 |
| R cached vs uncached layer-12 post-attention residual, row 4 max abs | 0.3315697 |
| R cached vs uncached logits, max abs across all five rows | 0.7900629 |
| R same-input uncached O reconstruction residual, row 4 max abs | 1.013279e-6 |
| R modeled O activation-code changes in that row | 0 |
| R grouped code-model vs measured O difference max error | 5.008838e-8 |

The predeclared .001 gate is max absolute in the local O comparison, not
scaled RMS or a quality threshold. The targeted R O signal is below that
floor and carries no positive or falsifying transfer evidence. **R itself
is not globally quiet**: the broader discrepancy is already large on input
to layer 12 and must first be localized upstream. It is not explained by
the local P O threshold reconstruction. The P anchor remains 0.00143227
with a modeled code transition; Q remains quiet. The machine receipt's
`repeat_reconstruction_gate` field labels a diagnostic value only; repeated R
taps were checked bitwise, not with that numeric tolerance.

Reproduce with pinned environment:
`python -I -B tools/qwen_attention_r_holdout.py --model-dir MODEL --params PARAMS
--uncached-reference FULL --cached-reference CACHE --traced-uncached O_TAPS
--traced-cached CACHE_TAPS --receipt NEW.json`. Final exit 0.
[Aggregate evidence](qwen-attention-r-holdout-20261206.json).
No Android, independent peer, protected arithmetic, review, product or
release acceptance. Next reuse the existing 56 cached/uncached boundary
taps on R to find the first above-floor boundary before any new arithmetic
change; decouple the Android gate and test a physical device only with
authorized access.
