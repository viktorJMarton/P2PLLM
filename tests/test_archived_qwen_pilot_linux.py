import subprocess
import unittest
from unittest.mock import patch

from tools import check_archived_qwen_greeting_linux as worker
from tools import run_archived_qwen_pilot_linux as batch


class ArchivedPilotTest(unittest.TestCase):
    def setUp(self):
        self.cases = batch.pilot.load_cases(batch.ROOT)

    def witness(self, case):
        return {"fixture_id": case["id"], "status": "observed", "phase": "complete",
                "fixture_sha256": batch.text_digest(batch.pilot.render_case(case)), "trimmed_answer_sha256": "a" * 64,
                "profile": batch.PROFILE, "raw_answer_saved": False, "coherence": "not_rated",
                "input_sha256": {name: pin[1] for name, pin in batch.ARCHIVED_INPUTS.items()},
                "observed_missing_operators": [], "deterministic_match": True,
                "trimmed_answer_bytes": 4, "runner_prompt_tokens": 20, "runner_generated_stat": 4,
                "callback_chunks": 5, "max_repeated_word_trigram": 0, "pathological_repetition_flag": False,
                "directive_or_protocol_fragment": False, "decoded_marker_seen": True, **batch.RUNTIME_PINS}

    def test_exact_and_json_predicates_apply_only_to_frozen_case(self):
        self.assertTrue(worker.summarize(["42  ", "<|im_end|>"], self.cases[1])["deterministic_match"])
        self.assertFalse(worker.summarize(["42 körte"], self.cases[1])["deterministic_match"])
        case = self.cases[6]
        self.assertTrue(worker.summarize(['{"kor":31,"nev":"Éva"}'], case)["deterministic_match"])
        self.assertFalse(worker.summarize(['{"kor":31,"kor":31,"nev":"Éva"}'], case)["deterministic_match"])
        self.assertFalse(worker.summarize(["<|im_end|>"], self.cases[1])["deterministic_match"])
        self.assertIsNone(worker.summarize(["teszt"], self.cases[0])["deterministic_match"])

    def test_receipt_rejects_mismatch_and_keeps_no_payload(self):
        case = self.cases[1]
        row = self.witness(case)
        row["debug_answer"] = "private-example"
        accepted = batch.accepted_row(case, row)
        self.assertEqual(accepted["status"], "observed")
        self.assertNotIn("debug_answer", accepted)
        for key, value in (("fixture_id", "G01"), ("wheel_custom_sha256", "0" * 64),
                           ("max_repeated_word_trigram", 5), ("trimmed_answer_bytes", 16401),
                           ("deterministic_match", None)):
            with self.subTest(key=key):
                self.assertEqual(batch.accepted_row(case, dict(row, **{key: value}))["status"],
                                 "unexpected_worker_receipt")

    def test_aggregate_never_shrinks_the_fixed_denominator(self):
        rows = [{"fixture_id": c["id"], "status": "worker_failed"} for c in self.cases]
        rows[1] = batch.accepted_row(self.cases[1], self.witness(self.cases[1]))
        outcome = batch.summarize(self.cases, rows)
        self.assertEqual((outcome["cases_expected"], outcome["cases_observed"]), (13, 1))
        self.assertEqual((outcome["deterministic_expected"], outcome["deterministic_pass"],
                          outcome["deterministic_unobserved"]), (7, 1, 6))
        with self.assertRaises(ValueError):
            batch.summarize(self.cases, rows[::-1])

    def test_timeout_keeps_case_id_but_no_stdout(self):
        with patch.object(batch.subprocess, "run", side_effect=subprocess.TimeoutExpired("probe", 180, b"secret")):
            self.assertEqual(batch.run_case(self.cases[0], ".", "."), {"fixture_id": "G01", "status": "timeout"})


if __name__ == "__main__":
    unittest.main()
