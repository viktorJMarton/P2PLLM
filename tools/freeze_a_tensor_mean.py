"""Weighted mean used only in the trusted local Freeze-A experiments."""


def mean_by_valid_targets(updates, *, expected_counts=None):
    """Average accepted local updates; callers validate shape and finite bytes.

    The counts are positive valid-target counts from the local experiment,
    never a protocol's unchecked peer reports. This operation is plaintext
    and does not provide any privacy or proof of honest training.
    """
    updates = tuple(updates)
    if not updates:
        raise ValueError("need at least one local update")
    counts = tuple(count for _, count in updates)
    if any(type(n) is not int or n <= 0 for n in counts):
        raise ValueError("valid-target counts must be positive integers")
    if expected_counts is not None and counts != tuple(expected_counts):
        raise ValueError("local update counts differ from the trusted fixture")
    # Keep the existing FP32 accumulation order; a different reduction could
    # change measured Qwen digests, even if it is algebraically equivalent.
    return sum(value * count for value, count in updates) / sum(counts)
