from fractions import Fraction
import unittest

from tools import check_freeze_a_pooled as control


class FreezeAPooledTests(unittest.TestCase):
    def setUp(self):
        self.data = [control.synthetic_samples(zs) for zs in control.SHARD_Z]
        self.pool = tuple(z for shard in control.SHARD_Z for z in shard)

    def test_exact_oracle_detects_equal_peer_weighting_error(self):
        gradients = [control.local_gradient(control.B0, rows) for rows in self.data]
        counts = [1, 2, 4]
        self.assertEqual([tuple(g * n for g in row) for row, n in zip(gradients, counts, strict=True)],
                         [(-2, 0), (-6, 8), (-34, 48)])
        pooled = control.pooled_gradient(control.B0, self.pool)
        self.assertEqual(pooled, (-6, 8))
        self.assertEqual(control.average(gradients, counts), pooled)
        self.assertEqual(control.average(gradients, [1, 1, 1]), (Fraction(-9, 2), Fraction(16, 3)))

    def test_two_synchronized_steps_match_pooled_under_permuted_participants(self):
        first, exposures1 = control.local_updates(control.B0, self.data, 1)
        second, exposures2 = control.local_updates(first, self.data[::-1], 1)
        self.assertEqual(first, (Fraction(8, 5), Fraction(-9, 5)))
        self.assertEqual(second, (Fraction(19, 10), Fraction(-11, 5)))
        self.assertEqual(second, control.step(first, control.pooled_gradient(first, self.pool)))
        self.assertEqual((exposures1, exposures2), (7, 7))

    def test_same_example_budget_does_not_make_two_local_steps_pooled(self):
        merged, evaluations = control.local_updates(control.B0, self.data, 2)
        self.assertEqual(merged, (Fraction(2553, 1400), Fraction(-726, 350)))
        self.assertEqual(evaluations, 14)
        result = control.run()
        self.assertEqual(result["local2_delta_from_pooled_l2_squared"], "1697/78400")
        self.assertEqual(result["arms"]["pooled"]["heldout_half_squared_loss"], "261/40")
        self.assertEqual(result["arms"]["sync_each_step"]["heldout_half_squared_loss"], "261/40")
        self.assertEqual(result["arms"]["merge_after_two_local_steps"]["heldout_half_squared_loss"], "262597/31360")

    def test_rejects_empty_shards_and_pool(self):
        with self.assertRaisesRegex(ValueError, "empty shard"):
            control.local_updates(control.B0, [*self.data, []], 1)
        with self.assertRaisesRegex(ValueError, "empty pool"):
            control.pooled_gradient(control.B0, ())


if __name__ == "__main__":
    unittest.main()
