# Masked FP32 Freeze-A weighting and delayed merge

WORK-0006, G118, run `goal-freeze-a-masked-fp32-20261208`, source parent
`ea152b8655f1768c6b06c789201397cf8b18b998`. Physical Android and separate
private-LAN peers are not available in this run.

The [older exact arithmetic fixture](../../tools/check_freeze_a_pooled.py)
demonstrated synchronization under exact arithmetic; this check exercises
**real pinned Torch CPU FP32 autodiff**, unequal valid-target counts, and
the same reduction helper now used by the local Qwen child-pipe replay.
It implements the exact independent Math fixture recorded at G117. The
helper preserves the previous FP32 accumulation order, rejects zero or
non-integer counts, and is only for trusted local experiments. Shape and
finite-byte checks remain in the Qwen caller.

The scalar synthetic adapter freezes A=1 and starts B=0. Plain SGD uses
eta=1/4 on the average half-squared loss over valid targets. Worker 1
has one valid (feature, label) pair (1,-4) and Worker 2 has three copies
of (2,2). There are three extra ignored positions, with two distinct
padded widths. A control replaces only ignored labels with NaN, then
filters them **before** arithmetic. This is a label-mask check, not an
assertion about changing attended input tokens.

| Test | Exact observed result |
| --- | ---: |
| Initial local mean gradients | +4 and -4 |
| Weighted one-step merge and pooled one-step update | 1/2 |
| Two local steps, individual B parameters | -7/4 and 1 |
| Target-weighted merge after two local steps | 5/16 |
| Two pooled steps or two per-step synchronized rounds | 19/32 |
| Wrong equal-worker mean after two local steps | -3/8 |
| Pooled minus delayed merge | 9/32 |

Both two-step arms evaluate eight valid targets. A separate exact pooled
normal equation independently yields curvature 13/4 and mean xy=2.
After synchronization, each gradient uses the same starting checkpoint;
after separate local steps, different curvature and divergent checkpoints
change the result. Reversing worker order yields the same value **for this
exact binary-representable fixture**, not for arbitrary FP32 tensors.
The all-masked worker and a deliberately wrong count were rejected in
the trusted control. Two pinned CPU invocations produced byte-identical
scalar reports.

```sh
"$PINNED_PYTHON" -I -B tools/check_freeze_a_torch_masked.py
python3 -m unittest discover -s tests -p test_freeze_a_tensor_mean.py -v
```

This does not show improvement on held-out Hungarian or English inputs,
does not validate remote counts, and provides no privacy or device proof.
No adapter is activated, released or transferred across a network.

## Regression on the existing public Qwen path

The actual pinned Linux Qwen child-pipe experiment was replayed through
the shared reducer. Both separate public-train-only workers again emitted
one 8192-byte local frame, each matching its existing digest and its
28-exposure receipt. The merged digest remained
`ff17d3ab570475e20ae8928a1010c75cc21835ef098e6220baee8fc8223e7fdf`.
This is a fixed historical-preservation check, not an actual unequal-Qwen
training or new model-quality result. The public dataset revision, Qwen
model, recipe, and comparison remained unchanged. No dev/test rows were
read and no adapter bytes were saved as files. See the combined
[scalar and hash receipt](freeze-a-masked-fp32-20261208.json) and the
[existing reproducibility command](qwen-freeze-a-local-pipe-20261208.md).

Next useful distinguishing test is a separately frozen **public**
unequal-valid-target Qwen one-step comparison with an independent pooled
loss and preset numerical criteria; do not interpret this scalar fixture
as sufficient for a network update or activation.
