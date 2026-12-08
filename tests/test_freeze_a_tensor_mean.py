"""Small exact unit checks, independent of the optional model/Torch installation."""

from fractions import Fraction
import unittest

from tools.check_freeze_a_torch_masked import exact_oracle
from tools.freeze_a_tensor_mean import mean_by_valid_targets


class ValidTargetMeanTests(unittest.TestCase):
    def test_exact_oracle_and_distinct_delayed_merge(self):
        first, second = exact_oracle()
        self.assertEqual((first, second), (Fraction(1, 2), Fraction(19, 32)))
        updates = ((Fraction(-7, 4), 1), (Fraction(1), 3))
        self.assertEqual(mean_by_valid_targets(updates, expected_counts=(1, 3)), Fraction(5, 16))
        self.assertEqual(mean_by_valid_targets(reversed(updates), expected_counts=(3, 1)), Fraction(5, 16))
        self.assertNotEqual(second, mean_by_valid_targets(updates))

    def test_rejects_empty_zero_noninteger_and_wrong_counts(self):
        with self.assertRaisesRegex(ValueError, "at least one"):
            mean_by_valid_targets(())
        for n in (False, True, 0, -1, 1.0, "1"):
            with self.subTest(count=n), self.assertRaisesRegex(ValueError, "positive integers"):
                mean_by_valid_targets([(Fraction(1), n)])
        with self.assertRaisesRegex(ValueError, "trusted fixture"):
            mean_by_valid_targets([(Fraction(1), 1), (Fraction(2), 3)], expected_counts=(3, 1))
