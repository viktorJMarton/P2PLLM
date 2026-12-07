import unittest

from tools import sib200_heading_only as study


class HeadingOnlyTests(unittest.TestCase):
    def test_exact_bytes_only_at_fixed_prompt_boundary(self):
        text = "Szöveg:\nEz a bemenet. Text:\nA második sor."
        original, labels = study.sem.prompt(study.HU, text)
        switched = study.switched_prefix(original, labels)
        prefix, body = original.split("\nSzöveg:\n", 1)
        self.assertEqual(switched, prefix + "\nText:\n" + body)
        self.assertIn(text, switched)

    def test_refuses_boundary_drift(self):
        original, labels = study.sem.prompt(study.HU, "Szöveg:\nA bemenet.")
        for invalid in ("extra:" + original, original.replace("\nSzöveg:\n", "\nInput:\n", 1)):
            with self.assertRaises(ValueError):
                study.switched_prefix(invalid, labels)

    def test_bootstrap_relative_to_matched_not_reference_language(self):
        groups = dict(enumerate(study.pilot.CODES))
        wrong = {i: study.pilot.CODES[(i + 1) % len(groups)] for i in groups}
        r = study.summarize(groups, wrong, groups)
        self.assertEqual(r["macro_f1_delta"], 1.0)
        self.assertEqual(r["changed_winners"], len(groups))
        r = study.summarize(groups, groups, groups)
        self.assertEqual(r["descriptive95"], [0.0, 0.0])
        with self.assertRaises(ValueError):
            study.summarize(groups, wrong, {})
