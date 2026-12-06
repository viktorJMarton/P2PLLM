# Linux Qwen full-block 8da4w split artifact

WORK-0006 public/synthetic host fixture. This is a fixed five-token, batch-1,
uncached full Qwen forward. It covers the actual 28 transformer blocks, not
an isolated projection. Target 8da4w group 128 for the seven linears in each
block; retain the shared embedding/output matrix and portable non-block
operations in FP32 to isolate external-data integration. This is not the final
compact mobile export recipe.

## Artifact and execution checks

Reuse the [pinned FP32 preflight](qwen-full-graph-preflight-20261206.md) for
strictly verified safetensors, Linux dependency closure, the Qwen config and
the project-owned additive adapter wrapper. Quantization selects exactly
196 known block module names; XNNPACK selection accepts only dynamic-quantized
linears with a matching graph-signature weight origin. No broad second FP32
pass and no upstream adapter checkpoint loader. The external data name is
`layers.27.attention.wo.adapter_b` (FP32, 1024×2); the frozen A is part of the
model, not part of the sidecar. Verify both PTD layouts and their exact B
payloads before invoking the runtime.

```sh
timeout 420 "$EXPORT_VENV/bin/python" -I -B tools/qwen_full_split_block_probe.py \
  --model-dir "$PINNED_QWEN_DIR" --params "$PINNED_EXECUTORCH_QWEN_PARAMS" \
  --artifact-dir "$NEW_PRIVATE_ARTIFACT_DIR" --receipt "$NEW_RECEIPT"
```

The first PTD is emitted with the PTE; the second PTD is independently
serialized with the identical single named layout. Do not re-export the
foundation to change the adapter. Verify each artifact by streaming SHA-256
before use. Keep the PTE/PTDs local to the private experiment, not in Git.
The three child processes consume only model files created under the same
controlled private scratch directory. The digests bind this experiment,
not an externally authorized manifest or a peer's identity.

A/B/A evaluates all 759,680 FP32 logits per arm on the identical five-token
fixture. Require finite values, bitwise A restoration, and a synthetic B
signal of at least 0.001. This is a plumbing check, not a quality test,
cross-backend accuracy acceptance, protected learning, or crash-safe
persistent activation. Preserve the earlier single-projection exact-zero
failure separately.

## Observed

The first full Linux build emitted one 850,485,632-byte PTE
(`4c2afed5f809cc9338ccf309404e4ba94c5338cfbe935e25cfb531a3e87d3905`)
and two 8,448-byte PTDs. The 196 selected block weights matched one
XNNPACK delegate call each; the rest of the graph contained 25 distinct
portable operators. The same file passed A→B→A in three fresh processes
with exact A restoration. B changed some full-model logits by up to
0.625372. A wrong expected sidecar digest was rejected before native load,
with no logits returned. This integrity control is not a signed activation
policy.

The next device-facing steps are to measure an embedding/output
compression choice and the separately pinned cached decode path,
then test actual Android startup, cache reset and restart. A fixed
non-cache Linux program, no matter its artifact evidence, cannot
exercise those lifecycles or approve any user-derived data for P2P.

The stricter repeat admitted exactly the 196 pinned weight FQNs, verified
the frozen A bytes internally, and reproduced the PTE, both PTDs, and both
output hashes exactly. The concurrent repeat initially exited 137 without a
receipt while a separate large Qwen job was also running on this 9.7 GiB
host. Running the repeat alone succeeded; schedule large jobs serially here.

| Unaligned TorchAO graph comparison | Max absolute error |
| --- | ---: |
| XNNPACK A versus TorchAO A | 1.48347 |
| XNNPACK B versus TorchAO B | 1.50079 |
| XNNPACK B−A versus TorchAO B−A | 0.63961 |
| TorchAO B−A signal magnitude | 0.74847 |

The adapter is measurably used and restorable in the actual executable,
but the comparison does **not** establish numerical equivalence. The delta
discrepancy is comparable to the true signal. Test BF16-aligned scale bytes
separately before blaming the whole gap on the single-projection mechanism.
Run more public inputs and compare output margins and context behavior
before any deployment claim. No parity threshold has been calibrated for
this full-graph comparison.

The separate FP32 graph preflight was rerun after sharing the strict
loader/wrapper. A serial retry using `MALLOC_ARENA_MAX=2` and
`MALLOC_TRIM_THRESHOLD_=65536` reproduced its previous receipt byte-for-byte
(`62cea419854b07d3a0f39ce8e98642b28c2907b2b2b7f9aff0a1f532a7eb1439`).
The default-allocation regression was killed on this host without a receipt;
this retry changed allocator settings only, not the numerical gates.
