"""One fixed input-heading contrast on public Hungarian SIB-200 dev."""

import argparse
import json
import os
from pathlib import Path
import random
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import sib200_crossed_prompt as crossed

sem, base, pilot = crossed.sem, crossed.base, crossed.pilot
HU = "hun_Latn"
PLAN = sem.shared.WORK / "sib200-heading-only-plan-20261207.md"
REFERENCE = sem.shared.WORK / "sib200-crossed-prompt-20261206.json"
REFERENCE_SHA = "33d50a03b2fe4ed716b16b0658d8b7c77172f5c875ec597af2aa893f8c84ef77"


def switched_prefix(original, labels):
    # Match the exact rendering boundary, never replace words in the text.
    head = "<|im_start|>user\n" + sem.INSTRUCTIONS[HU] + "; ".join(labels) + ".\n"
    old = head + "Szöveg:\n"
    if not original.startswith(old):
        raise ValueError("frozen Hungarian heading boundary changed")
    return head + "Text:\n" + original[len(old):]


def summarize(groups, matched, intervention):
    if (set(groups.values()) != set(pilot.CODES)
            or any(set(p) != set(groups) or not set(p.values()) <= set(pilot.CODES)
                   for p in (matched, intervention))):
        raise ValueError("invalid heading comparison coverage")
    ids = sorted(groups)
    rng = random.Random(pilot.BOOTSTRAP_SEED)

    def point(sample):
        a = pilot.metrics(groups, matched, sample)
        b = pilot.metrics(groups, intervention, sample)
        return a, b, b["macro_f1"] - a["macro_f1"]

    a, b, delta = point(ids)
    draws = sorted(point(rng.choices(ids, k=len(ids)))[2] for _ in range(pilot.BOOTSTRAP_ROUNDS))
    return {"matched": a, "heading_only": b, "macro_f1_delta": delta,
            "descriptive95": [draws[int((len(draws)-1)*q)] for q in (0.025, 0.975)],
            "changed_winners": sum(matched[i] != intervention[i] for i in ids)}


def run(data_root, model_root, report):
    raw = REFERENCE.read_bytes()
    if pilot.audit.sha(raw) != REFERENCE_SHA:
        raise ValueError("crossed prompt reference identity changed")
    reference = json.loads(raw)
    groups, rows = base.read_dev(data_root)
    torch, model = base.linux.load_pinned_cpu(model_root, 0, 4, False, report)
    encode, _, provenance = pilot.pinned_encoding(model_root)
    report.update(**provenance, plan_sha256=pilot.audit.sha(PLAN.read_bytes()),
                  crossed_reference_sha256=REFERENCE_SHA, dataset_revision=pilot.audit.REVISION,
                  group_ids_sha256=base.DEV_IDS_SHA, groups=len(groups), phase="forward",
                  tolerances={}, bootstrap_seed=pilot.BOOTSTRAP_SEED,
                  bootstrap_draws=pilot.BOOTSTRAP_ROUNDS)
    if any(report[k] != reference[k]
           for k in ("checkpoint_sha256", "tokenizer_sha256", "lock_sha256", "model_state")):
        raise ValueError("model provenance changed")
    start = time.monotonic()
    matched, intervention = {}, {}
    anchor = report["tolerances"]
    with torch.inference_mode():
        prefix, labels = sem.prompt(HU, sem.NEUTRAL)
        ids, neutral_tails = sem.continuations(encode, prefix, labels)
        prior = sem.cached_scores(torch, model, ids, neutral_tails)
        anchor["original_neutral"] = crossed.parity(torch, model, ids, neutral_tails, prior)
        lengths = [len(tail) for tail in neutral_tails]
        for i in sorted(groups):
            prefix, labels = sem.prompt(HU, rows[HU][i])
            variant = switched_prefix(prefix, labels)
            for name, table, text in (("matched", matched, prefix),
                                      ("heading_only", intervention, variant)):
                ids, tails = sem.continuations(encode, text, labels)
                if tails != neutral_tails:
                    raise ValueError("semantic candidate tails changed")
                scores = sem.cached_scores(torch, model, ids, tails)
                if i == min(groups):
                    anchor[name] = crossed.parity(torch, model, ids, tails, scores)
                table[i] = sem.choose(scores, lengths, prior)["neutral_adjusted"]
    result = summarize(groups, matched, intervention)
    if result["matched"] != reference["macro_f1_and_accuracy"][HU][HU]:
        raise ValueError("matching arm differs from archived crossed prompt")
    if base.ref.model_state_fingerprint(model) != report["model_state"]:
        raise base.ref.CheckError("immutable_base_reference_changed")
    report.update(status="observed", phase="complete", elapsed_s=round(time.monotonic()-start, 3),
                  matching_aggregate_exact=True, frozen_model_state_unchanged=True,
                  shared_original_neutral_prior=True, candidate_token_tails_unchanged=True,
                  results=result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("data_root", "model_root", "receipt"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    report = {"schema_version": 1, "run_kind": "unchanged_qwen_hu_heading_only_dev",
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
