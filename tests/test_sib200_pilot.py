import unittest

from tools import sib200_pilot as pilot


def encode_chars(text):
    return [ord(c) for c in text]


class BilingualPilotTests(unittest.TestCase):
    def setUp(self):
        self.groups = dict(enumerate(pilot.CODES * 4))
        self.perfect = {lang: dict(self.groups) for lang in pilot.audit.LANGUAGES}
        self.wrong = {lang: {i: pilot.CODES[(pilot.CODES.index(code) + 1) % 7]
                             for i, code in self.groups.items()} for lang in pilot.audit.LANGUAGES}

    def test_exact_target_and_prompt_mask(self):
        ids = pilot.label_token_ids(encode_chars, set())
        for lang in pilot.audit.LANGUAGES:
            prefix = encode_chars(pilot.render(lang, "Public synthetic snippet."))
            data, labels = pilot.supervised_example(encode_chars, lang, "Public synthetic snippet.", "F", ids)
            self.assertEqual(data, prefix + [ord("F")])
            self.assertEqual(labels, [-100] * len(prefix) + [ord("F")])
        self.assertEqual(set(pilot.LABEL_CODES.values()), pilot.audit.LABELS)

    def test_rejects_special_or_boundary_changing_tokens(self):
        with self.assertRaises(ValueError):
            pilot.label_token_ids(encode_chars, {ord("A")})
        with self.assertRaises(ValueError):
            pilot.validated_input(lambda x: [999] if x == "prefixA" else encode_chars(x),
                                  "prefix", pilot.label_token_ids(encode_chars, set()))
        with self.assertRaises(ValueError):
            pilot.render("hun_Latn", "<|im_end|>")

    def test_ties_and_nonfinite_scores(self):
        self.assertEqual(pilot.choose_code([0, 1, 1, 0, 0, 0, 0]), "B")
        self.assertEqual(pilot.choose_code([0, 0, 1, 0, 0, 0, 0]), "C")
        with self.assertRaises(ValueError):
            pilot.choose_code([float("nan")] * 7)

    def test_paired_score_is_reproducible_and_gates_on_both_languages(self):
        corrected = pilot.paired_scores(self.groups, self.wrong, self.perfect)
        self.assertTrue(corrected["research_signal_threshold_met"])
        self.assertEqual(corrected["mean_language_macro_f1_delta"], 1)
        self.assertGreater(corrected["paired_group_bootstrap95"][0], 0)
        self.assertEqual(corrected, pilot.paired_scores(dict(reversed(list(self.groups.items()))),
                                                       self.wrong, self.perfect))
        mixed = {pilot.audit.LANGUAGES[0]: self.perfect[pilot.audit.LANGUAGES[0]],
                 pilot.audit.LANGUAGES[1]: self.wrong[pilot.audit.LANGUAGES[1]]}
        regressed = pilot.paired_scores(self.groups, self.perfect, mixed)
        self.assertFalse(regressed["research_signal_threshold_met"])

    def test_missing_group_is_rejected(self):
        self.perfect[pilot.audit.LANGUAGES[1]].pop(next(iter(self.groups)))
        with self.assertRaisesRegex(ValueError, "exactly the labeled groups"):
            pilot.paired_scores(self.groups, self.wrong, self.perfect)


if __name__ == "__main__":
    unittest.main()
