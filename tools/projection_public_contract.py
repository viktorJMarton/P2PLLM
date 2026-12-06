"""Fixed public-W projection input/output contract, not a private backend."""
from fractions import Fraction

from tools.measure_projection_reference import MAX_INPUT, MODULUS, SHAPES

OUTPUT_SCALE = 128**2


def bound(depth, width, modulus=MODULUS):
    if type(depth) is not int or type(width) is not int or (depth, width) not in SHAPES:
        raise ValueError("unapproved projection shape")
    limit = depth * MAX_INPUT**2
    if type(modulus) is not int or modulus <= 2 * limit:
        raise ValueError("invalid or ambiguous signed modulus for workload")
    return limit


def exact_vector(values, length, low, high, name):
    """Allow only checked concrete integers and cardinality, without coercion."""
    if type(values) not in (tuple, list) or len(values) != length:
        raise ValueError(f"{name} shape differs")
    if any(type(x) is not int or not low <= x <= high for x in values):
        raise ValueError(f"{name} values out of range")
    return tuple(values)


def encode_public_inputs(x, weights, depth, width, modulus=MODULUS):
    """Return canonical residues; public fixture preparation only."""
    bound(depth, width, modulus)
    x = exact_vector(x, depth, -MAX_INPUT, MAX_INPUT, "input vector")
    if type(weights) not in (tuple, list) or len(weights) != depth:
        raise ValueError("weight rows differ")
    weights = tuple(exact_vector(row, width, -MAX_INPUT, MAX_INPUT, "weight row") for row in weights)
    return tuple(v % modulus for v in x), tuple(tuple(v % modulus for v in row) for row in weights)


def decode_owner_output(residues, depth, width, modulus=MODULUS):
    """Recover exact integer accumulators and rationals; no truncation fallback."""
    limit = bound(depth, width, modulus)
    residues = exact_vector(residues, width, 0, modulus - 1, "output residues")
    signed = tuple(v if v <= modulus // 2 else v - modulus for v in residues)
    if any(abs(v) > limit for v in signed):
        raise ValueError("decoded output exceeds workload range")
    return signed, tuple(Fraction(v, OUTPUT_SCALE) for v in signed)
