#!/usr/bin/env python3
"""Exercise the local Qwen merge's weights on one fixed, masked FP32 SGD fixture."""

from fractions import Fraction
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.freeze_a_tensor_mean import mean_by_valid_targets


ETA = Fraction(1, 4)
COUNTS = (1, 3)
# Each tuple is (feature, supervised label, valid-after-mask). A is frozen at 1.
ROWS = (
    ((1, -4, True), (3, 10, False), (7, -20, False)),
    ((2, 2, True), (2, 2, True), (2, 2, True), (11, 25, False)),
)


def exact_oracle():
    """Independent pooled normal equation, without the Torch reduction path."""
    data = [(x, y) for shard in ROWS for x, y, valid in shard if valid]
    n = len(data)
    curvature = Fraction(sum(x * x for x, _ in data), n)
    intercept = Fraction(sum(x * y for x, y in data), n)
    pooled1 = ETA * intercept
    pooled2 = pooled1 - ETA * (curvature * pooled1 - intercept)
    if (curvature, intercept, pooled1, pooled2) != (Fraction(13, 4), 2, Fraction(1, 2), Fraction(19, 32)):
        raise ArithmeticError("exact fixture definition drifted")
    return pooled1, pooled2


def shard_tensors(torch, rows, poisoned_padding=False):
    valid = torch.tensor([mask for _, _, mask in rows], dtype=torch.bool)
    if not valid.any().item():
        raise ValueError("shard has no valid targets")
    # In the negative masking control, nonfinite padding must never enter
    # the loss or gradient; mask selection happens before any arithmetic.
    xs = torch.tensor([x for x, _, _ in rows], dtype=torch.float32)
    ys = torch.tensor([float("nan") if poisoned_padding and not mask else y for _, y, mask in rows],
                      dtype=torch.float32)
    return xs[valid], ys[valid], int(valid.sum().item())


def train(torch, initial, data, steps):
    xs, ys, n = data
    b = initial.detach().clone()
    gradients = []
    for _ in range(steps):
        b.requires_grad_()
        loss = ((b * xs - ys).square() / 2).mean()
        gradient, = torch.autograd.grad(loss, (b,))
        if not (torch.isfinite(loss).item() and torch.isfinite(gradient).all().item()):
            raise ArithmeticError("nonfinite valid-target loss")
        gradients.append(float(gradient.item()))
        b = (b - float(ETA) * gradient).detach()
    return b, n, gradients


def exercise(torch, data):
    b0 = torch.tensor(0, dtype=torch.float32)
    counts = tuple(shard[2] for shard in data)
    if counts != COUNTS:
        raise ArithmeticError("unexpected valid-target counts")
    pooled = (torch.cat([row[0] for row in data]), torch.cat([row[1] for row in data]), sum(counts))
    one = [train(torch, b0, shard, 1) for shard in data]
    two = [train(torch, b0, shard, 2) for shard in data]

    def aggregate(results):
        updates = tuple((b, n) for b, n, _ in results)
        return mean_by_valid_targets(updates, expected_counts=counts)

    weighted1 = aggregate(one)
    weighted2 = aggregate(two)
    sync2 = aggregate([train(torch, weighted1, shard, 1) for shard in data])
    pooled1, _, _ = train(torch, b0, pooled, 1)
    pooled2, _, _ = train(torch, b0, pooled, 2)
    oracle1, oracle2 = exact_oracle()
    equal2 = mean_by_valid_targets((b, 1) for b, _, _ in two)

    for results, expected in ((one, weighted1), (two, weighted2)):
        reverse = mean_by_valid_targets([(b, n) for b, n, _ in reversed(results)],
                                        expected_counts=tuple(reversed(counts)))
        if not torch.equal(reverse, expected):
            raise ArithmeticError("worker order changed this exact fixture")
    if (tuple(item[2][0] for item in one) != (4, -4)
            or tuple(float(item[0].item()) for item in two) != (-1.75, 1)
            or float(weighted1.item()) != float(oracle1)
            or float(pooled1.item()) != float(oracle1)
            or float(pooled2.item()) != float(oracle2)
            or not torch.equal(sync2, pooled2)
            or float(weighted2.item()) != 5 / 16
            or float(equal2.item()) != -3 / 8):
        raise ArithmeticError("FP32 masked training disagrees with the fixed oracle")
    return {"target_counts": list(counts), "initial_worker_gradients": [item[2][0] for item in one],
            "two_step_worker_b": [float(item[0].item()) for item in two],
            "weighted_one_step": float(weighted1.item()), "pooled_one_step": float(pooled1.item()),
            "weighted_after_two_local_steps": float(weighted2.item()),
            "two_synchronized_steps": float(sync2.item()), "two_pooled_steps": float(pooled2.item()),
            "equal_peer_two_steps": float(equal2.item()),
            "pooled_minus_delayed_merge": float((pooled2 - weighted2).item()),
            "two_step_valid_target_evaluations_per_arm": 2 * sum(counts),
            "reverse_worker_order_matches": True}


def run(torch):
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    baseline = exercise(torch, [shard_tensors(torch, rows) for rows in ROWS])
    altered = exercise(torch, [shard_tensors(torch, rows, poisoned_padding=True) for rows in ROWS])
    if baseline != altered:
        raise ArithmeticError("padding changed the training result")
    try:
        shard_tensors(torch, [(1, 0, False)])
    except ValueError:
        pass
    else:
        raise ArithmeticError("all-masked shard was accepted")
    try:
        mean_by_valid_targets([(torch.tensor(-1.75), 2), (torch.tensor(1.0), 3)], expected_counts=COUNTS)
    except ValueError:
        pass
    else:
        raise ArithmeticError("wrong declared count accepted by local control")
    return {"schema_version": 1, "scope": "synthetic_local_masked_cpu_fp32_only",
            "torch_version": torch.__version__, "torch_threads": torch.get_num_threads(),
            "padding_labels_invariant": True, "all_masked_shard_rejected": True,
            "known_wrong_count_rejected": True, **baseline,
            "network_exercised": False, "model_loaded": False, "privacy_or_quality_evidence": False}


if __name__ == "__main__":
    import torch

    if torch.__version__ != "2.14.0+cpu":
        raise SystemExit("Expected the pinned Linux CPU Torch runtime.")
    print(json.dumps(run(torch), sort_keys=True))
