"""Public dev 2x2 input-language and prompt-block-language Qwen control."""

import argparse
import json
import os
from pathlib import Path
import random
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import sib200_semantic_continuations as sem
from tools import sib200_text_control as prior_run

base, pilot = sem.base, sem.pilot
LANGUAGES = pilot.audit.LANGUAGES
PLAN = sem.shared.WORK / "sib200-crossed-prompt-plan-20261206.md"


def summarize(groups, cells):
    ids = sorted(groups)
    if set(groups.values()) != set(pilot.CODES) or set(cells) != set(LANGUAGES):
        raise ValueError("invalid study coverage")
    for row in cells.values():
        if set(row) != set(LANGUAGES) or any(
            set(pred) != set(ids) or not set(pred.values()) <= set(pilot.CODES)
            for pred in row.values()
        ):
            raise ValueError("invalid crossed cell")

    matrix = {lang: {block: pilot.metrics(groups, pred, ids)
                     for block, pred in row.items()} for lang, row in cells.items()}

    def delta(lang, sample):
        alternate = next(l for l in LANGUAGES if l != lang)
        a = pilot.metrics(groups, cells[lang][lang], sample)
        b = pilot.metrics(groups, cells[lang][alternate], sample)
        return b["macro_f1"] - a["macro_f1"]

    rng = random.Random(pilot.BOOTSTRAP_SEED)
    values = {lang: [] for lang in LANGUAGES}
    for _ in range(pilot.BOOTSTRAP_ROUNDS):
        sample = rng.choices(ids, k=len(ids))
        for lang in LANGUAGES:
            values[lang].append(delta(lang, sample))
    contrasts = {}
    for lang in LANGUAGES:
        draws = sorted(values[lang])
        contrasts[lang] = {
            "delta": delta(lang, ids),
            "descriptive95": [draws[int((len(draws)-1)*q)] for q in (0.025, 0.975)],
        }
    return matrix, contrasts


def parity(torch, model, ids, tails, fast):
    return {
        "uncached_max_abs": sem.compare_scores(fast, sem.uncached_scores(torch, model, ids, tails)),
        "reverse_order_max_abs": sem.compare_scores(
            fast, sem.cached_scores(torch, model, ids, tails[::-1])[::-1]),
    }


def run(data_root, model_root, report):
    raw = prior_run.REFERENCE.read_bytes()
    if pilot.audit.sha(raw) != prior_run.REFERENCE_SHA:
        raise ValueError("cold reference changed")
    reference = json.loads(raw)
    groups, rows = base.read_dev(data_root)
    torch, model = base.linux.load_pinned_cpu(model_root, 0, 4, False, report)
    encode, _, provenance = pilot.pinned_encoding(model_root)
    report.update(**provenance, plan_sha256=pilot.audit.sha(PLAN.read_bytes()),
                  cold_repeat_sha256=prior_run.REFERENCE_SHA, dataset_revision=pilot.audit.REVISION,
                  group_ids_sha256=base.DEV_IDS_SHA, groups=len(groups), phase="forward",
                  tolerances={}, bootstrap_seed=pilot.BOOTSTRAP_SEED,
                  bootstrap_draws=pilot.BOOTSTRAP_ROUNDS)
    if any(report[k] != reference[k]
           for k in ("checkpoint_sha256", "tokenizer_sha256", "lock_sha256", "model_state")):
        raise ValueError("model provenance changed")
    start = time.monotonic()
    cells = {lang: {} for lang in LANGUAGES}
    indices = sorted(groups)

    def inputs(block, text):
        prefix, labels = sem.prompt(block, text)
        return sem.continuations(encode, prefix, labels)

    with torch.inference_mode():
        for block in LANGUAGES:
            ids, tails = inputs(block, sem.NEUTRAL)
            neutral = sem.cached_scores(torch, model, ids, tails)
            anchor = report["tolerances"][block] = {"neutral": parity(torch, model, ids, tails, neutral)}
            lengths = list(map(len, tails))
            for lang in LANGUAGES:
                predictions = cells[lang][block] = {}
                for i in indices:
                    ids, tails = inputs(block, rows[lang][i])
                    scores = sem.cached_scores(torch, model, ids, tails)
                    if list(map(len, tails)) != lengths:
                        raise ValueError("candidate lengths changed")
                    if i == indices[0]:
                        anchor[lang] = parity(torch, model, ids, tails, scores)
                    predictions[i] = sem.choose(scores, lengths, neutral)["neutral_adjusted"]
    matrix, contrasts = summarize(groups, cells)
    if any(matrix[l][l] != reference["paired_comparisons"]["neutral_adjusted"]
           ["languages"][l]["candidate"] for l in LANGUAGES):
        raise ValueError("matching-arm metrics differ from cold repeat")
    if base.ref.model_state_fingerprint(model) != report["model_state"]:
        raise base.ref.CheckError("immutable_base_reference_changed")
    hu = contrasts["hun_Latn"]
    report.update(status="observed", phase="complete", elapsed_s=round(time.monotonic()-start, 3),
                  matching_aggregate_exact=True, frozen_model_state_unchanged=True,
                  macro_f1_and_accuracy=matrix, switched_minus_matching_macro_f1=contrasts,
                  followup_screen_hu=hu["delta"] >= 0.03 and hu["descriptive95"][0] > 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("data_root", "model_root", "receipt"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    report = {"schema_version": 1, "run_kind": "unchanged_qwen_crossed_dev_prompt_block",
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
