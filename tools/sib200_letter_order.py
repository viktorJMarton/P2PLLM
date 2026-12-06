"""Measure four fixed letter/order prompt controls on public SIB-200 dev only."""

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import qwen_sib200_dev_baseline as base
from tools import sib200_train_baselines as archive

pilot = base.pilot
WORK = archive.WORK
RECIPE = WORK / "sib200-letter-order-dev-20261206.md"
ARMS = {"original": (0, 0), "remap": (1, 0), "reorder": (0, 2), "both": (1, 2)}


def menu(language):
    lines = pilot.RULES[language].splitlines(keepends=True)
    if len(lines) != 3 or not lines[1].endswith(".\n"):
        raise ValueError("unexpected frozen menu format")
    options = lines[1][:-2].split("; ")
    if len(options) != len(pilot.CODES) or any(
        not x.startswith(c + " ") or not x[2:] for c, x in zip(pilot.CODES, options, strict=True)
    ):
        raise ValueError("unexpected frozen menu labels")
    return lines[0], tuple(x[2:] for x in options), lines[2]


def plan(language, arm):
    instruction, options, heading = menu(language)
    letter_shift, order_shift = ARMS[arm]
    codes = pilot.CODES
    order = codes[order_shift:] + codes[:order_shift]
    code_for = dict(zip(codes, codes[letter_shift:] + codes[:letter_shift], strict=True))
    menu_line = "; ".join(code_for[topic] + " " + options[codes.index(topic)] for topic in order) + ".\n"
    rules = instruction + menu_line + heading
    return rules, {code_for[topic]: topic for topic in codes}, {
        code_for[topic]: str(pos) for pos, topic in enumerate(order, 1)
    }


def render(language, text, rules):
    source = pilot.render(language, text)
    frozen = pilot.RULES[language]
    start = len("<|im_start|>user\n")
    if source[start:start+len(frozen)] != frozen:
        raise ValueError("unexpected frozen prompt boundary")
    return source[:start] + rules + source[start+len(frozen):]


def summarize(groups, predictions, layouts, baseline):
    original = predictions["original"]
    if base.score_codes(groups, original) != baseline["scores"]:
        raise ValueError("archived unchanged dev scores changed")
    decoded = {a: {l: {i: layouts[a][l][1][v] for i, v in p.items()} for l, p in by_language.items()}
               for a, by_language in predictions.items()}
    ranked = {a: {l: {i: layouts[a][l][2][v] for i, v in p.items()} for l, p in by_language.items()}
              for a, by_language in predictions.items()}
    sources = {"letter": predictions, "decoded": decoded, "rank": ranked}
    census = {a: {l: {key: dict(sorted(Counter(table[a][l].values()).items()))
                       for key, table in sources.items()} for l in by_language}
              for a, by_language in predictions.items()}
    edges = (("original", "remap"), ("original", "reorder"), ("original", "both"),
             ("remap", "both"), ("reorder", "both"))
    agreement = {a + "_to_" + b: {l: {key: sum(table[a][l][i] == table[b][l][i] for i in groups)
                                     for key, table in sources.items()} for l in pilot.audit.LANGUAGES}
                 for a, b in edges}
    comparisons = {a: pilot.paired_scores(groups, decoded["original"], arm)
                   for a, arm in decoded.items() if a != "original"}
    for record in comparisons.values():
        record.pop("research_signal_threshold_met")
    return {"selected_counts": census, "paired_agreement_counts": agreement,
            "original_score_digest_match": True, "diagnostic_contrasts": comparisons}


def measure(data_root, model_root, report):
    groups, rows = base.read_dev(data_root)
    torch, model = base.linux.load_pinned_cpu(model_root, 0, 4, False, report)
    encode, tokens, provenance = pilot.pinned_encoding(model_root)
    report.update(**provenance, phase="forward", groups=len(groups), dataset_revision=pilot.audit.REVISION,
                  group_ids_sha256=base.DEV_IDS_SHA, recipe_sha256=pilot.audit.sha(RECIPE.read_bytes()),
                  original_scores_receipt_sha256=pilot.audit.sha(archive.LOCK.read_bytes()))
    layouts = {a: {l: plan(l, a) for l in pilot.audit.LANGUAGES} for a in ARMS}
    predictions, timings = {}, {}
    target_ids = [tokens[c] for c in pilot.CODES]
    with torch.inference_mode():
        for arm in ARMS:
            start = time.monotonic()

            def predict(language, text):
                prefix = pilot.validated_input(encode, render(language, text, layouts[arm][language][0]), tokens)
                ids = torch.tensor([prefix], dtype=torch.long, device="cpu")
                result = model(input_ids=ids, attention_mask=torch.ones_like(ids),
                               use_cache=False, logits_to_keep=1, return_dict=True)
                return pilot.choose_code(result.logits[0, -1, target_ids].tolist())

            predictions[arm] = base.predict_dev(groups, rows, predict)
            timings[arm] = round(time.monotonic() - start, 3)
    if base.ref.model_state_fingerprint(model) != report["model_state"]:
        raise base.ref.CheckError("immutable_base_reference_changed")
    report.update(**summarize(groups, predictions, layouts, json.loads(archive.LOCK.read_bytes())),
                  phase="complete", status="observed", arm_seconds=timings, frozen_model_state_unchanged=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("data_root", "model_root", "receipt"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    report = {"schema_version": 1, "run_kind": "unchanged_qwen_letter_order_dev",
              "status": "failed", "phase": "preconditions", "split": "dev",
              "qwen_fitted": False, "test_evaluated": False, "data_payload_saved": False}
    with args.receipt.open("x", encoding="utf-8") as destination:
        with open(os.devnull, "w", encoding="utf-8") as null:
            os.dup2(null.fileno(), 1)
            os.dup2(null.fileno(), 2)
        try:
            measure(args.data_root, args.model_root, report)
        except Exception as error:
            report["error_details"] = base.ref.guards.exception_details(error)
        finally:
            json.dump(report, destination, indent=2, allow_nan=False)
            destination.write("\n")
    return 0 if report["status"] == "observed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
