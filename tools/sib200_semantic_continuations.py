"""Fixed no-training semantic scores on the existing bilingual SIB-200 dev groups."""

import argparse
from collections import Counter
import json
from math import isfinite
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import sib200_letter_order as shared

base, pilot = shared.base, shared.pilot
RECIPE = shared.WORK / "sib200-semantic-dev-20261206.md"
INSTRUCTIONS = {
    "eng_Latn": "Choose the main topic of the text. Return exactly one listed topic.\n",
    "hun_Latn": "Válaszd ki a szöveg fő témáját. Pontosan egy felsorolt témát írj.\n",
}
OBJECTIVES = ("sum", "mean", "neutral_adjusted")
NEUTRAL = "—"
SCORE_TOLERANCE = 0.0003


def prompt(language, text):
    _, labels, heading = shared.menu(language)
    rules = INSTRUCTIONS[language] + "; ".join(labels) + ".\n" + heading
    return shared.render(language, text, rules), labels


def continuations(encode, prefix, labels):
    ids = encode(prefix)
    if not ids:
        raise ValueError("empty canonical prefix")
    tails = []
    for label in labels:
        whole = encode(prefix + label)
        if whole[:len(ids)] != ids or len(whole) > pilot.MAX_SEQUENCE_TOKENS:
            raise ValueError("semantic continuation boundary or cap changed")
        tails.append(tuple(whole[len(ids):]))
    if any(not x for x in tails) or len(set(tails)) != len(labels):
        raise ValueError("empty or duplicate semantic token tails")
    return ids, tails


def choose(sums, lengths, priors):
    if (len(sums) != len(pilot.CODES) or len(lengths) != len(sums)
            or len(priors) != len(sums) or not all(isfinite(x) for x in [*sums, *priors])
            or not all(n > 0 for n in lengths)):
        raise ValueError("invalid continuation scores")
    return dict(zip(OBJECTIVES, map(pilot.choose_code, (
        sums, [v/n for v, n in zip(sums, lengths, strict=True)],
        [v-p for v, p in zip(sums, priors, strict=True)]
    )), strict=True))


def logits_scores(torch, logits, targets):
    return torch.log_softmax(logits.float(), dim=-1).gather(-1, targets.unsqueeze(-1)).squeeze(-1)


def cached_scores(torch, model, ids, tails):
    prompt_ids = torch.tensor([ids], dtype=torch.long, device="cpu")
    prefill = model(input_ids=prompt_ids, use_cache=True, logits_to_keep=1, return_dict=True)
    first = torch.tensor([t[0] for t in tails], dtype=torch.long)
    result = logits_scores(torch, prefill.logits[0, 0].expand(len(tails), -1), first)
    steps = max(map(len, tails)) - 1
    if steps:
        # Right padding uses an existing in-vocabulary token, never scored.
        feed = torch.full((len(tails), steps), ids[-1], dtype=torch.long)
        target = feed.clone()
        mask = torch.zeros_like(feed, dtype=torch.bool)
        for row, tokens in enumerate(tails):
            n = len(tokens) - 1
            if n:
                feed[row, :n] = torch.tensor(tokens[:-1])
                target[row, :n] = torch.tensor(tokens[1:])
                mask[row, :n] = True
        cache = prefill.past_key_values
        cache.batch_repeat_interleave(len(tails))
        output = model(input_ids=feed, past_key_values=cache, use_cache=True, return_dict=True)
        result += logits_scores(torch, output.logits, target).masked_fill(~mask, 0).sum(dim=-1)
    return result.tolist()


def uncached_scores(torch, model, ids, tails):
    results = []
    for tail in tails:
        feed = torch.tensor([[*ids, *tail[:-1]]], dtype=torch.long)
        target = torch.tensor(tail, dtype=torch.long)
        output = model(input_ids=feed, use_cache=False, logits_to_keep=len(tail), return_dict=True)
        results.append(logits_scores(torch, output.logits[0], target).sum().item())
    return results


def score_error(reference, other):
    if not all(isfinite(x) for x in [*reference, *other]):
        raise ValueError("nonfinite semantic scores")
    return max(abs(x-y) for x, y in zip(reference, other, strict=True))


def compare_scores(reference, other):
    error = score_error(reference, other)
    if error > SCORE_TOLERANCE:
        raise ValueError("semantic scorer tolerance exceeded")
    return error


def parity_only(data_root, model_root, report):
    """Report only two frozen control rows per language without classification."""
    groups, rows = base.read_dev(data_root)
    torch, model = base.linux.load_pinned_cpu(model_root, 0, 4, False, report)
    encode, _, provenance = pilot.pinned_encoding(model_root)
    report.update(**provenance, phase="forward", groups=len(groups), dataset_revision=pilot.audit.REVISION,
                  group_ids_sha256=base.DEV_IDS_SHA, recipe_sha256=pilot.audit.sha(RECIPE.read_bytes()))
    result = {}
    with torch.inference_mode():
        for language in pilot.audit.LANGUAGES:
            result[language] = {}
            for name, text in (("neutral", NEUTRAL), ("first", rows[language][min(groups)])):
                prefix, labels = prompt(language, text)
                ids, tails = continuations(encode, prefix, labels)
                fast = cached_scores(torch, model, ids, tails)
                controls = (uncached_scores(torch, model, ids, tails),
                            cached_scores(torch, model, ids, tails[::-1])[::-1])
                errors = [score_error(control, fast) for control in controls]
                result[language][name] = dict(uncached_max_abs=errors[0], reverse_order_max_abs=errors[1])
    if base.ref.model_state_fingerprint(model) != report["model_state"]:
        raise base.ref.CheckError("immutable_base_reference_changed")
    report.update(phase="complete", status="observed_preflight", parity=result,
                  passes_parity=all(max(check.values()) <= SCORE_TOLERANCE
                                    for lang in result.values() for check in lang.values()),
                  frozen_model_state_unchanged=True, classification_performed=False)


def measure(data_root, model_root, report):
    groups, rows = base.read_dev(data_root)
    torch, model = base.linux.load_pinned_cpu(model_root, 0, 4, False, report)
    encode, tokens, provenance = pilot.pinned_encoding(model_root)
    report.update(**provenance, phase="forward", groups=len(groups), dataset_revision=pilot.audit.REVISION,
                  group_ids_sha256=base.DEV_IDS_SHA, recipe_sha256=pilot.audit.sha(RECIPE.read_bytes()),
                  original_scores_receipt_sha256=pilot.audit.sha(shared.archive.LOCK.read_bytes()))
    indices = sorted(groups)
    anchored, predictions, checks, lengths = {}, {o: {} for o in OBJECTIVES}, {}, {}
    start = time.monotonic()
    with torch.inference_mode():
        for language in pilot.audit.LANGUAGES:
            for table in (anchored, *(predictions.values())):
                table[language] = {}
            check = checks[language] = {}
            held_lengths = None
            for index in (None, *indices):
                text = NEUTRAL if index is None else rows[language][index]
                prefix, labels = prompt(language, text)
                ids, tails = continuations(encode, prefix, labels)
                sizes = list(map(len, tails))
                scores = cached_scores(torch, model, ids, tails)
                if index is None or index == indices[0]:
                    key = "neutral" if index is None else "first"
                    report["current_parity_control"] = {"language": language, "anchor": key}
                    no_cache = uncached_scores(torch, model, ids, tails)
                    report["current_parity_control"]["uncached_max_abs"] = score_error(no_cache, scores)
                    check[key] = {
                        "uncached_max_abs": compare_scores(no_cache, scores),
                        "reverse_order_max_abs": compare_scores(scores, cached_scores(torch, model, ids, tails[::-1])[::-1]),
                    }
                    report.pop("current_parity_control")
                if index is None:
                    prior, held_lengths = scores, sizes
                    lengths[language] = dict(zip(pilot.CODES, sizes, strict=True))
                    continue
                if sizes != held_lengths:
                    raise ValueError("candidate lengths changed across prompts")
                for arm, winner in choose(scores, sizes, prior).items():
                    predictions[arm][language][index] = winner
                original = pilot.validated_input(encode, pilot.render(language, text), tokens)
                inp = torch.tensor([original], dtype=torch.long)
                out = model(input_ids=inp, attention_mask=torch.ones_like(inp),
                            use_cache=False, logits_to_keep=1, return_dict=True)
                anchored[language][index] = pilot.choose_code(out.logits[0, -1, [tokens[c] for c in pilot.CODES]].tolist())
    if base.score_codes(groups, anchored) != json.loads(shared.archive.LOCK.read_bytes())["scores"]:
        raise ValueError("archived unchanged dev scores changed")
    if base.ref.model_state_fingerprint(model) != report["model_state"]:
        raise base.ref.CheckError("immutable_base_reference_changed")
    comparisons = {o: pilot.paired_scores(groups, anchored, pred) for o, pred in predictions.items()}
    for record in comparisons.values():
        record.pop("research_signal_threshold_met")
    report.update(status="observed", phase="complete", verified_original_digest=True,
                  frozen_model_state_unchanged=True, elapsed_s=round(time.monotonic()-start, 3),
                  tolerances=checks, token_lengths=lengths, paired_comparisons=comparisons,
                  selected_counts={o: {l: dict(sorted(Counter(p.values()).items())) for l, p in table.items()}
                                   for o, table in predictions.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("data_root", "model_root", "receipt"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--parity-only", action="store_true", help=parity_only.__doc__)
    args = parser.parse_args()
    report = {"schema_version": 1, "run_kind": "unchanged_qwen_semantic_continuation_dev",
              "status": "failed", "phase": "preconditions", "split": "dev",
              "training_run": False, "test_evaluated": False, "data_payload_saved": False}
    with args.receipt.open("x", encoding="utf-8") as destination:
        with open(os.devnull, "w", encoding="utf-8") as null:
            os.dup2(null.fileno(), 1)
            os.dup2(null.fileno(), 2)
        try:
            runner = parity_only if args.parity_only else measure
            runner(args.data_root, args.model_root, report)
        except Exception as error:
            report["error_details"] = base.ref.guards.exception_details(error)
        finally:
            json.dump(report, destination, indent=2, allow_nan=False)
            destination.write("\n")
    return 0 if report["status"] == "observed" or report.get("passes_parity", False) else 1


if __name__ == "__main__":
    raise SystemExit(main())
