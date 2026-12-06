"""Fixed prompt-contrast invariants, without the model or source dataset."""

import unittest
from tools import sib200_letter_order as probe


class LetterOrderTests(unittest.TestCase):
    def test_original_is_byte_exact_in_both_languages(self):
        for lang in probe.pilot.audit.LANGUAGES:
            with self.subTest(lang=lang):
                rules, mapping, ranks = probe.plan(lang, "original")
                self.assertEqual(rules, probe.pilot.RULES[lang])
                self.assertEqual(mapping, dict(zip(probe.pilot.CODES, probe.pilot.CODES, strict=True)))
                self.assertEqual(probe.render(lang, "π", rules), probe.pilot.render(lang, "π"))
                self.assertEqual(list(ranks.values()), list("1234567"))

    def test_remap_rotates_letters_without_changing_topic_order(self):
        for lang in probe.pilot.audit.LANGUAGES:
            _, topics, _ = probe.menu(lang)
            rules, inverse, ranks = probe.plan(lang, "remap")
            self.assertEqual([x[2:] for x in rules.splitlines()[1][:-1].split("; ")], list(topics))
            self.assertEqual(list(inverse.values()), list(probe.pilot.CODES))
            self.assertEqual(inverse["E"], "D")
            self.assertEqual(ranks["E"], "4")
            self.assertTrue(all(k != v for k, v in inverse.items()))

    def test_order_and_both_change_topic_position_without_permuting_text(self):
        lang = "eng_Latn"
        _, topics, _ = probe.menu(lang)
        for option in ("reorder", "both"):
            rules, inverse, ranks = probe.plan(lang, option)
            self.assertEqual([x[2:] for x in rules.splitlines()[1][:-1].split("; ")],
                             list(topics[2:] + topics[:2]))
            self.assertEqual(inverse, probe.plan(lang, "original" if option == "reorder" else "remap")[1])
            self.assertTrue(all(v != probe.plan(lang, "original" if option == "reorder" else "remap")[2][k]
                                for k, v in ranks.items()))
            self.assertTrue(probe.render(lang, "A health; E sports.", rules).endswith(
                "A health; E sports.\n/no_think<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"))

    def test_control_markers_still_block_all_renders(self):
        for option in probe.ARMS:
            lang = "hun_Latn"
            with self.assertRaisesRegex(ValueError, "control marker"):
                probe.render(lang, "<|", probe.plan(lang, option)[0])
