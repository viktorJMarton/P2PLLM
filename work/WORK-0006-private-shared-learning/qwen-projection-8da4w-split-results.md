# Real pinned Qwen projection: Linux split-host result

Following the [frozen standalone recipe](qwen-projection-8da4w-split-control.md),
the runner size/SHA-checked the official Qwen checkpoint and read one
named BF16 tensor via safetensors. No other Qwen layer, tokenizer, corpus,
or model generation was loaded or exercised. Run with the existing
[Linux export closure](../../config/qwen-linux-export.requirements):

```sh
"$EXPORT_VENV/bin/python" -I -B tools/qwen_projection_split_probe.py   "$PINNED_QWEN_DIR" ./new-qwen-projection-split-receipt.json
```

The [scalar receipt](qwen-projection-8da4w-split-20261206.json) binds the checkpoint and projection.
Both emissions yielded the same 1,101,184-byte PTE. The delegated
fixed branch stores 1,048,576 packed int4 weight bytes
and 32,768 BF16 scale bytes internally. The rank-2 common A
also remains inside the PTE; the separate 8,448-byte PTDs
both contain only the intended FP32 B, but have different digests.
Exactly one XNNPACK call is present. The portable branch comprises two
permute-copy/matrix-multiply pairs and a final addition.

The initial use of the dynamic precision selector alone admitted both
portable FP32 linears to the delegate. The probe correctly failed with
three delegate calls. Source inspection showed that the pinned generic
GEMM configuration checks the supported precision list, not the enabled
list when checking each candidate. The project-owned lab allowlist now
requires a dynamically quantized linear with this fixed weight origin.
A second guard established the exact portable decomposition rather than
assuming F.linear maps to a single operator. Neither change loosens
artifact or numerical checks.

The same PTE ran A→B→A in three fresh processes. Reopened A was bit
identical, and both rank directions passed the independent FP64 delta
oracle. The original exact-zero-output gate **failed**: both PTDs produced
the same residual of at most 3.05176e-05 on the zero
row; changing B caused zero difference on that row. Exit 1 and
`status: failed` are intentional. The exact-zero threshold was not waived.
Max absolute errors:

| Synthetic hidden row | Adapter Δ vs FP64 oracle | XNNPACK vs original TorchAO | XNNPACK vs BF16-scale-matched TorchAO |
| --- | ---: | ---: | ---: |
| zero | 0 | 3.05176e-05 | 3.05176e-05 |
| rank column 0 | 7.45058e-09 | 0.000368431 | 0.000372086 |
| rank column 1 | 7.45058e-09 | 0.000445627 | 0.0003637 |
| dense | 7.45058e-09 | 0.00198498 | 0.00156386 |

The fixed absolute 0.005 gate passed with
the unmodified TorchAO reference and passed after
aligning only its scale bytes to the delegate BF16 scales. The full
FP32-versus-unmodified-TorchAO differences are separately listed in the
receipt. This is a fixed fixture and not a universal bound, full-Qwen
model output, tokenizer or KV-cache behavior, an Android APK, durable
rollback, trained adapter quality, privacy, or release approval.

A [fixed-branch follow-up](qwen-projection-zero-control-20261206.json)
removed the adapter branch and PTD entirely. It reproduced 30 nonzero
output entries and the same 3.05176e-05 max residual with the zero row
first, last, or in an all-zero batch. Both TorchAO references gave exact
zero. This localizes the observed residual to the fixed delegate path;
it does not identify a particular kernel, change the preregistered
gate, or imply that zero output generally fails. Run the independent
control with the same venv and model directory:

```sh
"$EXPORT_VENV/bin/python" -I -B tools/qwen_projection_zero_control.py   "$PINNED_QWEN_DIR" ./new-qwen-projection-zero-receipt.json
```

Next keep the exact-control failure explicit; isolate its numerical
mechanism if transferring this expectation to a mobile backend. Prepare a
safe full-model route preserving the strict safetensors load, excluding
FP32 adapter operations from broader XNNPACK delegation, and avoiding
the legacy pickle path. Measure fixed-prefix logits, correct KV reset,
and both artifact digests before pursuing Android integration.
