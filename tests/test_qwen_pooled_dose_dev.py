import hashlib
import unittest

from tools import qwen_pooled_dose_dev as dose


class QwenPooledDoseTests(unittest.TestCase):
    def test_recipe_and_schedule_are_frozen(self):
        recipe = dose.one.WORK / "qwen-pooled-dose-dev.md"
        self.assertEqual(hashlib.sha256(recipe.read_bytes()).hexdigest(), dose.RECIPE_SHA256)
        self.assertEqual(dose.RATES, (0.2, 0.2, 0.8, 0.8, 0.8, 0.8, 0.8, 0.8))

    def test_flip_counts_are_disjoint_and_include_changed_wrong_answers(self):
        truth = {1: "A", 2: "A", 3: "A", 4: "A", 5: "A"}
        before = {1: "A", 2: "B", 3: "A", 4: "B", 5: "C"}
        after = {1: "A", 2: "A", 3: "B", 4: "C", 5: "C"}
        self.assertEqual(dose.paired_flips(truth, before, after), dict(
            same=2, corrected=1, regressed=1, wrong_to_other_wrong=1))

    def test_unpaired_groups_fail_without_producing_counts(self):
        with self.assertRaises(ValueError):
            dose.paired_flips({1: "A"}, {1: "A"}, {2: "A"})
