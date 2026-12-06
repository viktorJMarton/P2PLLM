# WORK-0006: Signed exchange of native R block-9 K/V slot 2

Run `goal-qwen-r-attention-kv-exchange-20261206`, parent
`ff96989419ab69f55aad164fbf6fae541a840196`. Scope is synthetic forced R,
pinned Linux CPU, arm A, one isolated attention block. This does not
replace the earlier failed compact residual reconstruction check.

Regenerate the two validated native operand tap programs **serially**
with `tools/qwen_r_attention_witness.py --route cached|uncached` in the
pinned export environment, each to an empty artifact location. Use its
`--model-dir MODEL --params PARAMS --artifact-dir OUTPUT` options.
Before use require the exact PTE and both PTD digests and complete runtime
tape hashes from the earlier independently bound receipts. No new prompt,
sample, checkpoint, mask, quantization or optimization setting is used.

Exchange *position* 2 on the K/V axis, across all repeated GQA copies,
after the native RoPE/layout steps. Verify those copies and that the
native cached slot does not drift through steps 2–4. Hold Q, all other
slots, native masks/positions, per-route geometry, packed O projection and
residual inputs fixed. Verify actual baseline for each stage, an own-slot
sham, two nonzero masked fills, and unchanged earlier rows under both
donor directions. On the uncached route the filler negative uses the
matching one-query five-key control; the actual uncached exchange uses
the original five-query geometry.

Use paired K-only, V-only and combined substitutions and record each
response as a **signed vector** before reduction. Interaction is combined
minus the individual deltas. Compare each change with the natural signed
route difference on rows 3/4; report maximum error, RMS error, and signed
projection onto the target difference. A projection of 1 alone is not
exact recovery; also inspect the residual error and remaining shape.
A single synthetic prefix cannot support a population claim.

## Observed on the fixed R witness

Both regenerated binaries/sidecars and full operand tapes matched their
published digests exactly. All native-stage, self-sham, two filler, GQA,
cache-slot and earlier-row negative checks passed. The ordinary cached vs
uncached maximum residual differences at rows 3/4 were 0.014842927 and
0.012278605. Swapping both K and V at position 2 nearly reproduced the
entire signed late residual change in each receiving route without
touching its other inputs.

| Swap / receiving route | Residual error vs the natural signed change, rows 3 / 4 | Signed projection, rows 3 / 4 |
| --- | ---: | ---: |
| Both / cached | 7.153e-7 / 2.384e-7 | 1.00000288 / 0.99999957 |
| Both / uncached | 9.537e-7 / 2.384e-7 | 1.00000253 / 0.99999941 |
| K only / cached | 0.0169373 / 0.0110088 | 0.1213 / 0.1260 |
| K only / uncached | 0.0140765 / 0.0130324 | 0.1729 / 0.1335 |
| V only / cached | 0.0082346 / 0.0057202 | 0.8271 / 0.8665 |
| V only / uncached | 0.0131578 / 0.0061321 | 0.8787 / 0.8740 |

The V-only response is better aligned but not a sufficient replacement.
The maximum joint-vs-additive interaction is about 0.000249 / 0.000106
pre-O and 0.01518 / 0.00714 in the residual, depending only slightly on
direction for these maxima. This establishes local propagation via the
K/V slot on R. It does not show where that slot difference was initially
created, prove the O stage's exact nonlinear mechanism, or predict
quality/final logits. The original reconstructed-operand replay gate
remains unchanged. Next freeze independent input contrasts before any
broader numerical change; keep physical Android/device work separate.

The live experiment exited 0; workflow profile ran 209 tests (4 skipped).
Independent exact-revision review remains open.

```sh
MALLOC_ARENA_MAX=2 MALLOC_TRIM_THRESHOLD_=65536 python -I -B \
  tools/qwen_r_attention_kv_exchange.py --model-dir MODEL --params PARAMS \
  --traced-cached CACHE_BOUNDARIES --cached-witness CACHED_OPERANDS \
  --uncached-witness UNCACHED_OPERANDS --receipt NEW.json
```

[Aggregate receipt](qwen-r-attention-kv-exchange-20261206.json). No raw
model/operand bytes were committed. No full-graph intervention, Android
measurement, model-quality, privacy or availability claim.
