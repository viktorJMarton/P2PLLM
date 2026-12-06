import unittest

from tools import sib200_crossed_prompt as control


class CrossedPromptTests(unittest.TestCase):
    def setUp(self):
        self.groups = dict(enumerate(control.pilot.CODES))
        self.wrong = {i: control.pilot.CODES[(i+1) % len(self.groups)] for i in self.groups}
        self.en, self.hu = control.LANGUAGES

    def test_cells_are_indexed_by_input_then_prompt(self):
        matrix, contrasts = control.summarize(self.groups, {
            self.en: {self.en: self.groups, self.hu: self.wrong},
            self.hu: {self.en: self.groups, self.hu: self.wrong},
        })
        self.assertEqual(matrix[self.hu][self.en]["macro_f1"], 1.0)
        self.assertEqual(matrix[self.en][self.hu]["macro_f1"], 0.0)
        self.assertEqual(contrasts[self.en]["delta"], -1.0)
        self.assertEqual(contrasts[self.hu]["delta"], 1.0)

    def test_no_change_has_zero_interval_even_with_bootstrap(self):
        cells = {a: {b: self.groups for b in control.LANGUAGES} for a in control.LANGUAGES}
        _, contrasts = control.summarize(self.groups, cells)
        self.assertTrue(all(c == {"delta": 0.0, "descriptive95": [0.0, 0.0]}
                            for c in contrasts.values()))

    def test_refuses_missing_cell_and_out_of_label_prediction(self):
        with self.assertRaises(ValueError):
            control.summarize(self.groups, {self.en: {self.en: self.groups}})
        cells = {a: {b: dict(self.groups) for b in control.LANGUAGES} for a in control.LANGUAGES}
        cells[self.hu][self.en][0] = "unknown"
        with self.assertRaises(ValueError):
            control.summarize(self.groups, cells)
