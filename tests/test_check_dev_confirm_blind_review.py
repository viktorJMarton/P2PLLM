import json
import unittest

from tools import check_dev_confirm_blind_review as review


class BlindedReviewTests(unittest.TestCase):
    def package(self, count=12):
        rows, evidence = [], []
        for topic_index, label in enumerate(review.paired.TOPICS):
            for i in range(count):
                key = f"example-{topic_index}-{i}"
                rows.append(dict(group=key, source_cluster=review.cohort.sha(key.encode()), label=label,
                                 translations={"eng_Latn": "Fixture English", "hun_Latn": "Minta magyar"}))
                evidence.append(dict(group=key, origin_review="verified",
                                     votes={role: dict(labels={lang: label for lang in review.paired.LANGUAGES},
                                                       translation="equivalent") for role in review.REVIEWERS}))
        self.rows, self.evidence = rows, evidence

    def audit(self, **overrides):
        raw = json.dumps(self.rows).encode()
        record = {"schema_version": 1, "candidate_sha256": review.cohort.sha(raw), "groups": self.evidence, **overrides}
        return review.validate(raw, json.dumps(record).encode())

    def test_exact_paired_support_and_output_scope(self):
        self.package()
        report = self.audit()
        self.assertEqual(report["status"], "review_metadata_consistent")
        self.assertEqual(set(report["reviewed_topic_counts"].values()), {12})
        self.assertFalse(report["human_review_or_rights_attested_by_tool"])
        self.assertFalse(report["model_scored"])
        self.assertNotIn("example-", json.dumps(report))

    def test_excludes_whole_pair_and_preserves_fixed_floor(self):
        self.package()
        self.evidence[0]["votes"]["reviewer_1"]["labels"]["eng_Latn"] = "ambiguous"
        result = self.audit()
        self.assertEqual(result["status"], "insufficient_reviewed_support")
        self.assertEqual(result["exclusion_counts"], {"ambiguous_or_disagreement": 1})
        self.assertEqual(result["reviewed_topic_counts"][self.rows[0]["label"]], 11)

    def test_no_silent_removal_with_sufficient_remainder(self):
        self.package(13)
        self.evidence[0]["votes"]["reviewer_2"]["translation"] = "translation_mismatch"
        result = self.audit()
        self.assertEqual(result["status"], "exclusions_need_final_freeze")
        self.assertEqual(result["exclusion_counts"], {"translation_mismatch_or_unresolved": 1})

    def test_rejects_repeated_origins_changed_inputs_and_prediction_leak(self):
        self.package()
        with self.assertRaises(ValueError):
            self.audit(candidate_sha256="1"*64)
        self.rows[1]["source_cluster"] = self.rows[0]["source_cluster"]
        with self.assertRaises(ValueError):
            self.audit()
        self.package()
        self.evidence[0]["votes"]["reviewer_1"]["predictions"] = {}
        with self.assertRaises(ValueError):
            self.audit()

    def test_disagreeing_supplied_gold_not_automatically_relabelled(self):
        self.package()
        self.rows[0]["label"] = self.rows[-1]["label"]
        result = self.audit()
        self.assertEqual(result["status"], "insufficient_reviewed_support")
        self.assertEqual(result["exclusion_counts"], {"proposed_label_disagrees": 1})
