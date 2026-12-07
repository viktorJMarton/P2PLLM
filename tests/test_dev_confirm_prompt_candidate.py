from contextlib import nullcontext
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from tools import dev_confirm_prompt_candidate as candidate

EN, HU = candidate.EN, candidate.HU


class PromptCandidateTests(unittest.TestCase):
    def test_exact_arm_routing_and_train_only_predictions(self):
        calls = []
        codes = iter(candidate.sem.pilot.CODES[:3])

        def qwen(block, text):
            calls.append((block, text))
            return next(codes)

        nb = {EN: lambda text: candidate.sem.pilot.CODES[3],
              HU: lambda text: candidate.sem.pilot.CODES[4]}
        result = candidate.predict_paired_group({EN: "English fixture", HU: "HU fixture"}, qwen, nb)
        self.assertEqual(calls, [(EN, "English fixture"), (HU, "HU fixture"), (EN, "HU fixture")])
        self.assertEqual(result["unchanged_qwen"][EN], result["candidate"][EN])
        self.assertNotEqual(result["unchanged_qwen"][HU], result["candidate"][HU])
        self.assertEqual(tuple(result["train_only_nb"].values()), tuple(candidate.sem.pilot.CODES[3:5]))

    def test_close_logits_with_changed_adjusted_winner_fail(self):
        cfg = SimpleNamespace(inference_mode=nullcontext)
        model = SimpleNamespace(training=False)
        tails = [(i,) for i in range(len(candidate.sem.pilot.CODES))]

        def cached(torch, model, ids, requested):
            return [0.0 if ids == [0] else {0: .0001, 1: .0002}.get(k, -1.0)
                    for (k,) in requested]

        def serial(torch, model, ids, requested):
            return [0.0 if ids == [0] else {0: .0002, 1: .0001}.get(k, -1.0)
                    for (k,) in requested]

        def encode_block(_encode, prompt, labels):
            return [0 if candidate.sem.NEUTRAL in prompt else 1], tails

        with patch.object(candidate.sem, "continuations", encode_block), \
                patch.object(candidate.sem, "cached_scores", cached), \
                patch.object(candidate.sem, "uncached_scores", serial):
            classify = candidate.prepare_qwen(cfg, model, None)
            with self.assertRaisesRegex(ValueError, "depends on scoring path"):
                classify(EN, "Fabricated input")

    def test_missing_pairs_and_unknown_labels_fail(self):
        code = candidate.sem.pilot.CODES[0]
        with self.assertRaisesRegex(ValueError, "aligned"):
            candidate.predict_paired_group({EN: "text"}, lambda *_: code, {EN: str, HU: str})
        with self.assertRaisesRegex(ValueError, "unknown"):
            candidate.predict_paired_group({EN: "one", HU: "two"}, lambda *_: "?", {EN: str, HU: str})


if __name__ == "__main__":
    unittest.main()
