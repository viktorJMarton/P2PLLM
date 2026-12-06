"""Small train-only comparator and aggregate metric controls."""

import unittest
from collections import Counter

from tools import sib200_train_baselines as probe


class TrainBaselineTests(unittest.TestCase):
    def test_composed_and_decomposed_hungarian_match(self):
        self.assertEqual(probe.grams("Árvíz, tűrő!"), probe.grams("A\u0301rvi\u0301z tu\u030bro\u030b"))

    def test_majority_tie_uses_code_order(self):
        self.assertEqual(probe.majority(Counter({"D": 3, "B": 3})), "B")

    def test_train_vocabulary_and_oov_prior(self):
        groups = dict(enumerate(probe.pilot.CODES + ("B",)))
        rows = {i: (c.lower() * 8) for i, c in groups.items()}
        majority, predict, vocab = probe.fit(rows, groups)
        self.assertGreater(vocab, 0)
        self.assertEqual(majority, "B")
        self.assertEqual(predict("zzzz"), "B")
        self.assertEqual(predict("cccccccc"), "C")

    def test_incomplete_class_or_row_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "training cohorts"):
            probe.fit({0: "aa"}, {0: "A", 1: "B"})

    def test_per_class_metrics_include_missing_prediction(self):
        metrics = probe.class_metrics({0: "A", 1: "B"}, {0: "A", 1: "A"})
        self.assertEqual(metrics["A"]["precision"], 0.5)
        self.assertEqual(metrics["A"]["recall"], 1)
        self.assertEqual(metrics["B"]["actual"], 1)
        self.assertEqual(metrics["B"]["predicted"], 0)
        self.assertEqual(metrics["B"]["f1"], 0)
