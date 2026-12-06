"""Small deterministic tests for the pinned semantic score contract."""
import unittest

from tools import sib200_semantic_continuations as semantic


class SemanticContinuationTests(unittest.TestCase):
    def test_exact_joint_encoding_and_boundary(self):
        encode = lambda x: list(x.encode("utf-8"))
        self.assertEqual(semantic.continuations(encode, "prefix:", ["aa", "b"]),
                         (list(b"prefix:"), [(97, 97), (98,)]))
        with self.assertRaisesRegex(ValueError, "boundary"):
            semantic.continuations(lambda x: [1] if x == "prefix" else [9, 2], "prefix", ["a"])

    def test_duplicate_and_empty_tails_are_rejected(self):
        encode = lambda x: list(x.encode("ascii"))
        for labels in (["x", "x"], [""]):
            with self.assertRaisesRegex(ValueError, "empty or duplicate"):
                semantic.continuations(encode, ":", labels)

    def test_three_fixed_objectives_can_disagree(self):
        scores = [-1., -2., -3., -9., -9., -9., -9.]
        lens = [1, 3, 2, 1, 1, 1, 1]
        priors = [-1., -1., -5., -9., -9., -9., -9.]
        self.assertEqual(semantic.choose(scores, lens, priors),
                         {"sum": "A", "mean": "B", "neutral_adjusted": "C"})
        with self.assertRaises(ValueError):
            semantic.choose(scores, [0, *lens[1:]], priors)

    def test_parity_and_nonfinite_guards(self):
        self.assertLess(semantic.compare_scores([-2, 4], [-2, 4.0001]), semantic.SCORE_TOLERANCE)
        for values in ([3, 4], [float("nan"), 4]):
            with self.assertRaises(ValueError):
                semantic.compare_scores([-2, 4], values)


if __name__ == "__main__":
    unittest.main()
