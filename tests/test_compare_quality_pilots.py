"""Synthetic receipts only: no model, device, or network execution."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tools import compare_quality_pilots as comparison
from tools import quality_pilot as pilot, quality_reference as ref


def receipt(seed):
    fixtures = pilot.load_cases(ref.ROOT)
    digest = "a" * 64
    rows = []
    for case in fixtures:
        row = dict.fromkeys(comparison.DIGESTS, digest)
        row.update(id=case["id"], fixture_sha256=ref.text_digest(pilot.render_case(case)),
                   generated_tokens=1, stop_reason="eos", raw_answer_saved=False,
                   pathological_repetition_flag=False, directive_fragment_flag=False,
                   deterministic_match=None if case["expected_kind"] == "review" else True)
        rows.append(row)
    return dict(schema_version=1, work_id="WORK-0002", seed=seed, status="observed",
                run_kind="pinned_float_public_pilot", worker_exit_code=0, raw_answer_saved=False,
                artifact_sha256={"model.safetensors": digest}, harness_sha256=digest,
                pilot_harness_sha256=digest, public_corpus_sha256=pilot.CORPUS_SHA256,
                result=dict(seed=seed, status="observed", raw_answer_saved=False,
                            model_revision=ref.MODEL_REVISION, checkpoint_sha256=digest,
                            cases_sha256=ref.text_digest(json.dumps(fixtures, ensure_ascii=False, separators=(",", ":"))),
                            dtype="float32", do_sample=False, generation_mode="greedy_search", generation_model_defaults=False,
                            max_new_tokens=ref.MAX_NEW_TOKENS,
                            eos_token_ids=[ref.EOS_ID], python_version="3.12.0",
                            package_versions={"torch": "synthetic"},
                            model_state=dict(format="named-parameters-and-all-buffers-v1",
                                             sha256=digest, tensor_count=1, tensor_bytes=4),
                            loading_counts=dict.fromkeys(("missing_keys", "unexpected_keys",
                                                          "mismatched_keys", "error_msgs"), 0),
                            cases=rows))


class ComparePilotsTests(unittest.TestCase):
    def setUp(self):
        self.first, self.second = receipt(0), receipt(1)

    def test_exact_agreement_is_not_quality_acceptance(self):
        both = deepcopy((self.first, self.second))
        for report in both:
            report["result"]["cases"][0]["pathological_repetition_flag"] = True
        report = comparison.compare(*both)
        self.assertEqual(report["status"], "matched")
        self.assertEqual(report["quality_acceptance"], "not_assessed")

    def test_same_score_still_detects_input_token_generation_and_model_drift(self):
        self.second["result"]["model_state"]["sha256"] = "b" * 64
        row = self.second["result"]["cases"][0]
        row["input_token_ids_sha256"] = row["generated_token_ids_sha256"] = "b" * 64
        row["answer_raw_sha256"] = "c" * 64
        row["stop_reason"] = "unexpected"
        report = comparison.compare(self.first, self.second)
        self.assertEqual(report["status"], "diverged")
        self.assertEqual(report["model_fields_differing"], ["model_state"])
        self.assertEqual(report["cases_differing"], [{"id": "G01", "different_fields": [
            "input_token_ids_sha256", "generated_token_ids_sha256", "answer_raw_sha256", "stop_reason"]}])

    def test_rejects_bad_runs_and_confounded_comparisons(self):
        mutations = (
            lambda r: r.update(worker_exit_code=1),
            lambda r: r.update(pilot_harness_sha256="b" * 64),
            lambda r: r.update(seed=0),
            lambda r: r["result"].update(python_version="3.12.1"),
            lambda r: r["result"]["loading_counts"].update(missing_keys=1),
            lambda r: r["result"].pop("generation_mode"),
            lambda r: r["result"].update(generation_mode="sample"),
            lambda r: r["result"].update(generation_model_defaults=True),
            lambda r: r["result"]["cases"].pop(),
            lambda r: r["result"]["cases"][0].update(fixture_sha256="b" * 64),
            lambda r: r["result"]["cases"][0].update(raw_answer_saved=True),
        )
        for mutate in mutations:
            other = deepcopy(self.second)
            mutate(other)
            with self.subTest(other=mutate), self.assertRaises(ValueError):
                comparison.compare(self.first, other)

    def test_cli_exit_codes_and_never_echoes_arbitrary_receipt_text(self):
        with tempfile.TemporaryDirectory() as temporary:
            a, b = [Path(temporary) / f"{n}.json" for n in (0, 1)]
            a.write_text(json.dumps(self.first))
            tool = ref.ROOT / "tools/compare_quality_pilots.py"
            self.second["ignored"] = "PRIVATE_PAYLOAD_CANARY"
            for expected, mutate in (
                (0, lambda: None),
                (1, lambda: self.second["result"]["cases"][0].update(answer_sha256="b" * 64)),
                (2, lambda: self.second.update(status="PRIVATE_PAYLOAD_CANARY")),
            ):
                mutate()
                b.write_text(json.dumps(self.second))
                result = subprocess.run([sys.executable, "-I", str(tool), str(a), str(b)],
                                        capture_output=True, text=True, cwd=temporary, check=False)
                self.assertEqual(result.returncode, expected)
                self.assertNotIn("PRIVATE_PAYLOAD_CANARY", result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
