# Linux Qwen full-block boundary localization

WORK-0006. Run goal-qwen-full-boundaries-20261206. Parent
eec85ec647e6f1031b52c5600021640cd4bf4ae4. Compare the same fixed five-token
prefix, uncached execution, checkpoint, tied FP32 embedding/head, and two
synthetic adapter B payloads as the [earlier full-graph replay](qwen-full-block-split-20261206.md).
This is a numerical diagnostic for one pinned Linux fixture, not a parity,
quality, Android or learning gate.

## How to reproduce

Use the [locked Linux environment](linux-split-export-preflight-20261206.md)
and the exact prior full PTE and PTDs. The output directory must not exist.

    MALLOC_ARENA_MAX=2 MALLOC_TRIM_THRESHOLD_=65536 \
      python -I -B tools/qwen_full_boundary_control.py \
      --model-dir <pinned-local-qwen-snapshot> --params <pinned-executorch-config> \
      --baseline-dir <prior-full-artifact-directory> \
      --artifact-dir <new-private-probe-directory> --receipt <local-receipt.json>

Rebuild the TorchAO export from pinned safetensors. For each of 28 blocks,
find the two residual adds by requiring the exact block scope plus expected
attention/MLP inputs and residual-chain continuity. Allow only dtype/device/
shape-preserving identity conversions along that chain. Append those 56
existing tensor values to the strict FX graph's output tuple without replacing
any computation. Revalidate the export signature and compare original
TorchAO logits for both B payloads before and after the output-only edit.
Delegate the same 196 owned block weights to XNNPACK. Compare ordered packed
weight+scale fingerprints and exact sidecar file size/hash against the prior
PTE. Then require bitwise original logits plus deterministic taps for both
sidecars in fresh Linux processes. Only aggregate values reach the receipt;
internal public-fixture activations travel between test processes in memory,
not Git or persistent payload logs.

The aligned reference uses exact BF16-rounded weight scales in the same graph.
For each boundary and position, report maximum absolute error, RMS error,
reference RMS and RMS error divided by reference RMS (floored at 1e-8).
The pre-measurement 0.001 absolute and 0.001 scaled-RMS crossing thresholds
guide dissection; they are not operator acceptance bounds. Threshold crossing
is evidence about the first measured boundary crossing, not about the first
arithmetic operation that differed.

## Observed

The tapped PTE ran all 196 delegates with 25 distinct portable operators.
All 196 ordered packed filter/scale pairs and both 8,448-byte PTDs matched
the original artifact. The tapped program returned the original final logit
bytes for A and B in all four fresh processes (A/B/B/A); each arm's 56 taps
also repeated bitwise. TorchAO's pre/post-instrumentation logits matched
bitwise. The prior scale-aligned final max errors remained 1.04312 (A) and
1.34239 (B). Changing B left the first 54 residual taps bit-identical in
both implementations; divergence at those boundaries does not require
the synthetic adapter.

Selected absolute maxima for the hidden residual (zero-based blocks/tokens;
both A and B are identical at these taps):

| Boundary | Token 0 | Token 1 | Token 2 | Token 3 | Token 4 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0, after attention | 2.384e-6 | 1.073e-6 | 1.192e-6 | 9.537e-7 | 3.815e-6 |
| 0, after MLP | 2.861e-6 | 1.192e-6 | 1.669e-6 | 0.0006921 | 3.815e-6 |
| 1, after attention | 2.861e-6 | 1.192e-6 | 1.907e-6 | 0.0045972 | 0.0024299 |
| 1, after MLP | 2.384e-6 | 2.861e-6 | 3.815e-6 | 0.0215351 | 0.0311069 |

Tokens 3 and 4 first exceeded 0.001 scaled RMS after block 1 attention;
token 2 after block 12 MLP, and token 1 after block 15 MLP. Token 0
never exceeded this relative threshold; its maximum absolute deviation
passed 0.001 after block 2 MLP, which is why the two measures are reported
separately. The earliest prominent seed in the observed sequence is the
block 0 post-MLP residual for token 3; by the next attention residual,
both later positions have grown. This does not distinguish an MLP
implementation difference on identical inputs from sensitivity to tiny
inherited differences. It also does not prove that the token 4 deviation
comes from cross-token attention rather than its own Q/K/V arithmetic.

The final adapter perturbation (B−A) RMS disagreement becomes larger after
the last MLP versus after the last attention residual, on all four later
positions. Comparing a perturbation between implementations does not test
whether its quality improves. Keep the known exact-zero failure and
full-graph numerical discrepancy open; no Android/cache/learning/privacy
acceptance moved in this run.

A one-byte artifact was refused by the worker before loading (nonzero exit
and no output). See the [complete aggregate receipt](qwen-full-boundaries-20261206.json).

## Next discriminator

For block 0 MLP, replay gate/up projections, SiLU product and down projection
on identical post-attention residuals. Cross both implementations with each
backend's residual on the identical five-row shape; compare pre/post RMSNorm
and the qd8 min/max, distance to rounding boundaries and code changes.
Then repeat a focused block 1 attention factorization feeding only the
observed token 3 input perturbation into the common path. Swap token 3 K/V
and token 4 Q/K/V separately, holding other rows and mask constant; compare
their effects on token 4. Do not retain raw activations from these public
fixtures or treat the derivative test as a general model fix.
