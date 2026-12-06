#!/usr/bin/env python3
"""Compare synchronized Freeze-A SGD with a pooled oracle on fixed public numbers."""

from fractions import Fraction
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.check_freeze_a_round import product, weighted_mean

A = ((1, 2),)  # same frozen rank-one basis for every participant
B0 = (Fraction(1), Fraction(-1))
ETA = Fraction(1, 10)
SHARD_Z = ((1,), (2, -1), (3, 0, -2, 4))
HOLDOUT_Z = (-3, 5)


def synthetic_samples(values):
    return [((z, 0), (2 * z + 1, -3 * z + 2)) for z in values]


def local_gradient(b, data):
    if not data:
        raise ValueError("empty shard has no valid supervision")
    accum = [Fraction(0) for _ in b]
    for x, expected in data:
        [[z]] = product(A, [[v] for v in x])
        for i, (parameter, label) in enumerate(zip(b, expected, strict=True)):
            accum[i] += (parameter * z - label) * z
    return tuple(value / len(data) for value in accum)


def pooled_gradient(b, z_values):
    # Independent normal-equation form on the whole fixture:
    # residual*(A*x) = (b-slope)*z² - intercept*z. It uses no peer
    # averages, local gradient code, or intermediate local parameters.
    z_sum, z_square = sum(z_values), sum(z * z for z in z_values)
    n = len(z_values)
    if n == 0:
        raise ValueError("empty pool")
    return tuple(((Fraction(v) - slope) * z_square - intercept * z_sum) / n
                 for v, (slope, intercept) in zip(b, ((2, 1), (-3, 2)), strict=True))


def step(b, gradient):
    return tuple(v - ETA * g for v, g in zip(b, gradient, strict=True))


def average(vectors, counts):
    return tuple(weighted_mean([[list(v)] for v in vectors], counts)[0])


def local_updates(b, shards, steps):
    counts, estimates, exposures = [], [], 0
    for data in shards:
        current = b
        n = len(data)
        if n == 0:
            raise ValueError("empty shard has no valid supervision")
        for _ in range(steps):
            current = step(current, local_gradient(current, data))
            exposures += n
        counts.append(n)
        estimates.append(current)
    return average(estimates, counts), exposures


def heldout_half_squared_loss(b):
    losses = []
    for z in HOLDOUT_Z:
        observed = (b[0] * z, b[1] * z)
        expected = (2 * z + 1, -3 * z + 2)
        losses.append(sum((actual - label) ** 2 for actual, label in zip(observed, expected, strict=True)))
    return Fraction(sum(losses)) / (2 * len(losses))


def run():
    data = [synthetic_samples(zs) for zs in SHARD_Z]
    pool = tuple(z for shard in SHARD_Z for z in shard)
    counts = [len(shard) for shard in data]
    if len(set(pool)) != sum(counts) or set(pool) & set(HOLDOUT_Z):
        raise ArithmeticError("synthetic training and holdout are not disjoint")

    local_grads = [local_gradient(B0, shard) for shard in data]
    weighted_gradient = average(local_grads, counts)
    unweighted_gradient = average(local_grads, [1] * len(counts))
    pooled1 = step(B0, pooled_gradient(B0, pool))
    pooled2 = step(pooled1, pooled_gradient(pooled1, pool))
    round1, exposures1 = local_updates(B0, data, 1)
    round2, exposures2 = local_updates(round1, data, 1)
    local2, local2_exposures = local_updates(B0, data, 2)

    if weighted_gradient != pooled_gradient(B0, pool) or unweighted_gradient == weighted_gradient:
        raise ArithmeticError("fixture failed to distinguish sample weighting from equal-peer weighting")
    if (round1 != pooled1 or round2 != pooled2 or local2 == pooled2 or
            exposures1 != len(pool) or exposures1 + exposures2 != local2_exposures or
            local2_exposures != 2 * len(pool)):
        raise ArithmeticError("pooled equality or equal-exposure drift control failed")

    arms = {"unchanged": (B0, 0, 0), "pooled": (pooled2, 2 * len(pool), 0),
            "sync_each_step": (round2, exposures1 + exposures2, 2),
            "merge_after_two_local_steps": (local2, local2_exposures, 1)}
    return {
        "mode": "synthetic-plaintext-frozen-a-pooled-control",
        "shard_counts": counts,
        "heldout_count": len(HOLDOUT_Z),
        "learning_rate": str(ETA),
        "weighted_gradient_equals_pooled": True,
        "equal_peer_weighting_equals_pooled": False,
        "one_sync_step_equals_pooled": True,
        "two_sync_steps_equal_pooled": True,
        "two_local_steps_equal_pooled": False,
        "local2_delta_from_pooled_l2_squared": str(sum((x - y) ** 2 for x, y in zip(local2, pooled2, strict=True))),
        "arms": {name: {"example_gradient_evaluations": exposures,
                       "aggregation_rounds": rounds,
                       "heldout_half_squared_loss": str(heldout_half_squared_loss(b))}
                 for name, (b, exposures, rounds) in arms.items()},
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
