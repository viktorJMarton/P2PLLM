"""Public Qwen multi-step dev experiment; only scalar/hash receipts."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import qwen_freeze_a_one_step as one, qwen_linux_reference as linux
from tools import qwen_sib200_dev_baseline as dev, quality_reference as ref, sib200_pilot as pilot

RECIPE_SHA256 = "e1e963420571e3ca8b63b0e2099324d1b439daee86a358840c45473a627523b9"
RATE = 0.2
STEPS = 2


def balanced_groups(topics):
    output = []
    for shard in pilot.audit.partition(topics):
        if set(shard.values()) != pilot.audit.LABELS:
            raise ValueError("class missing from training shard")
        output.append(sorted(min(i for i, t in shard.items() if t == topic)
                             for topic in pilot.LABEL_CODES.values()))
    if set(output[0]) & set(output[1]):
        raise ValueError("train shards overlap")
    return output


def training_rows(encode, tokens, topics, texts, groups):
    for i in groups:
        for lang in pilot.audit.LANGUAGES:
            code = pilot.CODES_BY_TOPIC[topics[i]]
            ids, labels = pilot.supervised_example(encode, lang, texts[lang][i], code, tokens)
            if labels != [-100] * (len(ids) - 1) + [tokens[code]]:
                raise ValueError("only one target at the end of the sequence is allowed")
            yield i, lang, ids[:-1], labels[-1]


def comparisons(truth, predictions):
    outputs = {}
    base = predictions["unchanged"]
    for arm, bilingual in predictions.items():
        scores = {lang: pilot.metrics(truth, bilingual[lang], sorted(truth)) for lang in pilot.audit.LANGUAGES}
        outputs[arm] = {"scores": scores}
        if arm != "unchanged":
            outputs[arm]["vs_unchanged_dev"] = pilot.paired_scores(truth, base, bilingual)
    return outputs


def fit_adapter(torch, model, adapter, b0, rows):
    if not rows:
        raise ref.CheckError("no_valid_supervised_tokens")
    def assign(b):
        with torch.no_grad():
            adapter.b.copy_(b)

    assign(b0)
    exposure = 0
    for _ in range(STEPS):
        grad_sum = torch.zeros_like(b0)
        for _, _, prefix, target in rows:
            logits = one.final_prefix_logits(torch, model, prefix).unsqueeze(0)
            label = torch.tensor([target], dtype=torch.long, device="cpu")
            loss = torch.nn.functional.cross_entropy(logits, label, reduction="sum")
            (grad,) = torch.autograd.grad(loss, adapter.b)
            if not torch.isfinite(grad).all().item() or not torch.isfinite(loss).item():
                raise ref.CheckError("nonfinite_public_loss_or_gradient")
            grad_sum += grad
            exposure += 1
        assign(adapter.b.detach() - RATE * (grad_sum / len(rows)))
    return adapter.b.detach().clone(), exposure


def measure(data_root, model_root, report):
    import resource

    recipe_file = one.WORK / "qwen-multistep-dev-control.md"
    if hashlib.sha256(recipe_file.read_bytes()).hexdigest() != RECIPE_SHA256:
        raise ref.CheckError("experiment_recipe_changed")
    topics, texts = one.read_public_train(data_root)
    truth, dev_rows = dev.read_dev(data_root)
    groups = balanced_groups(topics)
    if any(set(group) & truth.keys() for group in groups):
        raise ref.CheckError("training_group_overlaps_dev")
    torch, model = linux.load_pinned_cpu(model_root, 0, 4, True, report)
    encode, tokens, provenance = pilot.pinned_encoding(model_root)
    clients = [list(training_rows(encode, tokens, topics, texts, group)) for group in groups]
    pool = sorted((row for shard in clients for row in shard), key=lambda row: row[:2])
    if list(map(len, clients)) != [14, 14] or len(pool) != 28:
        raise ref.CheckError("unexpected_public_target_counts")
    report.update(**provenance, recipe_sha256=RECIPE_SHA256, dataset_revision=pilot.audit.REVISION,
                  group_counts=[len(g) for g in groups], train_target_counts=list(map(len, clients)),
                  train_id_sha256=[pilot.audit.summarize({i: topics[i] for i in g})["id_sha256"] for g in groups],
                  dev_group_count=len(truth), dev_id_sha256=dev.DEV_IDS_SHA,
                  target_module=one.TARGET_MODULE, learning_rate=RATE, local_steps=STEPS)
    attention, original, adapter = one.build_adapter(torch, model)
    b0 = adapter.b.detach().clone()
    cids = [tokens[c] for c in pilot.CODES]

    def assign(b):
        with torch.no_grad():
            adapter.b.copy_(b)

    def evaluate():
        def predict(lang, text):
            prefix = pilot.validated_input(encode, pilot.render(lang, text), tokens)
            scores = one.final_prefix_logits(torch, model, prefix)[cids]
            return pilot.choose_code(scores.tolist())
        with torch.inference_mode():
            return dev.predict_dev(truth, dev_rows, predict)

    def fit(rows):
        return fit_adapter(torch, model, adapter, b0, rows)

    start = time.monotonic()
    report["phase"] = "unchanged_dev"
    predictions = {"unchanged": evaluate()}
    previous = json.loads((one.WORK / "sib200-qwen-dev-baseline-20261206.json").read_text(encoding="utf-8"))
    for lang, by_group in predictions["unchanged"].items():
        digest = hashlib.sha256("".join(by_group[i] for i in sorted(truth)).encode("ascii")).hexdigest()
        if digest != previous["scores"][lang]["classified_codes_sha256"]:
            raise ref.CheckError("unchanged_dev_reference_drift")
    fit_receipts = {}
    attention.o_proj = adapter
    try:
        if [id(p) for p in model.parameters() if p.requires_grad] != [id(adapter.b)] or adapter.a.requires_grad:
            raise ref.CheckError("only_b_may_receive_gradients")
        for arm in ("pooled", "federated", "local_1", "local_2"):
            report["phase"] = arm
            fit_start = time.monotonic()
            if arm == "pooled":
                b, exposure = fit(pool)
                unique_rows, rounds = len(pool), 0
            elif arm == "federated":
                completed = [fit(shard) for shard in clients]
                exposure = sum(count for _, count in completed)
                unique_rows, rounds = len(pool), 1
                b = sum(value * count for value, count in completed) / exposure
            else:
                shard = clients[int(arm[-1]) - 1]
                b, exposure = fit(shard * 2)
                unique_rows, rounds = len(shard), 0
            if (exposure != 56 or not torch.isfinite(b).all().item() or
                    one.tensor_hash(adapter.a) != one.A_SHA256 or one.tensor_hash(b0) != one.B0_SHA256):
                raise ref.CheckError("invalid_matched_budget_or_adapter")
            fit_receipts[arm] = {"supervised_token_exposures": exposure,
                                 "unique_rows": unique_rows, "simulated_merges": rounds,
                                 "b_sha256": one.tensor_hash(b),
                                 "b_l2": torch.linalg.vector_norm(b).item(),
                                 "fit_seconds": round(time.monotonic() - fit_start, 3)}
            assign(b)
            predictions[arm] = evaluate()
    finally:
        attention.o_proj = original

    if any(p.grad is not None or p.requires_grad for p in model.parameters()):
        raise ref.CheckError("base_not_frozen")
    if ref.model_state_fingerprint(model) != report["model_state"]:
        raise ref.CheckError("base_tensor_changed")
    report.update(status="observed", phase="complete", unchanged_matches_prior_dev=True,
                  frozen_base_unchanged=True, elapsed_seconds=round(time.monotonic() - start, 3),
                  process_peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                  fit_receipts=fit_receipts, dev=comparisons(truth, predictions))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data_root", type=Path)
    parser.add_argument("model_root", type=Path)
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args()
    report = {"schema_version": 1, "run_kind": "public-qwen-frozen-a-multistep-dev", "status": "failed",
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
