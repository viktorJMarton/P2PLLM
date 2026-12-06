"""Measure full Qwen residual boundaries without modifying captured computation."""

import argparse
from collections import Counter
import copy
import gc
import json
from pathlib import Path
import subprocess
import sys
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import executorch_split_host_probe as host
from tools import qwen_full_block_scale_control as scale
from tools import qwen_full_graph_preflight as fp, qwen_full_split_block_probe as split

RUN = "goal-qwen-full-boundaries-20261206"
SCALE_RECEIPT = scale.LOCK.with_name("qwen-full-block-scale-control-20261206.json")
LENGTH = split.TOKEN_COUNT
WIDTH = 1024
LAYERS = 28
LABELS = tuple(f"{i:02d}/{part}" for i in range(LAYERS) for part in ("attention_residual", "mlp_residual"))
BOUNDARIES = len(LABELS)
# Triage thresholds only; neither replaces the existing parity or zero gate.
ABSOLUTE_THRESHOLD = 0.001
SCALED_RMS_THRESHOLD = 0.001


def owner(node):
    stack = node.meta.get("nn_module_stack", {})
    return list(stack.values())[-1][0] if stack else ""


def value_source(node):
    # The pinned full-precision residual lowers through identity dtype casts.
    from torch.fx import Node

    while isinstance(node, Node) and str(node.target) in ("aten.to.dtype", "aten.to.device", "aten._to_copy.default"):
        source = node.args[0]
        if not isinstance(source, Node):
            break
        before, after = source.meta["val"], node.meta["val"]
        if (before.dtype, before.device, before.shape) != (after.dtype, after.device, after.shape):
            break
        node = source
    return node


def exact_boundaries(graph, token_count=LENGTH):
    from torch.fx import Node

    output, = (n for n in graph.graph.nodes if n.op == "output")
    logits, = output.args[0]
    groups = {f"layers.{i}": [] for i in range(LAYERS)}
    for n in graph.graph.nodes:
        key = owner(n)
        if key in groups and str(n.target) == "aten.add.Tensor":
            groups[key].append(n)
    previous = None
    discovered = []
    for key, nodes in groups.items():
        fp.require(len(nodes) == 2, "unexpected_block_residual_count")
        a, b = nodes
        fp.require(len(a.args) == len(b.args) == 2 and not a.kwargs and not b.kwargs
                   and all(isinstance(n, Node) for n in (*a.args, *b.args))
                   and (value_source(a.args[0]) is previous if previous is not None
                        else owner(value_source(a.args[0])) == "tok_embeddings")
                   and owner(a.args[1]).startswith(key + ".attention")
                   and value_source(b.args[0]) is a
                   and owner(b.args[1]).startswith(key + ".feed_forward"),
                   "unverified_residual_operands")
        fp.require(all(tuple(n.meta["val"].shape) == (1, token_count, WIDTH)
                       and n.meta["val"].dtype == logits.meta["val"].dtype for n in nodes),
                   "unexpected_residual_metadata")
        discovered.extend(nodes)
        previous = b
    return output, logits, discovered


def append_outputs(graph, token_count=LENGTH):
    from torch.export.graph_signature import OutputKind, OutputSpec, TensorArgument
    from torch.utils._pytree import tree_structure

    output, logits, boundaries = exact_boundaries(graph, token_count)
    sig = copy.deepcopy(graph.graph_signature)
    fp.require(len(sig.output_specs) == 1 and sig.output_specs[0].kind is OutputKind.USER_OUTPUT
               and sig.output_specs[0].arg.name == logits.name, "unexpected_original_output_signature")
    sig.output_specs.extend(OutputSpec(OutputKind.USER_OUTPUT, TensorArgument(n.name), None)
                            for n in boundaries)
    # This is the one change to the captured graph: retain original nodes and append existing values.
    output.args = ((logits, *boundaries),)
    graph.graph.lint()
    graph.graph_module.recompile()
    tapped = graph._update(graph.graph_module, sig)
    tapped.module_call_graph[0].signature.out_spec = tree_structure(tuple(0 for _ in range(1 + BOUNDARIES)))
    tapped.validate()
    return tapped


def evaluate(torch, module, tokens, arms, *, tapped):
    target = module.get_buffer(split.B_KEY)
    result = {}
    try:
        for name in ("a", "b"):
            target.copy_(arms[name])
            out = module(tokens)
            result[name] = validate_outputs(torch, out) if tapped else fp.fixed_logits(torch, out, LENGTH)
    finally:
        target.copy_(arms["a"])
    return result


def validate_outputs(torch, values, token_count=LENGTH):
    fp.require(isinstance(values, (tuple, list)) and len(values) == BOUNDARIES + 1,
               "unexpected_tapped_output_count")
    logits = fp.fixed_logits(torch, values[0], token_count)
    fp.require(all(t.dtype == torch.float32 and tuple(t.shape) == (1, token_count, WIDTH)
                   and torch.isfinite(t).all().item() for t in values[1:]), "invalid_tapped_residuals")
    return logits, torch.stack(tuple(values[1:]))


def worker(directory, spec):
    import torch
    from executorch.runtime import Runtime

    host.check_runtime()
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    model = directory / split.GRAPH
    side = (directory if spec["arm"] == "a" else directory / "changed") / split.SIDE
    fp.require(split.artifact_digest(model) == spec["pte"] and split.artifact_digest(side) == spec["ptd"][spec["arm"]],
               "tapped_artifact_digest_mismatch")
    runtime = Runtime.get().load_program(model, data_path=side)
    method = runtime.load_method("forward")
    x = torch.tensor([fp.PREFIXES[0]], dtype=torch.long)
    logits, trace = validate_outputs(torch, method.execute([x]))
    return logits.contiguous().numpy().tobytes() + trace.contiguous().numpy().tobytes()


def replay(torch, args, report, previous):
    expected_logits = LENGTH * 151936 * 4
    expected_total = expected_logits + BOUNDARIES * LENGTH * WIDTH * 4
    buffers = {}
    for arm in ("a", "b", "b", "a"):
        spec = {"arm": arm, "pte": report["pte"], "ptd": report["ptd"]}
        result = subprocess.run([sys.executable, "-I", "-B", str(Path(__file__).resolve()),
                                 "--worker", str(args.artifact_dir)],
                                input=json.dumps(spec).encode(), capture_output=True, timeout=100)
        fp.require(result.returncode == 0 and len(result.stdout) == expected_total, "tapped_runtime_worker_failed")
        payload = result.stdout
        fp.require(scale.digest(payload[:expected_logits]) == previous[f"{arm}_sha256"],
                   "taps_changed_original_runtime_logits")
        if arm in buffers:
            fp.require(buffers[arm] == payload, "tapped_fresh_process_not_bitwise")
        buffers[arm] = payload
    report.update(original_logits_bitwise={"a": True, "b": True}, fresh_reopen_bitwise={"a": True, "b": True})
    return {arm: torch.frombuffer(bytearray(raw[expected_logits:]), dtype=torch.float32)
            .reshape(BOUNDARIES, 1, LENGTH, WIDTH) for arm, raw in buffers.items()}


def metrics(torch, runtime, oracle):
    reference = oracle.double()
    err = runtime.double() - reference
    l_inf = err.abs().amax(dim=-1).squeeze(1)
    rms = err.square().mean(dim=-1).sqrt().squeeze(1)
    rms_ref = reference.square().mean(dim=-1).sqrt().squeeze(1)
    relative = rms / rms_ref.clamp(min=1e-8)
    return [{"tap": name, "max_abs": l_inf[i].tolist(), "rms": rms[i].tolist(),
             "reference_rms": rms_ref[i].tolist(), "scaled_rms": relative[i].tolist()}
            for i, name in enumerate(LABELS)]


def first_crossings(rows):
    thresholds = {"max_abs": ABSOLUTE_THRESHOLD, "scaled_rms": SCALED_RMS_THRESHOLD}
    first = {}
    for metric, threshold in thresholds.items():
        positions = []
        for pos in range(LENGTH):
            hit = next((i for i, row in enumerate(rows) if row[metric][pos] > threshold), None)
            positions.append(None if hit is None else {
                "last_below": rows[hit - 1]["tap"] if hit else None,
                "first_above": rows[hit]["tap"], "value": rows[hit][metric][pos]})
        first[metric] = positions
    return first


def prepare(torch, args, config, report, packed):
    graph, tokens, arms = scale.capture(torch, config, args.model_dir, report)
    expected, scales = scale.reference_inventory(torch, graph)
    fp.require(Counter(packed) == expected, "full_reference_weight_inventory_changed")
    original = evaluate(torch, graph.module(), tokens, arms, tapped=False)
    split.phase(report, "append_residual_outputs")
    tapped = append_outputs(graph)
    module = tapped.module()
    unrounded = evaluate(torch, module, tokens, arms, tapped=True)
    fp.require(all(torch.equal(original[arm], unrounded[arm][0]) for arm in ("a", "b")),
               "taps_changed_original_torchao_logits")
    report["torchao_logits_before_after_taps_bitwise"] = True
    args.artifact_dir.mkdir(mode=0o700)
    split.lower_packed(torch, tapped, args.artifact_dir, report, arms)
    fp.require(len(scales) == len(split.BASE_NAMES)
               and all(tapped.state_dict[key].data_ptr() == t.data_ptr() for key, t in scales.items()),
               "reference_scales_rebound_after_lowering")
    for key, tensor in scales.items():
        dest = module.get_parameter(key) if key in tapped.graph_signature.parameters else module.get_buffer(key)
        fp.require(dest.data_ptr() == tensor.data_ptr(), "reference_scales_not_bound_to_execution")
        dest.copy_(tensor.to(torch.bfloat16))
    split.phase(report, "bf16_scale_reference")
    aligned = evaluate(torch, module, tokens, arms, tapped=True)
    return {arm: aligned[arm][1] for arm in aligned}, {arm: aligned[arm][0] for arm in aligned}


def measure(args, report):
    config = fp.preflight(args.model_dir, args.params, report)
    torch = split.guarded()
    previous = scale.frozen_receipt()
    split.phase(report, "original_packed_audit")
    original_packed = scale.read_artifact(args.baseline_dir, previous, ordered=True)
    with torch.no_grad():
        reference, ref_logits = prepare(torch, args, config, report, original_packed)
    gc.collect()
    split.phase(report, "tapped_packed_audit")
    observed_packed = scale.read_artifact(args.artifact_dir, report, ordered=True)
    fp.require(observed_packed == original_packed, "ordered_packed_filter_or_scale_changed")
    fp.require(report["ptd"] == previous["ptd"], "tapped_artifact_changed_sidecar_bytes")
    report.update(ordered_packed_pairs_unchanged=len(observed_packed), sidecars_byte_identical=True)
    split.phase(report, "fresh_tapped_replay")
    runtime = replay(torch, args, report, previous)
    original_outputs = scale.run_runtime(args.baseline_dir, previous)
    prior_aligned = json.loads(SCALE_RECEIPT.read_bytes())["runtime_vs_aligned"]
    for arm in ("a", "b"):
        actual = torch.frombuffer(bytearray(original_outputs[arm]), dtype=torch.float32).reshape_as(ref_logits[arm])
        actual_error = fp.max_error(actual, ref_logits[arm])
        fp.require(actual_error == prior_aligned[arm]["max_abs"], "aligned_full_reference_drift")
        report.setdefault("aligned_final_logits_max_abs", {})[arm] = actual_error
    report["thresholds_for_localization_only"] = {
        "l_inf": ABSOLUTE_THRESHOLD, "scaled_rms": SCALED_RMS_THRESHOLD}
    report["boundary_metrics"] = {arm: metrics(torch, runtime[arm], reference[arm]) for arm in ("a", "b")}
    report["first_crossings"] = {arm: first_crossings(rows) for arm, rows in report["boundary_metrics"].items()}
    report["a_b_residuals_exact_before_final_adapter"] = {
        name: bool(torch.equal(t["a"][:-2], t["b"][:-2])) for name, t in
        (("runtime", runtime), ("reference", reference))}
    fp.require(all(report["a_b_residuals_exact_before_final_adapter"].values()),
               "early_activation_changed_with_last_layer_adapter")
    adapter_rt = runtime["b"] - runtime["a"]
    adapter_ref = reference["b"] - reference["a"]
    report["last_layer_adapter_delta"] = metrics(torch, adapter_rt, adapter_ref)[-2:]
    report.update(status="observed", phase="complete", prefix_length=LENGTH, tap_count=BOUNDARIES)


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--worker":
        try:
            sys.stdout.buffer.write(worker(Path(sys.argv[2]), json.load(sys.stdin)))
        except Exception as error:
            print(type(error).__name__, file=sys.stderr)
            return 1
        return 0
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("model-dir", "params", "baseline-dir", "artifact-dir", "receipt"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    report = {"run_id": RUN, "status": "failed", "phase": "validation"}
    try:
        measure(args, report)
    except Exception as error:
        report["reason"] = error.args[0] if type(error) is host.ProbeError else type(error).__name__
        report["probe_location"] = [f"line_{f.lineno}" for f in traceback.extract_tb(error.__traceback__)
                                    if Path(f.filename).name == Path(__file__).name]
    args.receipt.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    return int(report["status"] != "observed")


if __name__ == "__main__":
    raise SystemExit(main())
