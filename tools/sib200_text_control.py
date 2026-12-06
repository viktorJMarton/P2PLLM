"""Fixed bilingual public-dev text substitution, with the frozen Qwen scorer."""

import argparse
import hashlib
import json
from math import fsum, isfinite
import os
from pathlib import Path
import random
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import sib200_semantic_continuations as sem

base, pilot = sem.base, sem.pilot
WORK = sem.shared.WORK
PLAN = WORK / "sib200-text-control-plan-20261206.md"
REFERENCE = WORK / "sib200-semantic-repeat-run-20261206.json"
REFERENCE_SHA = "65e100548e5650f581be713e9599e4c490338fdee1f5f2e882d4c76b5367fddc"
ASSIGNMENT_SHA = "d9cbbbe4818edd76b7344c678b08646fe6901bb8f2f26a59c711b36574b5f5c6"
LANGUAGES = pilot.audit.LANGUAGES


def assignment(indices):
    indices = sorted(indices)
    if len(indices) < 2 or len(set(indices)) != len(indices):
        raise ValueError("need distinct group IDs")
    order = sorted(indices, key=lambda i: (
        hashlib.sha256(f"sib200-text-control-v1:20261206:{i}".encode("ascii")).digest(), i))
    return dict(zip(order, order[1:] + order[:1], strict=True))


def assignment_sha(donors):
    return pilot.audit.sha(json.dumps(sorted(donors.items()), separators=(",", ":")).encode("ascii"))


def observations(groups, scored, donors):
    ids = sorted(groups)
    if (set(donors) != set(ids) or set(donors.values()) != set(ids)
            or any(i == donors[i] for i in ids) or set(groups.values()) != set(pilot.CODES)):
        raise ValueError("invalid donor assignment or group coverage")
    result, deltas = {}, {}
    for language in LANGUAGES:
        scores = scored[language]
        if set(scores) != set(ids):
            raise ValueError("missing score rows")
        winners = {i: pilot.choose_code(scores[i]) for i in ids}

        def margin(anchor, source):
            true = pilot.CODES.index(groups[anchor])
            row = scores[source]
            return row[true] - max(value for j, value in enumerate(row) if j != true)

        matching = [margin(i, i) for i in ids]
        substituted = [margin(i, donors[i]) for i in ids]
        deltas[language] = [a-b for a, b in zip(matching, substituted, strict=True)]
        result[language] = {
            "matching": pilot.metrics(groups, winners, ids),
            "substituted": pilot.metrics(groups, {i: winners[donors[i]] for i in ids}, ids),
            "winner_flips": sum(winners[i] != winners[donors[i]] for i in ids),
            "matching_mean_margin": fsum(matching) / len(ids),
            "substituted_mean_margin": fsum(substituted) / len(ids),
        }
    en, hu = LANGUAGES
    contrasts = {**deltas, "eng_minus_hun": [
        a-b for a, b in zip(deltas[en], deltas[hu], strict=True)]}
    if not all(isfinite(x) for v in contrasts.values() for x in v):
        raise ValueError("nonfinite margin contrast")
    rng = random.Random(pilot.BOOTSTRAP_SEED)
    draws = {k: [] for k in contrasts}
    for _ in range(pilot.BOOTSTRAP_ROUNDS):
        sample = rng.choices(range(len(ids)), k=len(ids))
        for key, values in contrasts.items():
            draws[key].append(fsum(values[i] for i in sample) / len(ids))
    intervals = {}
    for key, values in contrasts.items():
        ordered = sorted(draws[key])
        intervals[key] = {"estimate": fsum(values) / len(ids),
                          "descriptive95": [ordered[int((len(ordered)-1)*q)] for q in (0.025, 0.975)]}
    return result, intervals


def run(data_root, model_root, report):
    raw = REFERENCE.read_bytes()
    if pilot.audit.sha(raw) != REFERENCE_SHA:
        raise ValueError("archived cold repeat identity changed")
    reference = json.loads(raw)
    groups, rows = base.read_dev(data_root)
    donors = assignment(groups)
    if assignment_sha(donors) != ASSIGNMENT_SHA:
        raise ValueError("frozen assignment changed")
    report.update(groups=len(groups), dataset_revision=pilot.audit.REVISION,
                  group_ids_sha256=base.DEV_IDS_SHA, assignment_sha256=ASSIGNMENT_SHA,
                  plan_sha256=pilot.audit.sha(PLAN.read_bytes()), cold_repeat_sha256=REFERENCE_SHA,
                  same_topic_substitutions=sum(groups[i] == groups[j] for i,j in donors.items()),
                  bootstrap_seed=pilot.BOOTSTRAP_SEED, bootstrap_draws=pilot.BOOTSTRAP_ROUNDS,
                  tolerances={}, phase="load")
    torch, model = base.linux.load_pinned_cpu(model_root, 0, 4, False, report)
    encode, _, provenance = pilot.pinned_encoding(model_root)
    report.update(**provenance, phase="forward")
    for key in ("model_state", "checkpoint_sha256", "tokenizer_sha256", "lock_sha256"):
        if report[key] != reference[key]:
            raise ValueError("cold repeat model provenance differs")
    start = time.monotonic()
    scored = {}
    with torch.inference_mode():
        for language in LANGUAGES:
            scored[language] = {}
            check = report["tolerances"][language] = {}
            for i in (None, *sorted(groups)):
                prefix, labels = sem.prompt(language, sem.NEUTRAL if i is None else rows[language][i])
                ids, tails = sem.continuations(encode, prefix, labels)
                fast = sem.cached_scores(torch, model, ids, tails)
                lengths = tuple(map(len, tails))
                if i is None or i == min(groups):
                    errors = check["neutral" if i is None else "first"] = {
                        "uncached_max_abs": sem.score_error(fast, sem.uncached_scores(torch, model, ids, tails)),
                        "reverse_order_max_abs": sem.score_error(
                            fast, sem.cached_scores(torch, model, ids, tails[::-1])[::-1]),
                    }
                    if max(errors.values()) > sem.SCORE_TOLERANCE:
                        raise ValueError("frozen semantic scorer tolerance exceeded")
                if i is None:
                    prior, held_lengths = fast, lengths
                else:
                    if held_lengths != lengths:
                        raise ValueError("candidate lengths changed across prompts")
                    scored[language][i] = [a-b for a,b in zip(fast, prior, strict=True)]
    summary, intervals = observations(groups, scored, donors)
    if any(summary[l]["matching"] != reference["paired_comparisons"]["neutral_adjusted"]
           ["languages"][l]["candidate"] for l in LANGUAGES):
        raise ValueError("matching-arm metrics differ from cold repeat")
    if base.ref.model_state_fingerprint(model) != report["model_state"]:
        raise base.ref.CheckError("immutable_base_reference_changed")
    report.update(status="observed", phase="complete", elapsed_s=round(time.monotonic()-start, 3),
                  matching_aggregate_exact=True, frozen_model_state_unchanged=True,
                  language_summary=summary, matching_minus_substituted_margin=intervals)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("data_root", "model_root", "receipt"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    report = {"schema_version": 1, "run_kind": "unchanged_qwen_text_substitution_dev",
              "status": "failed", "phase": "preconditions", "split": "dev",
              "training_run": False, "test_evaluated": False, "data_payload_saved": False}
    with args.receipt.open("x", encoding="utf-8") as destination:
        with open(os.devnull, "w", encoding="utf-8") as null:
            os.dup2(null.fileno(), 1)
            os.dup2(null.fileno(), 2)
        try:
            run(args.data_root, args.model_root, report)
        except Exception as error:
            report["error_details"] = base.ref.guards.exception_details(error)
        finally:
            json.dump(report, destination, indent=2, allow_nan=False)
            destination.write("\n")
    return 0 if report["status"] == "observed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
