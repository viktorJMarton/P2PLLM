import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import run_dev_confirm_cohort as runner


def group_data():
    def digest(value):
        return hashlib.sha256(value.encode()).hexdigest()

    return [{"group": f"group-{topic}-{i}", "source_cluster": digest(f"source-{topic}-{i}"),
             "label": label,
             "translations": {lang: digest(f"{lang}-{topic}-{i}") for lang in runner.paired.LANGUAGES}}
            for topic, label in enumerate(runner.paired.TOPICS)
            for i in range(runner.paired.MIN_PER_TOPIC)]


class DevConfirmCohortTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.candidate_file = self.root / "candidate.json"
        self.rows = group_data()
        self.offline = patch.dict("os.environ", {"HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1"})
        self.reference = patch.object(runner.isolation, "read_reference", return_value={"train": [], "dev": []})
        self.offline.start()
        self.reference.start()
        self.addCleanup(self.offline.stop)
        self.addCleanup(self.reference.stop)

    def invoke(self, rows):
        raw = json.dumps(rows).encode()
        self.candidate_file.write_bytes(raw)
        return runner.measure(self.candidate_file, runner.isolation.sha(raw), self.root, self.root)

    def test_complete_ordered_aggregate_and_no_per_group_output(self):
        calls = []
        code = runner.candidate.sem.pilot.CODES[0]

        def classify(block, text):
            calls.append((block, text))
            return code

        with patch.object(runner, "fit_train_only",
                          return_value={l: lambda _: code for l in runner.paired.LANGUAGES}) as fit, \
                patch.object(runner, "load_models", return_value=(classify, lambda: calls.append("after"))):
            report = self.invoke(list(reversed(self.rows)))
        fit.assert_called_once_with(self.root)
        self.assertEqual(len(calls), 3 * len(self.rows) + 1)
        self.assertEqual(calls[-1], "after")
        self.assertEqual(report["groups"], len(self.rows))
        self.assertTrue(report["unchanged_english_reused"])
        self.assertIn("train_only_nb", report["arms_macro_f1"][runner.candidate.EN])
        self.assertFalse(report["source_approval_performed"])
        self.assertNotIn(self.rows[0]["group"], json.dumps(report))

    def test_bad_support_and_duplicate_origin_fail_before_model_load(self):
        with patch.object(runner, "load_models") as loader, patch.object(runner, "fit_train_only") as fit:
            with self.assertRaisesRegex(ValueError, "support"):
                self.invoke(self.rows[:-1])
            self.rows[1]["source_cluster"] = self.rows[0]["source_cluster"]
            with self.assertRaisesRegex(ValueError, "overlap"):
                self.invoke(self.rows)
        loader.assert_not_called()
        fit.assert_not_called()

    def test_state_check_failure_prevents_return_of_aggregate(self):
        code = runner.candidate.sem.pilot.CODES[0]

        def fail():
            raise ValueError("state changed")

        with patch.object(runner, "fit_train_only",
                          return_value={l: lambda _: code for l in runner.paired.LANGUAGES}), \
                patch.object(runner, "load_models", return_value=(lambda *_: code, fail)), \
                patch.object(runner.paired, "score") as aggregate:
            with self.assertRaisesRegex(ValueError, "state changed"):
                self.invoke(self.rows)
        aggregate.assert_not_called()
