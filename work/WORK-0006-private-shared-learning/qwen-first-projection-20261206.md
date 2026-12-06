# Linux Qwen layer-0 projection / causal-attention control

Work: WORK-0006. Run: goal-qwen-first-projection-20261206. Baseline:
7f9f9992e8a6f23d0128d34884f9f5087387b67f. This is a fixed five-token
diagnostic on Linux x86_64, not an operator conformance or acceptance gate.

## Reproduction

Use the [locked Linux environment](linux-split-export-preflight-20261206.md)
and the [prior full artifact](qwen-full-block-split-20261206.md); no artifact
or model data are included in Git. Run with the isolated locked interpreter:

    python -I -B tools/qwen_first_projection_control.py \
      --model-dir <pinned-local-qwen-snapshot> --params <pinned-executorch-config> \
      --artifact-dir <prior-full-artifact-directory> --receipt <local-receipt.json>

The probe hashes the pinned public checkpoint/config and existing full PTE.
Read only fixed embedding rows, the first RMSNorm, Q/K/V and Q/K norm weights
from safetensors. Replay the same post-norm input in TorchAO and a compact PTE
consisting of three XNNPACK delegates. The compact PTE's actual int4 filters
and BF16 scales match the three reconstructed pairs; the pairs also occur
in the full PTE's prior audited multiset. The full digest-bound packed inventory
does not by itself prove a direct serialized full-PTE FQN-to-delegate map.

Read [the aggregate receipt](qwen-first-projection-20261206.json). Only
aggregate measurements and non-sensitive digests are retained. The isolated
attention graph uses pinned HF RoPE applied to Q/K after their respective
norms; its portable causal core and the eager core receive the same transformed
Q/K/V, GQA replication and mask. Explicit FP64 score/softmax/value evaluation
uses independently evaluated operations, not the fused attention call.

## Result

| Projection | XNNPACK vs original TorchAO max | XNNPACK vs BF16-aligned TorchAO max | XNNPACK vs modeled qd8 grouped dot max |
| --- | ---: | ---: | ---: |
| Q | 0.00583744 | 9.537e-7 | 7.192e-7 |
| K | 0.00484753 | 4.768e-7 | 4.090e-7 |
| V | 0.00179446 | 1.788e-7 | 2.654e-7 |

The [pinned source qd8 qparam helper](https://github.com/google/XNNPACK/blob/92a7ad501b9516f9fecae119e0146dd1f58e54c1/src/xnnpack/quantization.h)
informs an independent activation model, not an observation of runtime
microkernel codes. That model and TorchAO gave matching activation codes
and zero points for all five real rows. Exact int64 group sums, scaled in
FP64, agreed with each real-row delegate output to within the measured
rounding diagnostic. No rounding threshold was promoted to acceptance.
Fixed-shape permutation, duplicate rows and perturbing a neighboring row
preserved the corresponding target-row outputs exactly. Q/K produced exact
zeros on the separate all-zero fixture; V emitted ten nonzero outputs, with
maximum 3.0517578125e-5. This independently reproduces the class of known
zero-input failure in a different real projection; it is not waived.

Across both Q/K/V sources plus each individual substitution, the portable
causal attention output differed from eager by at most 1.42e-6 and from the
same-input FP64 attention by at most 1.24e-6. Switching all Q/K/V sources
changed the FP64 output by at most 2.71e-7 (max allowed score difference
6.02e-6; max row probability TV 2.45e-7). First-position portable output
equaled V exactly. Changing only the final K/V left earlier outputs exactly
unchanged while changing the final output by 1.13. These controls do not
reproduce the large residual from the intact model on the fixed prefix.

Two fresh processes returned byte-identical aggregate receipts (exit 0).
A separate one-byte replacement for the expected full PTE was refused at
validation (exit 1, unverified_packed_pte), before parsing its data or running
an operator. The compact PTE was 2,168,064 bytes and was not retained.

## Next discriminator

Capture matched layer-boundary residuals for both full-model paths on the
existing five-token fixture. Start at layer 0 after output projection and
after the MLP residual; bracket the first clear divergence before running
narrow same-input replays of a later layer. Consider position-specific
propagation and near-rounding crossings; do not infer a root cause from the
first three matrices or from the isolated attention graph. The exact-zero
failure and full-model agreement remain open. No Android execution, mobile
cache, training utility, privacy or release evidence.
