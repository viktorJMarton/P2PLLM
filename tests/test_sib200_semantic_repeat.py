"""Test identities, parity guard and aggregate-only comparisons."""
from copy import deepcopy
import unittest

from tools import check_sib200_semantic_repeat as check


class SemanticRepeatTests(unittest.TestCase):
    def setUp(self):
        _, self.reference = check.read_receipt(check.REFERENCE)
        self.candidate = deepcopy(self.reference)

    def test_timing_and_bounded_parity_do_not_require_bit_equality(self):
        self.candidate["elapsed_s"] += 4
        self.candidate["tolerances"]["eng_Latn"]["first"]["uncached_max_abs"] = 0.00029
        result = check.compare(self.reference, self.candidate)
        self.assertEqual(result["status"], "match")
        self.assertEqual(result["scope"], "aggregate_only_not_per_group_reproducibility")

    def test_scoring_change_is_reported_without_payload(self):
        self.candidate["selected_counts"]["mean"]["eng_Latn"]["A"] -= 1
        self.assertEqual(check.compare(self.reference, self.candidate)["changed_aggregate_fields"],
                         ["selected_counts"])

    def test_failed_or_changed_scope_does_not_count(self):
        for key, value in (("status", "failed"), ("test_evaluated", True),
                           ("test_evaluated", 0), ("groups", 100), ("cpu_threads", 8)):
            candidate = {**self.candidate, key: value}
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                check.compare(self.reference, candidate)

    def test_parity_must_be_present_finite_and_within_bound(self):
        for value in (float("nan"), -1, True, 0.001):
            self.candidate["tolerances"]["hun_Latn"]["first"]["uncached_max_abs"] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                check.compare(self.reference, self.candidate)
        del self.candidate["tolerances"]["hun_Latn"]["first"]
        with self.assertRaises(ValueError):
            check.compare(self.reference, self.candidate)

    def test_duplicate_receipt_fields_are_not_accepted(self):
        with self.assertRaises(ValueError):
            check.no_duplicate_fields([("status", "failed"), ("status", "observed")])


if __name__ == "__main__":
    unittest.main()
