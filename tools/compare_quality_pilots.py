"""Compare two complete fixed public FLOAT pilots; never echo report payloads."""
import argparse
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import quality_pilot as pilot, quality_reference as ref

HEX = re.compile(r"[0-9a-f]{64}")
DIGESTS = ("fixture_sha256", "input_token_ids_sha256", "generated_token_ids_sha256",
           "answer_raw_sha256", "answer_sha256")
CASE_FIELDS = (*DIGESTS, "generated_tokens", "stop_reason", "deterministic_match",
               "pathological_repetition_flag", "directive_fragment_flag")
RUN_FIELDS = ("artifact_sha256", "harness_sha256", "pilot_harness_sha256", "public_corpus_sha256")
MODEL_FIELDS = ("model_revision", "checkpoint_sha256", "cases_sha256", "model_state",
                "dtype", "do_sample", "max_new_tokens", "eos_token_ids")


def digest(value):
    return isinstance(value, str) and HEX.fullmatch(value) is not None


def require(condition):
    if not condition:
        raise ValueError("invalid_or_incomplete_pilot_receipt")


def validated(report, fixtures):
    result = report["result"]
    require(report["schema_version"] == 1 and report["work_id"] == "WORK-0002" and
            report["run_kind"] == "pinned_float_public_pilot" and report["status"] == "observed" and
            type(report["worker_exit_code"]) is int and report["worker_exit_code"] == 0 and
            result["status"] == "observed" and report["raw_answer_saved"] is False and
            result["raw_answer_saved"] is False and type(report["seed"]) is int and
            report["seed"] in (0, 1) and type(result["seed"]) is int and result["seed"] == report["seed"])
    artifacts = report["artifact_sha256"]
    require(isinstance(artifacts, dict) and bool(artifacts) and all(map(digest, artifacts.values())) and
            all(digest(report[key]) for key in RUN_FIELDS[1:]) and
            report["public_corpus_sha256"] == pilot.CORPUS_SHA256 and
            result["model_revision"] == ref.MODEL_REVISION and
            digest(result["checkpoint_sha256"]) and
            result["checkpoint_sha256"] == artifacts.get("model.safetensors") and
            result["cases_sha256"] == ref.text_digest(json.dumps(fixtures, ensure_ascii=False, separators=(",", ":"))) and
            result["dtype"] == "float32" and result["do_sample"] is False and
            result.get("generation_mode") == "greedy_search" and result.get("generation_model_defaults") is False and
            result["max_new_tokens"] == ref.MAX_NEW_TOKENS and result["eos_token_ids"] == [ref.EOS_ID])
    require(isinstance(result["python_version"], str) and
            re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", result["python_version"]) is not None and
            isinstance(result["package_versions"], dict) and bool(result["package_versions"]) and
            all(isinstance(v, str) and bool(v) for v in result["package_versions"].values()))
    state = result["model_state"]
    require(state["format"] == "named-parameters-and-all-buffers-v1" and digest(state["sha256"]) and
            all(type(state[k]) is int and state[k] > 0 for k in ("tensor_count", "tensor_bytes")))
    counts = result["loading_counts"]
    require(set(counts) == {"missing_keys", "unexpected_keys", "mismatched_keys", "error_msgs"} and
            all(type(n) is int and n == 0 for n in counts.values()))
    cases = result["cases"]
    require(tuple(case["id"] for case in cases) == pilot.CASE_IDS)
    for case, fixture in zip(cases, fixtures, strict=True):
        expected_match = case["deterministic_match"]
        require(all(digest(case[k]) for k in DIGESTS) and
                case["fixture_sha256"] == ref.text_digest(pilot.render_case(fixture)) and
                type(case["generated_tokens"]) is int and 0 < case["generated_tokens"] <= ref.MAX_NEW_TOKENS and
                case["stop_reason"] in ("eos", "token_budget", "unexpected") and
                case["raw_answer_saved"] is False and
                type(case["pathological_repetition_flag"]) is bool and
                type(case["directive_fragment_flag"]) is bool and
                (expected_match is None if fixture["expected_kind"] == "review" else type(expected_match) is bool))
    return result


def compare(first, second):
    fixtures = pilot.load_cases(ref.ROOT)
    left, right = (validated(report, fixtures) for report in (first, second))
    require((left["seed"], right["seed"]) == (0, 1))
    require(all(first[key] == second[key] for key in RUN_FIELDS))
    require(all(left[key] == right[key] for key in ("package_versions", "python_version")))
    changes = [key for key in MODEL_FIELDS if left[key] != right[key]]
    per_case = []
    for case_id, a, b in zip(pilot.CASE_IDS, left["cases"], right["cases"], strict=True):
        different = [key for key in CASE_FIELDS if a[key] != b[key]]
        if different:
            per_case.append({"id": case_id, "different_fields": different})
    return {"schema_version": 1, "work_id": "WORK-0002",
            "status": "diverged" if changes or per_case else "matched",
            "scope": "seed_controlled_host_repeatability_only",
            "quality_acceptance": "not_assessed",
            "model_fields_differing": changes, "cases_differing": per_case}


def read_report(path):
    with open(path, "rb") as stream:
        raw = stream.read(1024 * 1024 + 1)
    require(len(raw) <= 1024 * 1024)
    return json.loads(raw)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("seed_0_report")
    parser.add_argument("seed_1_report")
    args = parser.parse_args()
    try:
        result = compare(read_report(args.seed_0_report), read_report(args.seed_1_report))
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError, ref.CheckError):
        print("invalid_or_incompatible_pilot_receipts", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "matched" else 1


if __name__ == "__main__":
    raise SystemExit(main())
