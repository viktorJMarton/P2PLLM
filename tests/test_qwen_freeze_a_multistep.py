import hashlib
import unittest

from tools import qwen_freeze_a_multistep as multi


class QwenMultistepTests(unittest.TestCase):
    def test_exact_frozen_recipe(self):
        p = multi.one.WORK / "qwen-multistep-dev-control.md"
        self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(), multi.RECIPE_SHA256)

    def test_deterministic_balanced_groups_and_bilingual_exposure(self):
        topics = dict(enumerate(list(multi.pilot.LABEL_CODES.values()) * 4))
        groups = multi.balanced_groups(topics)
        self.assertEqual(groups, multi.balanced_groups(dict(reversed(list(topics.items())))))
        self.assertFalse(set(groups[0]) & set(groups[1]))
        texts = {lang: dict.fromkeys(topics, "Synthetic content.") for lang in multi.pilot.audit.LANGUAGES}
        encode = lambda x: [ord(c) for c in x]
        tokens = multi.pilot.label_token_ids(encode, set())
        for group in groups:
            self.assertEqual({topics[i] for i in group}, multi.pilot.audit.LABELS)
            rows = list(multi.training_rows(encode, tokens, topics, texts, group))
            self.assertEqual(len(rows), 14)
            self.assertEqual(len(rows) * 2 * multi.STEPS, 56)
            self.assertEqual([(i, lang) for i, lang, _, _ in rows],
                             [(i, lang) for i in group for lang in multi.pilot.audit.LANGUAGES])

    def test_class_missing_after_partition_is_denied(self):
        with self.assertRaisesRegex(ValueError, "class missing"):
            multi.balanced_groups({0: "politics", 1: "politics"})

    def test_comparison_reports_only_aggregate_results_and_matches_identical_arms(self):
        truth = dict(enumerate(multi.pilot.CODES * 2))
        pred = {lang: truth.copy() for lang in multi.pilot.audit.LANGUAGES}
        report = multi.comparisons(truth, {"unchanged": pred, "federated": pred})
        self.assertEqual(report["unchanged"]["scores"], report["federated"]["scores"])
        self.assertEqual(report["federated"]["vs_unchanged_dev"]["mean_language_macro_f1_delta"], 0)
        self.assertFalse(report["federated"]["vs_unchanged_dev"]["research_signal_threshold_met"])


if __name__ == "__main__":
    unittest.main()
