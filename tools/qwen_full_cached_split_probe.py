"""Measure a fixed-step Linux Qwen cache with detachable synthetic B."""

import argparse
import gc
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import qwen_full_split_block_probe as base
from tools import qwen_full_block_scale_control as packed

fp = base.fp
RUN = "goal-qwen-full-cached-split-20261206"
PREFIXES = (fp.PREFIXES[0], (81, 117, *fp.PREFIXES[0][2:]))
VOCAB = 151936
ROWS = len(PREFIXES[0])
SIDE_ARTIFACTS = {
    "pte": {"size": 850485632,
            "sha256": "4c2afed5f809cc9338ccf309404e4ba94c5338cfbe935e25cfb531a3e87d3905"},
    "ptd": {
        "a": {"size": 8448, "sha256": "6adb07f806aa1dd3a590df061eede1e512fca691fdab407ad52fa82f5fa860b4"},
        "b": {"size": 8448, "sha256": "d78ce3a9c8bd95175d5b2cbd27009264b67fe4919edce9768e809cddd0dacc04"},
    },
}
# These forced inputs are synthetic evaluation controls, not user prompts.
# First two tokens differ, the three following calls must propagate history.
CAUSAL_FLOOR = 0.001


def emit(torch, model_dir, config, directory, report, *, transform=None):
    from torchao.quantization import Int8DynamicActivationIntxWeightConfig, quantize_
    from torchao.quantization.granularity import PerGroup
    from torchao.utils import unwrap_tensor_subclass

    base.phase(report, "cached_model")
    model = fp.build(torch, config, fp.strict_model_weights(torch, model_dir, report), True)
    values = base.projection.b_values(torch)
    fp.install_synthetic_adapter(torch, model, values["a"])
    selected = set()

    def select(module, name):
        if name in base.BASE_NAMES and isinstance(module, torch.nn.Linear):
            fp.require(module.in_features % base.GROUP == 0, "incompatible_quant_group")
            selected.add(name)
            return True
        return False

    quantize_(model, Int8DynamicActivationIntxWeightConfig(
        weight_dtype=torch.int4, weight_granularity=PerGroup(base.GROUP),
        intx_choose_qparams_algorithm="hqq_scale_only"), filter_fn=select)
    fp.require(selected == base.BASE_NAMES, "missing_block_linears")
    unwrap_tensor_subclass(model)
    base.phase(report, "cached_capture")
    tokens = torch.tensor([[PREFIXES[0][0]]], dtype=torch.long)
    pos = torch.tensor([0], dtype=torch.long)
    graph = torch.export.export(model, (tokens, {"input_pos": pos}), strict=True)
    names = [name for name in graph.graph_signature.buffers if name.endswith((".k_cache", ".v_cache"))]
    report["captured_kv_buffers"] = len(names)
    report["captured_explicit_mutations"] = len(graph.graph_signature.buffers_to_mutate)
    fp.require(len(names) == 56 and len(set(names)) == 56, "cache_buffer_count_changed")
    if transform is not None:
        graph = transform(graph)
    base.lower_packed(torch, graph, directory, report, values, user_input_count=2)


def worker(directory, spec):
    torch = base.guarded()
    from executorch.runtime import Runtime

    arm, kind = spec["arm"], spec["kind"]
    pte = directory / base.GRAPH
    ptd = (directory if arm == "a" else directory / "changed") / base.SIDE
    fp.require(base.artifact_digest(pte) == spec["pte"] and base.artifact_digest(ptd) == spec["ptd"][arm],
               "artifact_hash_changed_before_runtime")

    def load():
        return Runtime.get().load_program(pte, data_path=ptd)

    # Keep program lifetime tied to the method even across all calls.
    program = load()
    method = program.load_method("forward")

    def cached(rows, start=0):
        payload = []
        for pos, tok in enumerate(rows, start):
            out, = method.execute([torch.tensor([[tok]], dtype=torch.long),
                                   torch.tensor([pos], dtype=torch.long)])
            # A subsequent runtime call can reuse the same planned output memory.
            payload.append(fp.fixed_logits(torch, out, 1).contiguous().numpy().tobytes())
        return b"".join(payload)

    def uncached(rows):
        out, = method.execute([torch.tensor([rows], dtype=torch.long)])
        return fp.fixed_logits(torch, out, ROWS).contiguous().numpy().tobytes()

    with torch.no_grad():
        if kind == "uncached":
            return b"".join(map(uncached, PREFIXES))
        if kind == "cached":
            return cached(PREFIXES[0]) + cached(PREFIXES[1])
        if kind in {"fresh_second", "keep_old_prefix"}:
            if kind == "fresh_second":
                return cached(PREFIXES[1])
            cached(PREFIXES[0][:2])
            return cached(PREFIXES[1][2:], start=2)
        raise ValueError("unexpected_worker_kind")


def launch(directory, spec, rows):
    child = subprocess.run([sys.executable, "-I", "-B", str(Path(__file__).resolve()),
                            "--worker", str(directory)], input=json.dumps(spec).encode(),
                           capture_output=True, timeout=90)
    fp.require(child.returncode == 0, "host_cache_worker_failed_" + spec["kind"])
    fp.require(len(child.stdout) == rows * VOCAB * 4, "unexpected_worker_logits_size")
    return child.stdout


def stats(torch, left, right):
    delta = left - right
    return {"max_abs": float(delta.abs().max()), "rms": float(delta.square().mean().sqrt())}


def compare(torch, directory, reference, report):
    def run(kind, path, arm, pins, rows):
        result = launch(path, dict(pins, kind=kind, arm=arm), rows)
        return torch.frombuffer(bytearray(result), dtype=torch.float32).reshape(rows, VOCAB), result

    pins = {k: report[k] for k in ("pte", "ptd")}
    fp.require(pins["ptd"] == SIDE_ARTIFACTS["ptd"], "cached_uncached_ptd_identity_changed")
    base.phase(report, "compare_ordered_packed_bytes")
    cache_weights = packed.read_artifact(directory, pins, executed=True, token_count=1)
    reference_weights = packed.read_artifact(reference, SIDE_ARTIFACTS, executed=True)
    fp.require(len(cache_weights) == 196 and cache_weights == reference_weights,
               "cached_and_uncached_packed_bytes_differ")
    report["ordered_packed_weights_bitwise_equal"] = len(cache_weights)
    base.phase(report, "fresh_and_reused_cache")
    a, raw_a = run("cached", directory, "a", pins, ROWS * 2)
    b, raw_b = run("cached", directory, "b", pins, ROWS * 2)
    _, raw_a2 = run("cached", directory, "a", pins, ROWS * 2)
    q, raw_q = run("fresh_second", directory, "a", pins, ROWS)
    stale, raw_stale = run("keep_old_prefix", directory, "a", pins, ROWS-2)
    fp.require(all(torch.isfinite(t).all().item() for t in (a, b, q, stale)), "nonfinite_host_cache")
    report.update(a_reopen_bitwise=raw_a == raw_a2,
                  second_context_rewrite_bitwise=raw_q == raw_a[ROWS*VOCAB*4:],
                  stale_equals_held_prefix_bitwise=raw_stale == raw_a[2*VOCAB*4:ROWS*VOCAB*4],
                  stale_vs_new=[stats(torch, x, y) for x, y in zip(stale, q[2:], strict=True)],
                  paired_ab=[stats(torch, b[i:i+ROWS], a[i:i+ROWS]) for i in (0, ROWS)],
                  cached_outputs_sha256={k: hashlib.sha256(v).hexdigest()
                                         for k, v in (("a", raw_a), ("b", raw_b), ("a_reopen", raw_a2))})
    fp.require(report["a_reopen_bitwise"] and report["second_context_rewrite_bitwise"]
               and report["stale_equals_held_prefix_bitwise"]
               and all(row["max_abs"] >= CAUSAL_FLOOR for row in report["stale_vs_new"])
               and all(row["max_abs"] >= CAUSAL_FLOOR for row in report["paired_ab"]), "cache_history_or_adapter_control_failed")
    base.phase(report, "matched_uncached_reference")
    x, _ = run("uncached", reference, "a", SIDE_ARTIFACTS, ROWS * 2)
    y, _ = run("uncached", reference, "b", SIDE_ARTIFACTS, ROWS * 2)
    fp.require(torch.isfinite(x).all().item() and torch.isfinite(y).all().item(), "nonfinite_uncached_reference")
    report["same_packed_uncached_diagnostic"] = {
        label: {
            "a": stats(torch, a[i], x[i]),
            "b": stats(torch, b[i], y[i]),
            "B_minus_A": stats(torch, b[i] - a[i], y[i] - x[i]),
            "top1_agrees_a": bool(a[i].argmax() == x[i].argmax()),
            "top1_agrees_b": bool(b[i].argmax() == y[i].argmax()),
        } for i, label in enumerate([f"{prefix}_{pos}" for prefix in ("p", "q") for pos in range(ROWS)])
    }


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--worker":
        try:
            sys.stdout.buffer.write(worker(Path(sys.argv[2]), json.load(sys.stdin)))
        except Exception as error:
            print(type(error).__name__, file=sys.stderr)
            return 1
        return 0
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", type=Path, required=True)
    parser.add_argument("--params", type=Path, required=True)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--artifact-dir", type=Path, required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    args = parser.parse_args()
    report = {"run_id": RUN, "status": "failed", "phase": "validation", "synthetic_adapters": True,
              "android_exercised": False, "causal_max_abs_floor": CAUSAL_FLOOR,
              "forced_decode_steps": 3, "prefill_tokens": 2}
    with args.receipt.open("x", encoding="utf-8") as file:
        try:
            config = fp.preflight(args.model_dir, args.params, report)
            args.artifact_dir.mkdir(mode=0o700)
            torch = base.guarded()
            with torch.no_grad():
                emit(torch, args.model_dir, config, args.artifact_dir, report)
            gc.collect()
            base.phase(report, "cache_replay")
            compare(torch, args.artifact_dir, args.reference, report)
            report.update(phase="complete", status="observed")
        except Exception as error:
            report["reason"] = error.args[0] if type(error) is base.host.ProbeError else type(error).__name__
            report["probe_location"] = [f"line_{frame.lineno}" for frame in traceback.extract_tb(error.__traceback__)
                                        if Path(frame.filename).name == Path(__file__).name]
        json.dump(report, file, indent=2, sort_keys=True)
        file.write("\n")
    return int(report["status"] != "observed")


if __name__ == "__main__":
    raise SystemExit(main())
