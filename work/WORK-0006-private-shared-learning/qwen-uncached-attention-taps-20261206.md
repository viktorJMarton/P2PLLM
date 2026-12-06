# WORK-0006: Full uncached layer-12 SDPA and output projection taps

Run `goal-qwen-uncached-attention-taps-20261206` on Linux CPU. Base
`dfd0241e604423ad50738e0706e87f7de9e438bf`.
The [previous crossed replay](qwen-cache-attention-cross-20261206.md) matched the
cached residual but missed the uncached residual on P at position 4. This run
checks the actual uncached graph, with cached-side exact code/scale bytes as
an additional independent pin for the replayed projections.

## Method and controls

- Trace the source of the layer-12 attention residual and the packed O linear
  by graph ownership and operand provenance. Tap incoming residual, Q/K/V after
  RoPE/grouped-head expansion as appropriate, the actual causal mask, raw
  activation before O quantization, O output and attention residual. The
  captured forward keeps its original logits first. Indexes are zero-based.
- Require executable-order equality of all 196 packed code/BF16-scale pairs
  and byte equality of the two FP32 sidecars. Require unchanged logits on both
  forced P/Q contexts and both A/B adapters, fresh A/B/A reopen, and bitwise
  equality of both residuals to the earlier independently pinned trace.
- Require an actual triangular five-query mask; compare independent same-source
  Q/K/V, standalone attention fed actual Q/K/V, standalone packed O fed actual
  pre-O, and their combinations. Report max absolute and RMS, including row 4
  separately from all rows. Buffers travel in subprocess pipes only.
- Reconnaissance failed twice before emission: the first ancestry match rejected the
  nominal pre-O operand; the second identified an intervening TorchAO
  dequantizer. The final gate explicitly traces the O quantize/dequantize
  operands and verifies the raw pre-O comes from SDPA, allowing layout
  materialization only. Both failures stopped before generating observations.

## Observed results

All controls above passed. The returned full program
`25e397caccfb0c44b2db4b3f729fb150ef671c16bec2b1cc2ed844e70008b897`
is 850,486,784 bytes. A/B/A compares in fresh processes; no claim of an
independent second export. The same isolated SDPA core with the *actual* Q/K/V
matched the entire actual pre-O bitwise on both P and Q. Likewise the verified
packed standalone O consumed the *actual* pre-O and matched full O and the
residual bitwise. Replaying both operators in sequence on the actual inputs was
also bitwise exact.

| Uncached synthetic context, row 4 | P max abs | Q max abs |
| --- | ---: | ---: |
| Reconstructed pre-O minus actual pre-O | 1.549721e-6 | 2.264977e-6 |
| O on reconstructed pre-O minus actual O | 0.001432270 | 8.344650e-7 |
| SDPA/O replay using actual Q/K/V minus actual O | 0 | 0 |

P's last-row O error increased almost 924-fold in the infinity norm. Q had a
slightly larger pre-O discrepancy without this amplification. The result
localizes the failed uncached reconstruction to sensitivity of the packed
projection to the small input difference, not disagreement between the isolated
and full SDPA kernels on identical inputs. It does **not** locate the first
upstream numerical difference, identify an individual activation code, or prove
that this one layer explains the overall cached/uncached logit gap. No
portability claim: still test the predeclared untouched R and a direct
single-code/margin counterfactual before altering a production kernel.

## Reproduction and limits

Use pinned `export-env/bin/python -I -B` with
`MALLOC_ARENA_MAX=2 MALLOC_TRIM_THRESHOLD_=65536` and
`tools/qwen_uncached_attention_taps.py --model-dir MODEL --params PARAMS
--uncached-reference FULL --traced-uncached RESIDUAL --traced-cached CACHE
--artifact-dir NEW-DIR --receipt NEW-JSON`. Reuse the pinned model, parameter
file and upstream artifact digests in the adjacent receipts. Final exit 0.
[Machine-readable receipt](qwen-uncached-attention-taps-20261206.json) aggregates
statistics only; original hidden tensors and logits are not retained.
No Android, independent peer, protected arithmetic, held-out quality,
production change, review or release acceptance.
