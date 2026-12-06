"""Fixed public Qwen pooled budget diagnostic; writes only scalar evidence."""

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import qwen_freeze_a_multistep as multi

dev, linux, one, pilot, ref = multi.dev, multi.linux, multi.one, multi.pilot, multi.ref
RECIPE_SHA256 = "a50a3021b40646fdb20d2cf37e5548bbf3ec0bf75e74b5f07d715aa28a425e65"
RATES = (0.2, 0.2) + (0.8,) * 6


def paired_flips(truth, before, after):
    if set(truth) != set(before) or set(truth) != set(after):
        raise ValueError("unpaired classification rows")
    counts = dict(same=0, corrected=0, regressed=0, wrong_to_other_wrong=0)
    for i, label in truth.items():
        a, b = before[i], after[i]
        key = ("same" if a == b else "corrected" if b == label else
               "regressed" if a == label else "wrong_to_other_wrong")
        counts[key] += 1
    return counts


def measure(data_root, model_root, report):
    import resource

    started = time.monotonic()
    work = one.WORK
    if hashlib.sha256((work / "qwen-pooled-dose-dev.md").read_bytes()).hexdigest() != RECIPE_SHA256:
        raise ref.CheckError("experiment_recipe_changed")
    prior = json.loads((work / "qwen-multistep-dev-20261206.json").read_text(encoding="utf-8"))
    baseline = json.loads((work / "sib200-qwen-dev-baseline-20261206.json").read_text(encoding="utf-8"))
    topics, texts = one.read_public_train(data_root)
    truth, dev_rows = dev.read_dev(data_root)
    groups = multi.balanced_groups(topics)
    train_ids = [pilot.audit.summarize({i: topics[i] for i in g})["id_sha256"] for g in groups]
    if any(set(g) & truth.keys() for g in groups) or train_ids != prior["train_id_sha256"]:
        raise ref.CheckError("prior_training_group_mismatch")
    torch, model = linux.load_pinned_cpu(model_root, 0, 4, True, report)
    encode, tokens, provenance = pilot.pinned_encoding(model_root)
    rows = sorted((row for g in groups for row in multi.training_rows(encode, tokens, topics, texts, g)),
                  key=lambda row: row[:2])
    if len(rows) != 28:
        raise ref.CheckError("wrong_public_target_count")
    report.update(**provenance, recipe_sha256=RECIPE_SHA256, dataset_revision=pilot.audit.REVISION,
                  train_id_sha256=train_ids, unique_train_rows=len(rows), dev_group_count=len(truth),
                  dev_id_sha256=dev.DEV_IDS_SHA, target_module=one.TARGET_MODULE,
                  frozen_a_sha256=one.A_SHA256, initial_b_sha256=one.B0_SHA256)
    attention, original, adapter = one.build_adapter(torch, model)
    cids = [tokens[c] for c in pilot.CODES]

    def forward(prefix, target):
        logits = one.final_prefix_logits(torch, model, prefix)
        label = torch.tensor([target], dtype=torch.long, device="cpu")
        return logits, torch.nn.functional.cross_entropy(logits.unsqueeze(0), label, reduction="sum")

    def finite(value):
        if not math.isfinite(value):
            raise ref.CheckError("nonfinite_public_diagnostic")
        return value

    @torch.inference_mode()
    def evaluate():
        predictions, diagnostics = {}, {}
        for lang in pilot.audit.LANGUAGES:
            predictions[lang], losses, margins = {}, [], []
            if set(dev_rows[lang]) != set(truth):
                raise ref.CheckError("unpaired_dev")
            for i, answer in sorted(truth.items()):
                prefix = pilot.validated_input(encode, pilot.render(lang, dev_rows[lang][i]), tokens)
                logits, loss = forward(prefix, tokens[answer])
                scores = logits[cids].tolist()
                predictions[lang][i] = pilot.choose_code(scores)
                best_other = max(score for c, score in zip(pilot.CODES, scores) if c != answer)
                losses.append(finite(loss.item()))
                margins.append(finite(scores[pilot.CODES.index(answer)] - best_other))
            diagnostics[lang] = dict(mean_target_ce=math.fsum(losses) / len(losses),
                                     mean_target_margin=math.fsum(margins) / len(margins))
        return predictions, diagnostics

    report["phase"] = "unchanged_dev"
    unchanged, baseline_diagnostics = evaluate()
    for lang, by_group in unchanged.items():
        digest = hashlib.sha256("".join(by_group[i] for i in sorted(truth)).encode("ascii")).hexdigest()
        if digest != baseline["scores"][lang]["classified_codes_sha256"]:
            raise ref.CheckError("unchanged_dev_reference_drift")
    predictions = {"unchanged": unchanged}
    diagnostics = {"unchanged": baseline_diagnostics}
    steps = []
    attention.o_proj = adapter
    try:
        if [id(p) for p in model.parameters() if p.requires_grad] != [id(adapter.b)] or adapter.a.requires_grad:
            raise ref.CheckError("only_b_may_receive_gradients")
        for step, rate in enumerate(RATES, start=1):
            report["phase"] = f"pooled_step_{step}"
            grad_sum, losses = torch.zeros_like(adapter.b), []
            for _, _, prefix, target in rows:
                _, loss = forward(prefix, target)
                (grad,) = torch.autograd.grad(loss, adapter.b)
                if not torch.isfinite(grad).all().item():
                    raise ref.CheckError("nonfinite_public_gradient")
                losses.append(finite(loss.item()))
                grad_sum += grad
            mean_grad = grad_sum / len(rows)
            with torch.no_grad():
                adapter.b.copy_(adapter.b.detach() - rate * mean_grad)
            trace = dict(step=step, learning_rate=rate, supervised_token_exposures=step * len(rows),
                         pre_update_train_target_ce=math.fsum(losses) / len(losses),
                         mean_gradient_l2=finite(torch.linalg.vector_norm(mean_grad).item()),
                         b_l2=finite(torch.linalg.vector_norm(adapter.b).item()),
                         b_sha256=one.tensor_hash(adapter.b))
            steps.append(trace)
            if step in (2, 8):
                if step == 2 and trace["b_sha256"] != prior["fit_receipts"]["pooled"]["b_sha256"]:
                    raise ref.CheckError("prior_pooled_update_drift")
                label = "short" if step == 2 else "strong"
                report["phase"] = f"{label}_dev"
                predictions[label], diagnostics[label] = evaluate()
        with torch.inference_mode():
            strong_train_ce = math.fsum(finite(forward(prefix, target)[1].item())
                                       for _, _, prefix, target in rows) / len(rows)
        if one.tensor_hash(adapter.a) != one.A_SHA256:
            raise ref.CheckError("frozen_a_changed")
    finally:
        attention.o_proj = original

    if (any(p.grad is not None or p.requires_grad for p in model.parameters()) or
            ref.model_state_fingerprint(model) != report["model_state"]):
        raise ref.CheckError("base_not_frozen")
    comparisons = multi.comparisons(truth, predictions)
    if comparisons["short"] != prior["dev"]["pooled"]:
        raise ref.CheckError("prior_pooled_classification_summary_drift")
    for arm, scores in comparisons.items():
        for lang, lang_scores in scores["scores"].items():
            lang_scores.update(diagnostics[arm][lang],
                               correct=sum(predictions[arm][lang][i] == truth[i] for i in truth),
                               rows=len(truth))
            if arm != "unchanged":
                lang_scores["flips_vs_unchanged"] = paired_flips(truth, unchanged[lang], predictions[arm][lang])
    report.update(status="observed", phase="complete", unchanged_matches_prior_dev=True,
                  short_matches_prior_update_and_dev_summary=True, frozen_base_unchanged=True,
                  elapsed_seconds=round(time.monotonic() - started, 3),
                  process_peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                  steps=steps, strong_train_target_ce=strong_train_ce, dev=comparisons)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data_root", type=Path)
    parser.add_argument("model_root", type=Path)
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args()
    report = {"schema_version": 1, "run_kind": "public-qwen-pooled-budget-dev", "status": "failed",
              "phase": "preconditions", "test_evaluated": False, "network_exercised": False,
              "data_payload_saved": False, "weights_saved": False, "g01_evaluated": False}
    with args.receipt.open("x", encoding="utf-8") as destination:
        with open(os.devnull, "w", encoding="utf-8") as null:
            os.dup2(null.fileno(), 1)
            os.dup2(null.fileno(), 2)
        try:
            measure(args.data_root, args.model_root, report)
        except Exception as error:
            report["error_details"] = ref.guards.exception_details(error)
        finally:
            json.dump(report, destination, indent=2)
            destination.write("\n")
    return 0 if report["status"] == "observed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
