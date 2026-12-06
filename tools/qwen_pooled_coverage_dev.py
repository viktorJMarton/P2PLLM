"""Public Qwen pooled-only coverage control with a scalar-only dev receipt."""

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import qwen_pooled_dose_dev as dose

dev, linux, multi, one, pilot, ref = dose.dev, dose.linux, dose.multi, dose.one, dose.pilot, dose.ref
RECIPE_SHA256 = "5fd97c63057042c9b5380e81b2ae1d8e8821d19a1b821ee53ee4af02ce271205"
BLOCKS = {"narrow": (0,) * 8, "broad": (0, 1, 2, 3) * 2}


def coverage_groups(topics):
    strata = [[sorted(i for i, t in shard.items() if t == topic)
               for topic in pilot.LABEL_CODES.values()] for shard in pilot.audit.partition(topics)]
    if not all(len(ids) >= 4 for shard in strata for ids in shard):
        raise ValueError("coverage stratum has fewer than four groups")
    blocks = [[sorted(ids[ordinal] for ids in shard) for shard in strata] for ordinal in range(4)]
    if blocks[0] != multi.balanced_groups(topics):
        raise ValueError("first coverage block drifted")
    if len({i for block in blocks for shard in block for i in shard}) != 56:
        raise ValueError("public coverage blocks overlap")
    return blocks


def logit_diagnostics(torch, logits, eligible, target_index):
    picked = logits[eligible]
    label = picked[target_index]
    eligible_lse = torch.logsumexp(picked, dim=0)
    full_lse = torch.logsumexp(logits, dim=0)
    alternatives = [score for j, score in enumerate(picked.tolist()) if j != target_index]
    result = ((full_lse - label).item(), (eligible_lse - label).item(),
              (full_lse - eligible_lse).item(), label.item() - max(alternatives))
    if not all(math.isfinite(x) for x in result):
        raise ref.CheckError("nonfinite_coverage_diagnostic")
    return pilot.choose_code(picked.tolist()), result


def measure(data_root, model_root, report):
    import resource

    started = time.monotonic()
    work = one.WORK
    if hashlib.sha256((work / "qwen-pooled-coverage-dev.md").read_bytes()).hexdigest() != RECIPE_SHA256:
        raise ref.CheckError("experiment_recipe_changed")
    prior = json.loads((work / "qwen-pooled-dose-dev-20261206.json").read_text(encoding="utf-8"))
    baseline = json.loads((work / "sib200-qwen-dev-baseline-20261206.json").read_text(encoding="utf-8"))
    topics, texts = one.read_public_train(data_root)
    truth, dev_rows = dev.read_dev(data_root)
    groups = coverage_groups(topics)
    digests = [[pilot.audit.summarize({i: topics[i] for i in g})["id_sha256"] for g in b]
               for b in groups]
    if digests[0] != prior["train_id_sha256"] or any(set(g) & truth.keys() for b in groups for g in b):
        raise ref.CheckError("unexpected_public_group_identity")
    torch, model = linux.load_pinned_cpu(model_root, 0, 4, True, report)
    encode, tokens, provenance = pilot.pinned_encoding(model_root)
    blocks = [sorted((row for shard in block
                      for row in multi.training_rows(encode, tokens, topics, texts, shard)),
                     key=lambda row: row[:2]) for block in groups]
    if list(map(len, blocks)) != [28] * 4:
        raise ref.CheckError("wrong_public_target_count")
    report.update(**provenance, recipe_sha256=RECIPE_SHA256, dataset_revision=pilot.audit.REVISION,
                  block_shard_id_sha256=digests, block_target_counts=list(map(len, blocks)),
                  dev_group_count=len(truth), dev_id_sha256=dev.DEV_IDS_SHA,
                  target_module=one.TARGET_MODULE, frozen_a_sha256=one.A_SHA256,
                  initial_b_sha256=one.B0_SHA256)
    attention, original, adapter = one.build_adapter(torch, model)
    cids = [tokens[c] for c in pilot.CODES]

    @torch.inference_mode()
    def evaluate():
        predictions, diagnostics = {}, {}
        keys = ("mean_target_ce", "mean_conditional_label_ce", "mean_outside_set_penalty",
                "mean_target_margin")
        for lang in pilot.audit.LANGUAGES:
            predictions[lang], slices = {}, []
            if set(dev_rows[lang]) != set(truth):
                raise ref.CheckError("unpaired_dev")
            for i, answer in sorted(truth.items()):
                prefix = pilot.validated_input(encode, pilot.render(lang, dev_rows[lang][i]), tokens)
                logits = one.final_prefix_logits(torch, model, prefix)
                predictions[lang][i], metrics = logit_diagnostics(
                    torch, logits, cids, pilot.CODES.index(answer))
                slices.append(metrics)
            diagnostics[lang] = {k: math.fsum(xs) / len(xs) for k, xs in zip(keys, zip(*slices))}
        return predictions, diagnostics

    def fit_step(block, rate):
        grad_sum = torch.zeros_like(adapter.b)
        losses = []
        for _, _, prefix, target in block:
            logits = one.final_prefix_logits(torch, model, prefix)
            label = torch.tensor([target], dtype=torch.long, device="cpu")
            loss = torch.nn.functional.cross_entropy(logits.unsqueeze(0), label, reduction="sum")
            (grad,) = torch.autograd.grad(loss, adapter.b)
            if not torch.isfinite(grad).all().item() or not torch.isfinite(loss).item():
                raise ref.CheckError("nonfinite_public_loss_or_gradient")
            losses.append(loss.item())
            grad_sum += grad
        with torch.no_grad():
            adapter.b.copy_(adapter.b.detach() - rate * (grad_sum / len(block)))
        if not torch.isfinite(adapter.b).all().item():
            raise ref.CheckError("nonfinite_adapter")
        return {"b_sha256": one.tensor_hash(adapter.b),
                "pre_update_train_target_ce": math.fsum(losses) / len(losses),
                "prefix_input_tokens": sum(len(row[2]) for row in block)}

    report["phase"] = "unchanged_dev"
    unchanged, baseline_diagnostic = evaluate()
    for lang, by_group in unchanged.items():
        digest = hashlib.sha256("".join(by_group[i] for i in sorted(truth)).encode("ascii")).hexdigest()
        if digest != baseline["scores"][lang]["classified_codes_sha256"]:
            raise ref.CheckError("unchanged_dev_reference_drift")
    predictions, diagnostics = {"unchanged": unchanged}, {"unchanged": baseline_diagnostic}
    traces = {}
    attention.o_proj = adapter
    try:
        if [id(p) for p in model.parameters() if p.requires_grad] != [id(adapter.b)] or adapter.a.requires_grad:
            raise ref.CheckError("only_b_may_receive_gradients")
        report["phase"] = "common_step"
        first = fit_step(blocks[0], dose.RATES[0])
        if first["b_sha256"] != prior["steps"][0]["b_sha256"]:
            raise ref.CheckError("prior_common_step_drift")
        first_b = adapter.b.detach().clone()
        for arm, schedule in BLOCKS.items():
            report["phase"] = f"{arm}_fit"
            fit_started = time.monotonic()
            with torch.no_grad():
                adapter.b.copy_(first_b)
            trajectory = [first]
            for i, rate in zip(schedule[1:], dose.RATES[1:]):
                trajectory.append(fit_step(blocks[i], rate))
            if arm == "narrow" and any(step["b_sha256"] != old["b_sha256"]
                                       for step, old in zip(trajectory, prior["steps"], strict=True)):
                raise ref.CheckError("prior_narrow_update_drift")
            traces[arm] = {"steps": trajectory, "learning_rates": dose.RATES,
                           "block_ordinals": [i + 1 for i in schedule],
                           "target_exposures": sum(len(blocks[i]) for i in schedule),
                           "unique_rows": sum(len(blocks[i]) for i in set(schedule)),
                           "prefix_input_tokens": sum(t["prefix_input_tokens"] for t in trajectory),
                           "fit_seconds_excluding_common_step": round(time.monotonic() - fit_started, 3),
                           "b_l2": torch.linalg.vector_norm(adapter.b).item()}
            report["phase"] = f"{arm}_dev"
            predictions[arm], diagnostics[arm] = evaluate()
        if one.tensor_hash(adapter.a) != one.A_SHA256:
            raise ref.CheckError("frozen_a_changed")
    finally:
        attention.o_proj = original

    if (any(p.grad is not None or p.requires_grad for p in model.parameters()) or
            ref.model_state_fingerprint(model) != report["model_state"]):
        raise ref.CheckError("base_not_frozen")
    comparisons = multi.comparisons(truth, predictions)
    if comparisons["narrow"]["vs_unchanged_dev"] != prior["dev"]["strong"]["vs_unchanged_dev"]:
        raise ref.CheckError("prior_narrow_dev_summary_drift")
    for arm, scores in comparisons.items():
        for lang, lang_scores in scores["scores"].items():
            lang_scores.update(diagnostics[arm][lang],
                               correct=sum(predictions[arm][lang][i] == truth[i] for i in truth),
                               rows=len(truth))
    contrast = pilot.paired_scores(truth, predictions["narrow"], predictions["broad"])
    contrast["flips_by_language"] = {lang: dose.paired_flips(truth, predictions["narrow"][lang],
                                                           predictions["broad"][lang])
                                     for lang in pilot.audit.LANGUAGES}
    report.update(status="observed", phase="complete", elapsed_seconds=round(time.monotonic() - started, 3),
                  process_peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                  unchanged_matches_prior_dev=True, narrow_matches_all_prior_update_digests_and_dev_summary=True,
                  frozen_base_unchanged=True, traces=traces, dev=comparisons, broad_vs_narrow_dev=contrast)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data_root", type=Path)
    parser.add_argument("model_root", type=Path)
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args()
    report = {"schema_version": 1, "run_kind": "public-qwen-pooled-coverage-dev", "status": "failed",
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
