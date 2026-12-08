"""Reproduce the fixed public train-only Freeze-A workers in separate processes."""

import argparse
import hashlib
import json
import os
import re
import stat
import subprocess
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import qwen_freeze_a_multistep as multi
from tools import qwen_freeze_a_one_step as one
from tools import qwen_linux_reference as linux
from tools import quality_reference as ref
from tools import sib200_pilot as pilot

ROLES = ("worker-1", "worker-2", "reference")
SHARD_DIGESTS = (
    "a1f2081796b769854fab531226df2327136abf6f420360b9a59cdbb80f203b26",
    "4e29e11359bd5c132788e08c3047ef81c1255fe74ac959d132ba9b3e5ebe5aca",
)
DIGEST = re.compile(r"[0-9a-f]{64}")
UPDATE_SHAPE = (1024, 2)
UPDATE_BYTES = 8192
HISTORICAL_MERGE = "ff17d3ab570475e20ae8928a1010c75cc21835ef098e6220baee8fc8223e7fdf"


def selected_shards(role):
    if role not in ROLES:
        raise ValueError("unapproved role")
    return (0, 1) if role == "reference" else (ROLES.index(role),)


def validate_workers(first, second, reference):
    entries = [first, second, reference]
    for entry, role in zip(entries, ROLES, strict=True):
        expected = selected_shards(role)
        if (not isinstance(entry, dict) or entry.get("role") != role or entry.get("status") != "observed" or
                entry.get("frozen_base_unchanged") is not True or
                entry.get("recipe_sha256") != multi.RECIPE_SHA256 or
                entry.get("dataset_revision") != pilot.audit.REVISION or
                not isinstance(entry.get("shards"), dict) or
                set(entry["shards"]) != {str(index) for index in expected}):
            raise ValueError("missing exact completed role")
        if (entry.get("model_revision") != ref.MODEL_REVISION or
                entry.get("frozen_a_sha256") != one.A_SHA256 or entry.get("initial_b_sha256") != one.B0_SHA256 or
                entry.get("cpu_threads") != 4 or entry.get("deterministic_algorithms") is not True):
            raise ValueError("unexpected pinned worker settings")
        for index in expected:
            record = entry["shards"][str(index)]
            if (record["target_exposures"] != 28 or record["unique_rows"] != 14 or
                    record["groups_digest"] != SHARD_DIGESTS[index] or
                    not DIGEST.fullmatch(record["b_digest"])):
                raise ValueError("unexpected worker budget or digest")
    identity_fields = ("model_revision", "checkpoint_sha256", "model_state", "lock_sha256",
                       "tokenizer_sha256", "label_token_ids_sha256", "frozen_a_sha256",
                       "initial_b_sha256", "cpu_threads", "deterministic_algorithms")
    if any(entry[key] != reference[key] for entry in entries[:2] for key in identity_fields):
        raise ValueError("worker runtime or adapter inputs differ")
    for i, worker in enumerate(entries[:2]):
        key = str(i)
        fields = ("groups_digest", "b_digest", "target_exposures", "unique_rows")
        if any(worker["shards"][key][f] != reference["shards"][key][f] for f in fields):
            raise ValueError("worker shard or update differs from reference")
    if (reference["shards"]["0"]["groups_digest"] == reference["shards"]["1"]["groups_digest"]
            or reference.get("merged_b_sha256") != HISTORICAL_MERGE):
        raise ValueError("reference shard identity or merged update differs")
    return {"scope": "public_train_only_host_process_replay", "worker_update_hashes_match": True,
            "reference_merge_matches_historical": True, "worker_updates_transferred": False,
            "device_or_privacy_evidence": False}


def measure(data_root, model_root, report):
    import resource

    if hashlib.sha256((one.WORK / "qwen-multistep-dev-control.md").read_bytes()).hexdigest() != multi.RECIPE_SHA256:
        raise ref.CheckError("experiment_recipe_changed")
    topics, texts = one.read_public_train(data_root)
    groups = multi.balanced_groups(topics)
    torch, model = linux.load_pinned_cpu(model_root, 0, 4, True, report)
    encode, tokens, provenance = pilot.pinned_encoding(model_root)
    attention, original, adapter = one.build_adapter(torch, model)
    b0 = adapter.b.detach().clone()
    report.update(**provenance, recipe_sha256=multi.RECIPE_SHA256,
                  dataset_revision=pilot.audit.REVISION, frozen_a_sha256=one.A_SHA256,
                  initial_b_sha256=one.B0_SHA256, shards={})
    updates = []
    attention.o_proj = adapter
    try:
        if [id(p) for p in model.parameters() if p.requires_grad] != [id(adapter.b)] or adapter.a.requires_grad:
            raise ref.CheckError("only_b_may_receive_gradients")
        for index in selected_shards(report["role"]):
            report["phase"] = "fit"
            group = groups[index]
            rows = list(multi.training_rows(encode, tokens, topics, texts, group))
            started = time.monotonic()
            b, exposure = multi.fit_adapter(torch, model, adapter, b0, rows)
            if len(rows) != 14 or exposure != 28 or not torch.isfinite(b).all().item():
                raise ref.CheckError("invalid_public_worker_update")
            report["shards"][str(index)] = {
                "groups_digest": pilot.audit.summarize({i: topics[i] for i in group})["id_sha256"],
                "unique_rows": len(rows), "target_exposures": exposure,
                "b_digest": one.tensor_hash(b), "fit_seconds": round(time.monotonic() - started, 3),
            }
            updates.append((b, exposure))
        if report["role"] == "reference":
            merged = sum(value * count for value, count in updates) / sum(count for _, count in updates)
            report["merged_b_sha256"] = one.tensor_hash(merged)
            if report["merged_b_sha256"] != HISTORICAL_MERGE:
                raise ref.CheckError("historical_merge_digest_changed")
    finally:
        attention.o_proj = original
    if (one.tensor_hash(adapter.a) != one.A_SHA256 or one.tensor_hash(b0) != one.B0_SHA256 or
            any(p.grad is not None or p.requires_grad for p in model.parameters()) or
            ref.model_state_fingerprint(model) != report["model_state"]):
        raise ref.CheckError("base_or_frozen_a_changed")
    report.update(status="observed", phase="complete", frozen_base_unchanged=True,
                  process_peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    return updates[0][0] if report["role"] != "reference" else None


def read_receipt(path):
    with path.open("rb") as stream:
        raw = stream.read(16385)
    if len(raw) > 16384:
        raise ValueError("oversized local receipt")
    return json.loads(raw)


def merge_worker_bytes(workers, reference, frames, torch):
    checks = validate_workers(*workers, reference)
    if not isinstance(frames, (list, tuple)) or len(frames) != 2 or sys.byteorder != "little":
        raise ValueError("expected two local little-endian frames")
    updates = []
    for index, frame in enumerate(frames):
        expected = workers[index]["shards"][str(index)]
        if (type(frame) is not bytes or len(frame) != UPDATE_BYTES or
                hashlib.sha256(frame).hexdigest() != expected["b_digest"]):
            raise ValueError("worker byte length or digest mismatch")
        b = torch.frombuffer(bytearray(frame), dtype=torch.float32).reshape(UPDATE_SHAPE)
        if not torch.isfinite(b).all().item():
            raise ValueError("nonfinite worker update")
        updates.append((b, expected["target_exposures"]))
    merged = sum(value * count for value, count in updates) / sum(count for _, count in updates)
    digest = one.tensor_hash(merged)
    if digest != HISTORICAL_MERGE:
        raise ValueError("worker byte merge differed from historical reference")
    return {**checks, "scope": "public_train_only_host_pipe_merge",
            "worker_updates_transferred": True, "transport": "local_child_stdout_pipe_only",
            "frame_size_bytes": UPDATE_BYTES, "merged_b_sha256": digest,
            "network_exercised": False, "dev_or_test_evaluated": False, "weights_saved": False}


def fit_through_pipe(data_root, model_root, out, role):
    result = subprocess.run(
        [sys.executable, "-I", "-B", __file__, "fit", str(data_root), str(model_root),
         str(out), "--role", role, "--public-update-pipe"],
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        timeout=300, check=True,
        env={**os.environ, "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1"})
    return result.stdout


def merge_local(data_root, model_root, out_dir, reference_path):
    if sys.platform != "linux" or sys.byteorder != "little":
        raise ValueError("expected pinned Linux host")
    reference = read_receipt(reference_path)
    out_dir.mkdir(mode=0o700, parents=False, exist_ok=False)
    paths = [out_dir / f"{role}.json" for role in ROLES[:2]]
    frames = [fit_through_pipe(data_root, model_root, path, role)
              for path, role in zip(paths, ROLES[:2], strict=True)]
    import torch

    if torch.__version__ != "2.14.0+cpu":
        raise ValueError("expected pinned CPU Torch")
    return merge_worker_bytes([read_receipt(p) for p in paths], reference, frames, torch)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    fit = sub.add_parser("fit")
    for name in ("data_root", "model_root", "receipt"):
        fit.add_argument(name, type=Path)
    fit.add_argument("--role", required=True, choices=ROLES)
    fit.add_argument("--public-update-pipe", action="store_true", help=argparse.SUPPRESS)
    merge = sub.add_parser("merge-local")
    for name in ("data_root", "model_root", "out_dir", "reference_receipt"):
        merge.add_argument(name, type=Path)
    compare = sub.add_parser("compare")
    compare.add_argument("receipts", type=Path, nargs=3)
    args = parser.parse_args()
    if args.action == "merge-local":
        try:
            result = merge_local(args.data_root, args.model_root, args.out_dir, args.reference_receipt)
        except (OSError, ValueError, KeyError, TypeError, ImportError, RuntimeError, subprocess.SubprocessError):
            parser.exit(2, "Public local worker merge rejected.\n")
        print(json.dumps(result, sort_keys=True))
        return 0
    if args.action == "compare":
        try:
            result = validate_workers(*(read_receipt(path) for path in args.receipts))
        except (OSError, ValueError, KeyError, TypeError):
            parser.exit(2, "Public worker receipt comparison rejected.\n")
        print(json.dumps(result, sort_keys=True))
        return 0
    if args.public_update_pipe and (
        args.role == "reference" or sys.byteorder != "little" or not stat.S_ISFIFO(os.fstat(1).st_mode)
    ):
        parser.exit(2, "Public worker bytes require a local pipe and a worker role.\n")
    pipe = os.dup(1) if args.public_update_pipe else None
    report = {"schema_version": 1, "role": args.role, "status": "failed", "phase": "preconditions",
              "network_exercised": False, "dev_or_test_evaluated": False, "weights_saved": False}
    with args.receipt.open("x", encoding="utf-8") as destination:
        with open(os.devnull, "w", encoding="utf-8") as null:
            os.dup2(null.fileno(), 1)
            os.dup2(null.fileno(), 2)
        try:
            update = measure(args.data_root, args.model_root, report)
            if pipe is not None:
                frame = update.detach().contiguous().numpy().tobytes()
                if len(frame) != UPDATE_BYTES:
                    raise ValueError("wrong worker frame size")
                with os.fdopen(pipe, "wb") as stream:
                    stream.write(frame)
        except Exception as error:
            report["status"] = "failed"
            report["error_details"] = ref.guards.exception_details(error)
        finally:
            json.dump(report, destination, indent=2)
            destination.write("\n")
    return 0 if report["status"] == "observed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
