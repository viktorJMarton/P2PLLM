import unittest
from fractions import Fraction

from tools.check_freeze_a_round import product, run, weighted_mean


class FreezeARoundTests(unittest.TestCase):
    def test_equal_frozen_factor_is_exact_with_unequal_counts(self):
        a = [[1, -2, 1], [4, 0, -2]]
        updates = [[[3, 5], [-2, 1]], [[-3, 0], [7, 2]], [[4, 1], [2, -3]]]
        counts = [1, 7, 3]
        mean = weighted_mean(updates, counts)
        self.assertEqual(mean[0][0], Fraction(-6, 11))
        self.assertEqual(
            product(mean, a),
            weighted_mean([product(b, a) for b in updates], counts),
        )

    def test_separately_averaging_moving_factors_is_wrong(self):
        a = [[[1]], [[-1]]]
        b = [[[2]], [[-2]]]
        self.assertEqual(product(weighted_mean(b, [1, 1]), weighted_mean(a, [1, 1])), [[0]])
        self.assertEqual(weighted_mean([product(y, x) for x, y in zip(a, b)], [1, 1]), [[2]])

    def test_fixture_scores_are_reproducible(self):
        report = run()
        self.assertTrue(report["matches_dense_oracle"])
        self.assertEqual(
            report["held_out_mse"],
            {"unchanged": "16", "first_only": "8", "second_only": "8", "combined": "4"},
        )

    def test_rejects_empty_bad_counts_and_mismatched_matrices(self):
        for matrices, counts in (([], []), ([[[1]]], [0]), ([[[1]]], [1, 2]),
                                 ([[[1]], [[1, 2]]], [1, 1])):
            with self.subTest(matrices=matrices, counts=counts), self.assertRaises(ValueError):
                weighted_mean(matrices, counts)
