"""Public train-only one-step Qwen Freeze-A equivalence on one Linux CPU host."""

import argparse
import csv
import hashlib
import io
import json
from math import isfinite
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import qwen_linux_reference as linux, quality_reference as ref, sib200_pilot as pilot

WORK = ROOT / "work/WORK-0006-private-shared-learning"
RECIPE_SHA256 = "8f5ebfe3f1e7d0ecbd971fe5013abc59a66d42c09c7331442c7fd7415e98eaf4"
A_SHA256 = "46509656ab2bb5c46245ac27f3abc34d7842076420bde889418feaa227fd4a91"
B0_SHA256 = "9f1dcbc35c350d6027f98be0f5c8b43b42ca52b7604459c0c42be3aa88913d47"
TARGET_MODULE = "model.layers.27.self_attn.o_proj"
SHARD_LIMITS = (2, 3)
LEARNING_RATE = 0.01
ABS_LIMIT = 1e-5
REL_LIMIT = 1e-4


def read_public_train(data_root):
    by_language, topics = {}, None
    for lang in pilot.audit.LANGUAGES:
        raw = (data_root / lang / "train.tsv").read_bytes()
        if pilot.audit.sha(raw) != pilot.audit.FILE_DIGESTS[lang, "train"]:
            raise ValueError("unexpected public training digest")
        labels = pilot.audit.read_labels(raw)
        if topics is None:
            topics = labels
        elif topics != labels:
            raise ValueError("unpaired public training groups")
        rows = csv.DictReader(io.StringIO(raw.decode("utf-8"), newline=""), delimiter="\t")
        by_language[lang] = {int(row["index_id"]): row["text"] for row in rows}
    return topics, by_language


def select_groups(topics):
    return [sorted(shard)[:n] for shard, n in zip(pilot.audit.partition(topics), SHARD_LIMITS, strict=True)]


def prepare_shards(encode, token_ids, topics, by_language):
    groups = select_groups(topics)
    if [len(g) for g in groups] != list(SHARD_LIMITS) or set(groups[0]) & set(groups[1]):
        raise ValueError("public shard selection mismatch")
    shards = []
    for group in groups:
        rows = []
        for index in group:
            code = pilot.CODES_BY_TOPIC[topics[index]]
            for lang in pilot.audit.LANGUAGES:
                ids, labels = pilot.supervised_example(encode, lang, by_language[lang][index], code, token_ids)
                if len(ids) != len(labels) or labels != [-100] * (len(ids) - 1) + [ids[-1]]:
                    raise ValueError("only one target at the end of the sequence is allowed")
                rows.append((index, lang, ids[:-1], labels[-1]))
        shards.append(rows)
    return shards, groups


def tensor_hash(tensor):
    return hashlib.sha256(memoryview(tensor.detach().contiguous().numpy()).cast("B")).hexdigest()


def difference(torch, actual, expected):
    delta = actual.to(torch.float64) - expected.to(torch.float64)
    max_abs = delta.abs().max().item()
    norm = torch.linalg.vector_norm(expected.to(torch.float64)).item()
    return {"max_abs": max_abs, "relative_l2": torch.linalg.vector_norm(delta).item() / max(norm, 1e-12),
            "reference_l2": norm}


def within_limits(stats):
    return (all(isfinite(stats[key]) for key in ("reference_l2", "max_abs", "relative_l2")) and
            stats["reference_l2"] > 0 and
            0 <= stats["max_abs"] <= ABS_LIMIT and 0 <= stats["relative_l2"] <= REL_LIMIT)


def build_adapter(torch, model):
    for parameter in model.parameters():
        parameter.requires_grad_(False)
    attention = model.model.layers[27].self_attn
    original = attention.o_proj
    if tuple(original.weight.shape) != (1024, 2048) or len(model.model.layers) != 28:
        raise ref.CheckError("unexpected_pinned_projection")

    class FrozenA(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.base = original
            indices = torch.arange(2048, dtype=torch.int64)
            # Exact binary FP32 constants from the predeclared recipe.
            self.register_buffer("a", torch.stack(
                tuple((1 - 2 * ((indices >> r) & 1)).to(torch.float32) / 32 for r in range(2))))
            self.b = torch.nn.Parameter(torch.zeros((1024, 2), dtype=torch.float32))

        def forward(self, inputs):
            return self.base(inputs) + torch.nn.functional.linear(
                torch.nn.functional.linear(inputs, self.a), self.b)

    adapter = FrozenA().eval()
    a_hash, b0_hash = tensor_hash(adapter.a), tensor_hash(adapter.b)
    if (a_hash, b0_hash) != (A_SHA256, B0_SHA256):
        raise ref.CheckError("predeclared_adapter_bytes_mismatch")
    return attention, original, adapter


def final_prefix_logits(torch, model, prefix):
    ids = torch.tensor([prefix], dtype=torch.long, device="cpu")
    return model(input_ids=ids, attention_mask=torch.ones_like(ids), use_cache=False,
                 logits_to_keep=1, return_dict=True).logits[0, -1]


def run_experiment(torch, model, shards, receipt):
    attention, original, adapter = build_adapter(torch, model)
    a_hash, b0_hash = A_SHA256, B0_SHA256
    receipt.update(phase="zero_update_control", frozen_a_sha256=a_hash, initial_b_sha256=b0_hash)

    def logits(example):
        return final_prefix_logits(torch, model, example[2])


    pool = sorted((row for shard in shards for row in shard), key=lambda row: row[:2])
    with torch.no_grad():
        unmodified_logits = logits(pool[0])

    def mean_gradient(examples):
        if not examples:
            raise ref.CheckError("no_valid_supervised_tokens")
        losses = []
        for row in examples:
            target = torch.tensor([row[3]], dtype=torch.long, device="cpu")
            losses.append(torch.nn.functional.cross_entropy(logits(row).unsqueeze(0), target, reduction="sum"))
        average_loss = torch.stack(losses).sum() / len(losses)
        (grad,) = torch.autograd.grad(average_loss, adapter.b)
        if not torch.isfinite(grad).all().item() or not torch.isfinite(average_loss).item():
            raise ref.CheckError("nonfinite_public_loss_or_gradient")
        return grad

    attention.o_proj = adapter
    try:
        trainable = [id(p) for p in model.parameters() if p.requires_grad]
        if trainable != [id(adapter.b)] or adapter.a.requires_grad:
            raise ref.CheckError("only_b_may_receive_gradients")
        with torch.no_grad():
            if not torch.equal(unmodified_logits, logits(pool[0])):
                raise ref.CheckError("zero_b_changes_base_logits")
        receipt.update(phase="public_gradient", zero_b_matches_unmodified_logits=True)
        reference_gradient = mean_gradient(pool)
        locals_ = [mean_gradient(shard) for shard in shards]
        counts = [len(shard) for shard in shards]
        total = sum(counts)
        pooled_b = adapter.b.detach() - LEARNING_RATE * reference_gradient
        local_updates = [adapter.b.detach() - LEARNING_RATE * g for g in locals_]
        merged_gradient = sum(g * n for g, n in zip(locals_, counts, strict=True)) / total
        merged_b = sum(u * n for u, n in zip(local_updates, counts, strict=True)) / total
        grad_error = difference(torch, merged_gradient, reference_gradient)
        update_error = difference(torch, merged_b, pooled_b)
        unweighted = difference(torch, sum(locals_) / len(locals_), reference_gradient)
        receipt.update(phase="verify_frozen_tensors", supervised_target_counts=counts,
                       pooled_target_count=len(pool), all_arms_start_at_b0=tensor_hash(adapter.b) == b0_hash,
                       weighted_gradient_error=grad_error, weighted_update_error=update_error,
                       equal_client_weight_gradient_error=unweighted)
        if not receipt["all_arms_start_at_b0"] or tensor_hash(adapter.a) != a_hash:
            raise ref.CheckError("frozen_basis_or_start_changed")
        if not within_limits(grad_error) or not within_limits(update_error):
            raise ref.CheckError("weighted_public_pooled_equivalence_failed")
        # Apply the already checked SGD result in memory; no artifact export.
        with torch.no_grad():
            adapter.b.copy_(merged_b)
        if tensor_hash(adapter.a) != a_hash or not torch.equal(adapter.b.detach(), merged_b):
            raise ref.CheckError("adapter_update_or_basis_mismatch")
        receipt["updated_b_sha256"] = tensor_hash(adapter.b)
    finally:
        attention.o_proj = original

    if any(p.grad is not None or p.requires_grad for p in model.parameters()):
        raise ref.CheckError("base_not_frozen")
    if ref.model_state_fingerprint(model) != receipt["model_state"]:
        raise ref.CheckError("base_tensor_changed")
    receipt.update(frozen_base_unchanged=True, frozen_a_unchanged=True)


def measure(data_root, model_root, receipt):
    import resource

    recipe = (WORK / "qwen-one-step-control.md").read_bytes()
    if hashlib.sha256(recipe).hexdigest() != RECIPE_SHA256:
        raise ref.CheckError("experiment_recipe_changed")
    topics, texts = read_public_train(data_root)
    torch, model = linux.load_pinned_cpu(model_root, 0, 4, True, receipt)
    encode, token_ids, provenance = pilot.pinned_encoding(model_root)
    shards, groups = prepare_shards(encode, token_ids, topics, texts)
    receipt.update(**provenance, recipe_sha256=RECIPE_SHA256, dataset_revision=pilot.audit.REVISION,
                   group_counts=[len(g) for g in groups],
                   group_id_sha256=[pilot.audit.summarize({i: topics[i] for i in g})["id_sha256"] for g in groups],
                   target_module=TARGET_MODULE, adapter_rank=2, adapter_scale=1, learning_rate=LEARNING_RATE,
                   max_abs_limit=ABS_LIMIT, relative_l2_limit=REL_LIMIT)
    start = time.monotonic()
    run_experiment(torch, model, shards, receipt)
    receipt.update(status="observed", phase="complete", elapsed_seconds=round(time.monotonic() - start, 3),
                   process_peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data_root", type=Path)
    parser.add_argument("model_root", type=Path)
    parser.add_argument("receipt", type=Path, help="new local file for scalar results")
    args = parser.parse_args()
    receipt = {"schema_version": 1, "run_kind": "public-qwen-frozen-a-one-step", "status": "failed",
               "phase": "preconditions", "split": "train", "dev_or_test_scored": False,
               "network_exercised": False, "data_payload_saved": False, "weights_saved": False}
    with args.receipt.open("x", encoding="utf-8") as destination:
        with open(os.devnull, "w", encoding="utf-8") as null:
            os.dup2(null.fileno(), 1)
            os.dup2(null.fileno(), 2)
        try:
            measure(args.data_root, args.model_root, receipt)
        except Exception as error:
            receipt["error_details"] = ref.guards.exception_details(error)
        finally:
            json.dump(receipt, destination, indent=2)
            destination.write("\n")
    return 0 if receipt["status"] == "observed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
