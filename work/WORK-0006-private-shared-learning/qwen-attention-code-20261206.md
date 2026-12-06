# WORK-0006: Layer-12 O dynamic-activation threshold

Linux CPU run `goal-qwen-attention-code-20261206` based on
`ad25a1693f13896e7e448826f2549ce1674d9b27`. No new full-model export.
The pinned actual uncached tap and original logits were replayed on the same
synthetic P/Q prefixes. The four isolated replay matrices matched executed
code/scale bytes. The separately quantized oracle O also matched packed bytes.

The actual P final-row difference from recomputing the pre-O input was
0.00143227. The modeled XNN qd8 (source formula, not runtime code readback)
changed one code in that row, channel 850. The int64 grouped-dot oracle
with BF16 scales predicted the full change within max 4.70e-8. Q changed no
modeled code; actual difference remained 8.34e-7.

**Discriminating negative control:** freezing the actual input row's original
quantizer parameters removed the modeled change. Substituting only the
natural reconstructed value of channel 850 also caused no modeled change
and exactly zero packed O difference. The natural scale shifts by 9.31e-9
at position 4 (zero point and extremum indices unchanged); this cannot be
explained as an isolated activation coordinate crossing a fixed scale.
The initial stricter swap experiment stopped on that failed assumption.

**Independent intervention:** set the same non-extreme channel on opposite
sides of its modeled half-step using two bounded FP32 values. These new arms
share an exact scale and zero point, and only one modeled code flips. Actual
packed O changes by 0.00143214; neighbors remain bitwise equal. The weight
column predicts the change within 3.04e-8. The signed counterfactual matches
the natural jump within 1.073e-6; unlike the frozen natural swap, it actually
crosses the threshold. This explains the measured P O amplification under
these controls, not upstream drift or the whole cached/full-logit discrepancy.

Reproduce with pinned export environment and
`python -I -B tools/qwen_attention_code_control.py --model-dir MODEL --params PARAMS
--uncached-reference FULL --traced-uncached O_TAPS --traced-cached CACHE_TAPS
--receipt NEW.json`. Final exit 0.
[Machine-readable aggregate](qwen-attention-code-20261206.json). Tensors and
logits travel only in subprocess pipes, never in the evidence. R was not used;
the predeclared untouched R is the next check, without threshold refitting.
No Android, independent peer, protected arithmetic, review, product or release claim.
