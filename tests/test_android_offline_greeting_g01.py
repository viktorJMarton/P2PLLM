import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_android_offline_ui_smoke import complete
from tools import check_android_acceptance_lanes as lanes, check_android_offline_ui_smoke as smoke


def greeting(**changes):
    return {"fixture_id": "G01", "completion": "completed", "short_coherent_hungarian": True,
            "max_repeated_word_trigram": 1, "directive_or_protocol_fragment": False} | changes


class OfflineGreetingTest(unittest.TestCase):
    def test_legacy_and_lifecycle_pass_dont_establish_greeting(self):
        self.assertEqual(smoke.classify(complete())["greeting_g01_status"], "not_provided")
        not_run = greeting(completion="not_run", short_coherent_hungarian=None,
                           max_repeated_word_trigram=None, directive_or_protocol_fragment=None)
        result = smoke.classify(complete() | {"greeting_g01": not_run})
        self.assertEqual((result["status"], result["greeting_g01_status"]), ("operator_reported_pass", "not_run"))

    def test_bound_report_requires_coherence_no_repetition_and_no_fragments(self):
        variants = [({}, "operator_reported_pass"), ({"max_repeated_word_trigram": 2}, "operator_reported_pass"),
                    ({"max_repeated_word_trigram": 3}, "failed"), ({"max_repeated_word_trigram": 38}, "failed"),
                    ({"short_coherent_hungarian": False}, "failed"), ({"directive_or_protocol_fragment": True}, "failed"),
                    ({"short_coherent_hungarian": None}, "inconclusive")]
        for variant, expected in variants:
            with self.subTest(variant=variant):
                result = smoke.classify(complete() | {"greeting_g01": greeting(**variant)})
                self.assertEqual((result["status"], result["greeting_g01_status"]), ("operator_reported_pass", expected))

    def test_greeting_hardware_and_exact_install_cannot_be_inferred(self):
        for fields in ({"offline_throughout": False}, {"device_kind": "emulator"},
                       {"install_binding": "conflict"}, {"certificate_sha256": None}):
            with self.subTest(fields=fields):
                result = smoke.classify(complete() | fields | {"greeting_g01": greeting()})
                self.assertEqual(result["greeting_g01_status"], "inconclusive")

    def test_timeout_and_error_need_no_answer_fields(self):
        for completion in ("timed_out", "error"):
            applied = greeting(completion=completion, short_coherent_hungarian=None,
                               max_repeated_word_trigram=None, directive_or_protocol_fragment=None)
            self.assertEqual(smoke.classify(complete() | {"greeting_g01": applied})["greeting_g01_status"], "failed")

    def test_no_raw_answer_unknown_fixture_or_impossible_result(self):
        for variant in ({"fixture_id": "other"}, {"raw_answer": "disallowed"},
                        {"max_repeated_word_trigram": True}, {"completion": "not_run"}):
            with self.subTest(variant=variant), self.assertRaises(ValueError):
                smoke.classify(complete() | {"greeting_g01": greeting(**variant)})

    def test_explicit_cli_gate_and_lan_stay_independent(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "obs.json"
            path.write_text(json.dumps(complete()))
            for missing_or_failed, expected in ((None, 3), (greeting(max_repeated_word_trigram=38), 1),
                                                (greeting(), 0)):
                record = complete()
                if missing_or_failed is not None:
                    record["greeting_g01"] = missing_or_failed
                path.write_text(json.dumps(record))
                result = subprocess.run([sys.executable, smoke.__file__, str(path), "--require-greeting"],
                                        capture_output=True, text=True, check=False)
                self.assertEqual(result.returncode, expected)
                summary, code = lanes.summarize(path)
                self.assertEqual((code, summary["standalone_lan_lab"], summary["device_attested"]),
                                 (3, "not_provided", False))
                self.assertEqual(summary["offline_greeting_g01"], json.loads(result.stdout)["greeting_g01_status"])


if __name__ == "__main__":
    unittest.main()
