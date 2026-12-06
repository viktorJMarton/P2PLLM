# WORK-0006: Where cached and uncached Qwen start to diverge

Run `goal-qwen-cached-boundaries-20261206` on Linux CPU. Base
`c23d9a5edd308e18962b392ca8331ffc7f095dbe`. Work in progress;
this probe does not change the app or the chosen model.

## Matched comparison

The [one-token cached split probe](qwen-full-cached-split-20261206.md)
found an input-dependent full-logit mismatch despite the same 196 packed
weight codes/scales and sidecars. Keep the two original contexts (P and Q)
with the same final three tokens. P has a mismatch from position one,
whereas Q is almost exact; compare both rather than extrapolating from P.

Append the two existing residuals per layer as user outputs, without
inserting numerical operations or editing any layer. The earlier tapped
five-token PTE already provides the uncached half of this comparison.
A tap export is usable only if the two arms' final logits for both contexts
are bitwise identical to the separate original artifact for its runtime
mode, and the 196 executed ordered code/scale pairs and sidecar bytes match.
Verify A after B in another process. Do not retain or commit raw tensors.

Record peak absolute and RMS error across 1024 residual channels and the
RMS relative to the uncached row for each of the 56 boundaries. Report the
first crossing of the preexisting 0.001 triage markers (not an acceptance
test) and exact early values in both arms. A tap can localize differences
but cannot identify mask, KV arithmetic or packed-kernel cause on its own.

## Reproduce

Use the hash-pinned local export runtime and artifacts produced by the
earlier fixed five-token experiment. No model or asset is downloaded.
A full reference invocation is:

```text
python -I -B tools/qwen_cached_boundary_control.py --model-dir MODEL --params PARAMS \
  --uncached-reference UNINSTRUMENTED_UNCACHED --traced-uncached TRACED_UNCACHED \
  --artifact-dir NEW_CACHED_TAPS --receipt NEW_RECEIPT.json
```

All inputs are fixed public token fixtures and synthetic sidecars.
No Android, independent peer, network, privacy, held-out quality, or
release acceptance is inferred.

## Result

The separate cached-tap build emitted an 850,494,592-byte PTE
(`67dd5eef74460d9bbc29a7dabe47c81cdd51f5a4061bd9f6837c01d5b3e7d31a`).
The uninstrumented final logits matched bitwise for cached and uncached A/B
on both contexts. All three inspected programs had identical 196 executed
packed code/scale pairs in order and the exact two original sidecars. In
fresh cached A/B/A the entire reopened A trace was bitwise identical.
A staged execution used the same exported capture/transform and comparison
functions with separate exporter and replay processes.

Layer and position numbers below are zero-based. The 0.001 max-absolute
threshold was first crossed at:

| P position | Individual arms, first crossing | Paired B−A, first crossing |
| --- | --- | --- |
| 0 | none | none |
| 1 | layer 23 attention, 0.00411797 | layer 27 attention, 0.02477264 |
| 2 | layer 24 attention, 0.04577255 | layer 27 attention, 0.00614548 |
| 3 | layer 24 attention, 0.07147229 | layer 27 attention, 0.01491928 |
| 4 | layer 12 attention, 0.00143230 | layer 27 attention, 0.01079082 |

At P position 1, **both block-0 residuals were bitwise identical**; the
first nonzero difference was only 1.19e-7 at layer 1 attention. It remained
below 4.58e-5 through layer 22 MLP, then rose to 0.004118 after layer 23
attention and to 0.10625 after its MLP. The maximum absolute residual
difference across all Q positions, arms and paired effects stayed below
0.000153, never crossing the triage marker.

The first prominent cached/uncached difference is **not** the previously
reported block-0 PTE-versus-TorchAO residual: that comparison used a
different pair of backends. Here the earlier visible discrepancy is the
layer-12 attention residual at the final token of P; position 1 has a
separate late jump. Rounding, cache state and kernel path are still distinct
hypotheses. Prioritize a matched-input reconstruction at layer 12,
including position-4 Q against the exact five causal K/V rows, before
attempting changes. No substitution or accuracy fix is proposed.
[Machine-readable metrics](qwen-cached-boundaries-20261206.json).
