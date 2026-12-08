"""Public train-only Qwen two-step synchronization and delayed merge control."""

import argparse
import hashlib
import json
from math import isfinite
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import qwen_freeze_a_padded_one_step as padded

v1 = padded.v1
RECIPE_SHA256 = "3f1d18b53d2f2d533a314731ca25cd6a5ec86882eda3eea029a9d20972c8cab8"
RATE = 0.125
STEPS = 2
PADDING = 7
SEPARATION_RELATIVE = 1e-3


def measure(data_root, model_root, receipt):
    for name, digest in (("qwen-one-step-control.md", v1.RECIPE_SHA256),
                         ("qwen-padded-one-step-control.md", padded.RECIPE_SHA256),
                         ("qwen-two-step-control.md", RECIPE_SHA256)):
        if hashlib.sha256((v1.WORK / name).read_bytes()).hexdigest() != digest:
            raise v1.ref.CheckError("experiment_recipe_changed")
    topics, texts = v1.read_public_train(data_root)
    torch, model = v1.linux.load_pinned_cpu(model_root, 0, 4, True, receipt)
    encode, token_ids, provenance = v1.pilot.pinned_encoding(model_root)
    shards, groups = v1.prepare_shards(encode, token_ids, topics, texts)
    receipt.update(phase="two_step", **provenance, recipe_sha256=RECIPE_SHA256,
                   dataset_revision=v1.pilot.audit.REVISION,
                   group_id_sha256=[
                       v1.pilot.audit.summarize({i: topics[i] for i in g})["id_sha256"] for g in groups])
    run_control(torch, model, shards, receipt, steps=STEPS)


def run_control(torch, model, shards, receipt, *, steps):
    """Run the same four numerical arms for a separately frozen local fixture."""
    pool = sorted((row for shard in shards for row in shard), key=lambda row: row[:2])
    if tuple(map(len, shards)) != padded.COUNTS or len(pool) != sum(padded.COUNTS):
        raise v1.ref.CheckError("unexpected_public_targets")
    attention, original, adapter = v1.build_adapter(torch, model)
    zero = adapter.b.detach().clone()
    with torch.no_grad():
        original_logits = v1.final_prefix_logits(torch, model, pool[0][2])
    receipt.update(fixed_worker_target_counts=list(padded.COUNTS), rate=RATE, extra_pad_columns=PADDING,
                   equivalence_abs_limit=v1.ABS_LIMIT, equivalence_relative_l2_limit=v1.REL_LIMIT,
                   separation_abs_floor=v1.ABS_LIMIT, separation_relative_l2_floor=SEPARATION_RELATIVE)
    started = time.monotonic()

    def put(value):
        with torch.no_grad():
            adapter.b.copy_(value)

    def advance(value, examples, batched):
        put(value)
        if batched:
            loss, count, ignored = padded.padded_loss(torch, model, examples, PADDING)
            if ignored < PADDING * len(examples):
                raise v1.ref.CheckError("negative_padding_control_missing")
        else:
            loss = padded.reference_loss(torch, model, examples)
            count = len(examples)
        (grad,) = torch.autograd.grad(loss, adapter.b)
        if not (torch.isfinite(loss).item() and torch.isfinite(grad).all().item()):
            raise v1.ref.CheckError("nonfinite_public_loss_or_gradient")
        return value - RATE * grad, count

    def aggregate(results):
        return padded.reducer.mean_by_valid_targets(results, expected_counts=padded.COUNTS)

    def repeat(value, examples, batched):
        states, exposures = [], 0
        for _ in range(steps):
            value, count = advance(value, examples, batched)
            if count != len(examples):
                raise v1.ref.CheckError("unexpected_count_at_step")
            states.append(value)
            exposures += count
        return states, exposures

    attention.o_proj = adapter
    try:
        if [id(p) for p in model.parameters() if p.requires_grad] != [id(adapter.b)] or adapter.a.requires_grad:
            raise v1.ref.CheckError("only_b_may_receive_gradients")
        with torch.no_grad():
            if not torch.equal(original_logits, v1.final_prefix_logits(torch, model, pool[0][2])):
                raise v1.ref.CheckError("zero_b_changes_base_logits")
        pooled, pooled_n = repeat(zero, pool, False)
        sync, sync_n = [], 0
        b = zero
        for _ in range(steps):
            locals_ = [advance(b, shard, True) for shard in shards]
            sync_n += sum(n for _, n in locals_)
            b = aggregate(locals_)
            sync.append(b)
        separate_padded = [repeat(zero, shard, True) for shard in shards]
        separate_reference = [repeat(zero, shard, False) for shard in shards]
        late = aggregate([(states[-1], n // steps) for states, n in separate_padded])
        r0, r1 = [states[-1].to(torch.float64) for states, _ in separate_reference]
        late_reference = (0.4 * r0 + 0.6 * r1).to(torch.float32)
        exposures = dict(pooled=pooled_n, synchronized=sync_n,
                         delayed=sum(n for _, n in separate_padded),
                         delayed_reference=sum(n for _, n in separate_reference))
        if set(exposures.values()) != {steps * len(pool)}:
            raise v1.ref.CheckError("unequal_exposure_budget")
        comparisons = {f"sync_step_{i}": v1.difference(torch, s, p)
                       for i, (s, p) in enumerate(zip(sync, pooled, strict=True), 1)}
        comparisons[f"delayed_step_{steps}"] = v1.difference(torch, late, late_reference)
        separation = v1.difference(torch, late, sync[-1])
        receipt.update(valid_target_evaluations=exposures, reference_errors=comparisons,
                       delayed_vs_synchronized=separation)
        if not all(v1.within_limits(s) for s in comparisons.values()):
            raise v1.ref.CheckError("equivalence_failed")
        if not all(isfinite(x) for x in separation.values()):
            raise v1.ref.CheckError("nonfinite_separation")
        separated = (separation["max_abs"] > v1.ABS_LIMIT and
                     separation["relative_l2"] > SEPARATION_RELATIVE)
        put(zero)
        if v1.tensor_hash(adapter.a) != v1.A_SHA256 or v1.tensor_hash(adapter.b) != v1.B0_SHA256:
            raise v1.ref.CheckError("frozen_a_or_initial_b_changed")
    finally:
        attention.o_proj = original

    if (any(p.grad is not None or p.requires_grad for p in model.parameters())
            or v1.ref.model_state_fingerprint(model) != receipt["model_state"]):
        raise v1.ref.CheckError("base_not_frozen")
    receipt.update(status="observed" if separated else "inconclusive", phase="complete",
                   separated=separated, frozen_base_unchanged=True, frozen_a_unchanged=True,
                   transient_b0_restored=True, elapsed_seconds=round(time.monotonic() - started, 3))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data_root", type=Path)
    parser.add_argument("model_root", type=Path)
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args()
    receipt = {"schema_version": 1, "run_kind": "public-qwen-two-step", "status": "failed",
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
    return {"observed": 0, "failed": 1, "inconclusive": 3}[receipt["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
