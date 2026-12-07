import json
import unittest

from tools import score_dev_confirm_paired as scores


def fixture(negative=False):
    data = {"schema_version": 1, "groups": []}
    for topic_i, topic in enumerate(scores.TOPICS):
        for i in range(12):
            other = scores.TOPICS[(topic_i+1) % len(scores.TOPICS)]
            key = f"synthetic-{topic_i}-{i}"
            if negative:
                bad_base = (i<8, i==0)
                bad_cand = (i==0, i<3)
            else:
                bad_base = (i<4, i<4)
                bad_cand = (i==0, i==0)
            arms = {name: {lang: other if wrong else topic
                           for lang, wrong in zip(scores.LANGUAGES, incorrect, strict=True)}
                    for name, incorrect in zip(scores.ARMS, (bad_base, bad_cand, (i<2,i<2)), strict=True)}
            data["groups"].append({"group": key, "source_cluster": scores.cohort.sha(key.encode()),
                                   "label": topic, "predictions": arms})
    return data


def parsed(data):
    return scores.parse(json.dumps(data).encode())


class PairedConfirmationTests(unittest.TestCase):
    def test_stratified_deterministic_improvement_and_nb_control(self):
        data = fixture()
        observed = scores.score(parsed(data))
        data["groups"].reverse()
        self.assertEqual(observed, scores.score(parsed(data)))
        self.assertEqual(observed["status"], "exploratory_gate_met")
        self.assertAlmostEqual(observed["candidate_vs_unchanged"]["mean"]["delta"], .25)
        self.assertAlmostEqual(observed["candidate_vs_train_only_nb_point_delta"]["hun_Latn"], 1/12)
        self.assertEqual(observed["groups"], 84)
        self.assertFalse(observed["release_approved"])

    def test_gain_cannot_hide_hungarian_regression(self):
        result = scores.score(parsed(fixture(negative=True)))
        self.assertGreater(result["candidate_vs_unchanged"]["mean"]["delta"], .03)
        self.assertLess(result["candidate_vs_unchanged"]["hun_Latn"]["delta"], -.02)
        self.assertEqual(result["status"], "exploratory_gate_not_met")

    def test_missing_support_and_constant_interval_are_inconclusive(self):
        data = fixture()
        data["groups"].pop()
        self.assertEqual(scores.score(parsed(data))["status"], "inconclusive_insufficient_class_support")
        data = fixture()
        for row in data["groups"]:
            row["predictions"]["candidate"] = row["predictions"]["unchanged_qwen"]
        self.assertEqual(scores.score(parsed(data))["status"], "inconclusive_degenerate_mean_interval")

    def test_duplicate_origin_or_missing_language_rejected(self):
        data = fixture()
        data["groups"][1]["source_cluster"] = data["groups"][0]["source_cluster"]
        with self.assertRaisesRegex(ValueError, "source cluster"):
            parsed(data)
        data = fixture()
        del data["groups"][1]["predictions"]["candidate"]["eng_Latn"]
        with self.assertRaisesRegex(ValueError, "paired language"):
            parsed(data)


if __name__ == "__main__":
    unittest.main()
