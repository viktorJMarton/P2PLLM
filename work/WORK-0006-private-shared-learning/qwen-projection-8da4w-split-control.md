# Pinned last Qwen projection: separate rank-2 B host control

Frozen before executing the projection. Load only
`model.layers.27.self_attn.o_proj.weight` [1024,2048] from the unchanged
size/SHA-checked official Qwen3 checkpoint. Require BF16 and finite
values, widen losslessly to FP32 for this standalone CPU fixture, and
leave the upstream file untouched. No checkpoint pickle or learned
adapter, model tokenization, other layers, private input, or network.

Quantize the fixed projection only using pinned TorchAO's 8da4w path
(group size 128, HQQ-scale-only), and delegate only that dynamic
quantized linear to pinned XNNPACK. Reuse the fixed rank-2 parity A and
zero B fingerprints from the common Freeze-A experiment. The second B
is a fixed independent synthetic two-column matrix; record digests, not
tensor values. The portable branch is B(Ax) at scale 1. Require one
internal A, fixed packed base/scale data inside an identical PTE,
and exactly the [1024,2] FP32 B in each distinct PTD. No broad
extended-ops partitioning; this is not the whole Qwen export pipeline.

Use four public synthetic hidden rows: zero, A row 0 / 2, A row 1 / 2,
and a fixed dense off-grid input. The middle two isolate each rank
direction exactly. A→B→A in three fresh processes on one PTE must show a
bit-identical reopened output, zero for the zero-input control, and
the change must agree with the independent FP64 calculation
`x @ (B @ A).T` within 1e-5 absolute. Test both columns separately plus
the dense row. Report ordinary TorchAO→FP32 differences and lowered
XNNPACK→TorchAO with original versus exact BF16-aligned scale bytes
separately. Compare each to the existing 0.005 absolute diagnostic
bound, without replacing an unaligned failure or implying universal
numerical equivalence. No tokenizer, full model, phone, crash recovery,
or approved privacy profile is exercised.
