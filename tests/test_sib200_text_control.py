import unittest

from tools import sib200_text_control as control


class TextSubstitutionTests(unittest.TestCase):
    def setUp(self):
        self.groups = dict(enumerate(control.pilot.CODES))
        self.rows = {i: [3 if j == i else 0 for j in self.groups] for i in self.groups}
        self.scores = {lang: self.rows for lang in control.LANGUAGES}
        self.donors = control.assignment(self.groups)

    def test_assignment_is_order_independent_single_cycle(self):
        reverse = control.assignment(reversed(self.groups))
        self.assertEqual(self.donors, reverse)
        index, visited = 0, set()
        for _ in self.groups:
            visited.add(index)
            index = self.donors[index]
        self.assertEqual(index, 0)
        self.assertEqual(visited, set(self.groups))
        self.assertEqual(control.assignment_sha(self.donors), control.assignment_sha(reverse))

    def test_same_winners_move_but_truth_stays_at_anchor(self):
        results, margins = control.observations(self.groups, self.scores, self.donors)
        for lang, r in results.items():
            self.assertEqual(r["matching"], {"macro_f1": 1.0, "accuracy": 1.0})
            self.assertEqual(r["substituted"], {"macro_f1": 0.0, "accuracy": 0.0})
            self.assertEqual(r["winner_flips"], len(self.groups))
            self.assertEqual(margins[lang], {"estimate": 6.0, "descriptive95": [6.0, 6.0]})
        self.assertEqual(margins["eng_minus_hun"]["estimate"], 0)

    def test_constant_text_insensitive_predictions_have_zero_margin_delta(self):
        constant = {i: [3, 0, 0, 0, 0, 0, 0] for i in self.groups}
        result, margins = control.observations(
            self.groups, {l: constant for l in control.LANGUAGES}, self.donors)
        self.assertTrue(all(r["winner_flips"] == 0 and r["matching"] == r["substituted"]
                            for r in result.values()))
        self.assertTrue(all(v["estimate"] == 0 for v in margins.values()))

    def test_invalid_assignments_and_scores_fail_closed(self):
        for bad in ([1], [1, 1]):
            with self.assertRaises(ValueError):
                control.assignment(bad)
        with self.assertRaises(ValueError):
            control.observations(self.groups, self.scores, dict(enumerate(self.groups)))
        self.rows[0][0] = float("nan")
        with self.assertRaises(ValueError):
            control.observations(self.groups, self.scores, self.donors)
