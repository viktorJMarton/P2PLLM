#!/usr/bin/env python3
"""WORK-0006 exact arithmetic probe. No model files, network, or private input."""

import json
from fractions import Fraction


def product(left, right):
    """Multiply small nonempty fixture matrices with exact arithmetic."""
    return [
        [sum(a * b for a, b in zip(row, col, strict=True))
         for col in zip(*right, strict=True)]
        for row in left
    ]


def weighted_mean(matrices, counts):
    matrices = tuple(matrices)
    counts = tuple(counts)
    if not matrices or len(matrices) != len(counts):
        raise ValueError("need one positive count per accepted contribution")
    if any(type(n) is not int or n <= 0 for n in counts):
        raise ValueError("contribution counts must be positive integers")
    total = sum(counts)
    return [
        [sum(Fraction(value) * count for value, count in zip(cell, counts, strict=True))
         / total for cell in zip(*rows, strict=True)]
        for rows in zip(*matrices, strict=True)
    ]


def train_zero_start(a, samples):
    """One unit step from B=0 on the mean half-squared loss, scalar output."""
    gradients = [
        [y * z[0] for z in product(a, [[vx] for vx in x])]
        for x, y in samples
    ]
    return weighted_mean([[row] for row in gradients], [1] * len(gradients))


def mse(weight, samples):
    residuals = [product(weight, [[v] for v in x])[0][0] - y for x, y in samples]
    return sum(Fraction(error)**2 for error in residuals) / len(residuals)


def run():
    # The third input coordinate is intentionally outside this frozen basis.
    a = [[0, 1, 0], [1, 0, 0]]
    first = [((1, 0, 0), 2), ((-1, 0, 0), -2)]
    second = [((0, 1, 0), 2), ((0, -1, 0), -2)]
    holdout = [((2, 0, 0), 4), ((0, -2, 0), -4)]
    contributions = [train_zero_start(a, data) for data in (first, second)]
    counts = [len(first), len(second)]
    updates = [product(b, a) for b in contributions]
    combined = product(weighted_mean(contributions, counts), a)
    if combined != weighted_mean(updates, counts):
        raise ArithmeticError("frozen-factor update disagrees with dense oracle")
    return {
        "mode": "synthetic-plaintext-learning-fixture",
        "accepted_participants": len(contributions),
        "held_out_examples": len(holdout),
        "matches_dense_oracle": True,
        "held_out_mse": {
            name: str(mse(weights, holdout))
            for name, weights in zip(
                ("unchanged", "first_only", "second_only", "combined"),
                ([[0, 0, 0]], *updates, combined),
                strict=True,
            )
        },
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
