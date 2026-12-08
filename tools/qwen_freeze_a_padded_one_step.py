"""Public train-only padded Qwen worker control; scalar receipts only."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import freeze_a_tensor_mean as reducer, qwen_freeze_a_one_step as v1

RECIPE_SHA256 = "338430dada80ded5efedde76708f43b2f8514879704a037d135cbaa67981298e"
COUNTS = (4, 6)


def reference_loss(torch, model, examples):
    per_row = [
        torch.nn.functional.cross_entropy(
            v1.final_prefix_logits(torch, model, row[2]).unsqueeze(0),
            torch.tensor([row[3]]), reduction="sum")
        for row in examples
    ]
    return torch.stack(per_row).mean()


def padded_loss(torch, model, examples, extra):
    width = max(len(row[2]) for row in examples) + extra
    ids = torch.zeros((len(examples), width), dtype=torch.long)
    mask = torch.zeros_like(ids)
    labels = torch.full_like(ids, -100)
    for i, (_, _, prefix, target) in enumerate(examples):
        ids[i, :len(prefix)] = torch.tensor(prefix)
        mask[i, :len(prefix)] = 1
        labels[i, len(prefix) - 1] = target
    active = labels != -100
    rows, positions = active.nonzero(as_tuple=True)
    count = int(active.sum().item())
    if count != len(examples) or not torch.all(mask[rows, positions] == 1).item():
        raise v1.ref.CheckError("unexpected_padded_valid_targets")
    columns, projected_indices = torch.unique(positions, sorted=True, return_inverse=True)
    logits = model(input_ids=ids, attention_mask=mask, use_cache=False,
                   logits_to_keep=columns, return_dict=True).logits
    loss = torch.nn.functional.cross_entropy(
        logits[rows, projected_indices], labels[active], reduction="sum") / count
    return loss, count, ids.numel() - int(mask.sum().item())


def measure(data_root, model_root, receipt):
    for name, digest in (("qwen-one-step-control.md", v1.RECIPE_SHA256),
                         ("qwen-padded-one-step-control.md", RECIPE_SHA256)):
        if hashlib.sha256((v1.WORK / name).read_bytes()).hexdigest() != digest:
            raise v1.ref.CheckError("experiment_recipe_changed")
    topics, texts = v1.read_public_train(data_root)
    torch, model = v1.linux.load_pinned_cpu(model_root, 0, 4, True, receipt)
    encode, token_ids, provenance = v1.pilot.pinned_encoding(model_root)
    shards, groups = v1.prepare_shards(encode, token_ids, topics, texts)
    pool = sorted((row for shard in shards for row in shard), key=lambda row: row[:2])
    attention, original, adapter = v1.build_adapter(torch, model)
    with torch.no_grad():
        original_logits = v1.final_prefix_logits(torch, model, pool[0][2])
    receipt.update(phase="padded_equivalence", **provenance, recipe_sha256=RECIPE_SHA256,
                   dataset_revision=v1.pilot.audit.REVISION, group_counts=[len(g) for g in groups],
                   dataset_group_id_sha256=[
                       v1.pilot.audit.summarize({i: topics[i] for i in g})["id_sha256"] for g in groups],
                   pooled_valid_targets=len(pool), arms=[])
    started = time.monotonic()

    def gradient(loss):
        (g,) = torch.autograd.grad(loss, adapter.b)
        if not (torch.isfinite(loss).item() and torch.isfinite(g).all().item()):
            raise v1.ref.CheckError("nonfinite_public_loss_or_gradient")
        return g

    def change(g):
        return adapter.b.detach() - v1.LEARNING_RATE * g

    attention.o_proj = adapter
    try:
        if [id(p) for p in model.parameters() if p.requires_grad] != [id(adapter.b)] or adapter.a.requires_grad:
            raise v1.ref.CheckError("only_b_may_receive_gradients")
        with torch.no_grad():
            if not torch.equal(original_logits, v1.final_prefix_logits(torch, model, pool[0][2])):
                raise v1.ref.CheckError("zero_b_changes_base_logits")
        pooled = gradient(reference_loss(torch, model, pool))
        per_worker = [gradient(reference_loss(torch, model, shard)) for shard in shards]
        for extra in (0, 7):
            grads, counts, pads = [], [], []
            for shard in shards:
                loss, count, pad = padded_loss(torch, model, shard, extra)
                grads.append(gradient(loss))
                counts.append(count)
                pads.append(pad)
            if tuple(counts) != COUNTS or not all(pads):
                raise v1.ref.CheckError("padded_fixture_not_exercised")
            comparisons = [v1.difference(torch, g, ref) for g, ref in zip(grads, per_worker, strict=True)]
            orders = []
            for order in ((0, 1), (1, 0)):
                expected = tuple(COUNTS[i] for i in order)
                merged_g = reducer.mean_by_valid_targets(((grads[i], counts[i]) for i in order),
                                                         expected_counts=expected)
                merged_b = reducer.mean_by_valid_targets(((change(grads[i]), counts[i]) for i in order),
                                                         expected_counts=expected)
                orders.append({"order": list(order), "gradient": v1.difference(torch, merged_g, pooled),
                               "update": v1.difference(torch, merged_b, change(pooled))})
            equal = v1.difference(torch, (grads[0] + grads[1]) / 2, pooled)
            receipt["arms"].append({"extra_pad_columns": extra, "masked_pad_tokens": pads,
                                    "worker_counts": counts, "worker_reference_errors": comparisons,
                                    "weighted_order_errors": orders, "equal_weight_gradient_error": equal})
            if not all(v1.within_limits(s) for s in comparisons + [d[k] for d in orders for k in ("gradient", "update")]):
                raise v1.ref.CheckError("weighted_padded_equivalence_failed")
            if not all(v1.isfinite(x) for x in equal.values()) or v1.within_limits(equal):
                raise v1.ref.CheckError("equal_worker_weight_negative_control_failed")
        if (v1.tensor_hash(adapter.a), v1.tensor_hash(adapter.b)) != (v1.A_SHA256, v1.B0_SHA256):
            raise v1.ref.CheckError("frozen_basis_or_start_changed")
    finally:
        attention.o_proj = original
    if (any(p.grad is not None or p.requires_grad for p in model.parameters())
            or v1.ref.model_state_fingerprint(model) != receipt["model_state"]):
        raise v1.ref.CheckError("base_not_frozen")
    receipt.update(status="observed", phase="complete", frozen_base_unchanged=True, frozen_a_unchanged=True,
                   no_in_place_update=True, zero_b_matches_original_logits=True,
                   max_abs_limit=v1.ABS_LIMIT, relative_l2_limit=v1.REL_LIMIT,
                   elapsed_seconds=round(time.monotonic() - started, 3))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data_root", type=Path)
    parser.add_argument("model_root", type=Path)
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args()
    receipt = {"schema_version": 1, "run_kind": "public-qwen-padded-worker-one-step", "status": "failed",
               "phase": "preconditions", "split": "train", "dev_or_test_scored": False,
               "network_exercised": False, "data_payload_saved": False, "weights_saved": False}
    with args.receipt.open("x", encoding="utf-8") as destination:
        with open(os.devnull, "w", encoding="utf-8") as null:
            os.dup2(null.fileno(), 1)
            os.dup2(null.fileno(), 2)
        try:
            measure(args.data_root, args.model_root, receipt)
        except Exception as error:
            receipt["error_details"] = v1.ref.guards.exception_details(error)
        finally:
            json.dump(receipt, destination, indent=2)
            destination.write("\n")
    return 0 if receipt["status"] == "observed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
