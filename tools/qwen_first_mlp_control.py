"""Cross real Qwen block-0 MLP backends with each exact captured residual."""

import argparse
from collections import Counter
import gc
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import executorch_split_host_probe as host
from tools import qwen_first_projection_control as pr
from tools import qwen_full_block_scale_control as scale
from tools import qwen_full_boundary_control as full
from tools import qwen_full_graph_preflight as fp, qwen_full_split_block_probe as split

RUN = "goal-qwen-first-mlp-20261206"
LOCK = scale.LOCK.with_name("qwen-full-boundaries-20261206.json")
LENGTH, WIDTH, HIDDEN = split.TOKEN_COUNT, 1024, 3072
NAMES = ("gate", "up", "down")
FULL_PREFIX = "layers.0.feed_forward."
FULL_SUFFIX = ".parametrizations.weight.original0"
STAGES = ("rmsnorm", "gate", "up", "product", "down", "residual")


def native_trace(torch, directory, locked):
    prior = scale.frozen_receipt()
    fp.require(locked["status"] == "observed" and locked["ptd"] == prior["ptd"]
               and locked["tap_count"] == full.BOUNDARIES, "unexpected_tapped_program_receipt")
    spec = {"arm": "a", "pte": locked["pte"], "ptd": locked["ptd"]}
    result = subprocess.run([sys.executable, "-I", "-B", str(Path(full.__file__)), "--worker", str(directory)],
                            input=json.dumps(spec).encode(), capture_output=True, timeout=100)
    pivot = LENGTH * 151936 * 4
    expected = pivot + full.BOUNDARIES * LENGTH * WIDTH * 4
    fp.require(result.returncode == 0 and len(result.stdout) == expected
               and scale.digest(result.stdout[:pivot]) == prior["a_sha256"], "tapped_a_runtime_replay_failed")
    logits = torch.frombuffer(bytearray(result.stdout[:pivot]), dtype=torch.float32).reshape(1, LENGTH, 151936)
    residuals = torch.frombuffer(bytearray(result.stdout[pivot:]), dtype=torch.float32)
    return logits, residuals.reshape(full.BOUNDARIES, 1, LENGTH, WIDTH)


def reference_trace(torch, args, config, packed, report):
    graph, tokens, arms = scale.capture(torch, config, args.model_dir, report)
    ref, scales, keyed = scale.reference_inventory(torch, graph, with_keys=True)
    fp.require(ref == Counter(packed), "reconstructed_full_filter_inventory_changed")
    order = []
    for node in graph.graph.nodes:
        if str(node.target) != "aten.linear.default":
            continue
        w = node.args[1]
        if str(getattr(w, "target", "")) == "torchao.dequantize_affine.default":
            key = split.node_key(graph, w.args[0].name)
            fp.require(key in keyed, "unknown_full_linear_key")
            order.append(key)
    fp.require(len(order) == len(keyed) and set(order) == set(keyed)
               and tuple(keyed[k] for k in order) == packed, "execution_order_weight_correspondence_changed")
    report["exact_packed_call_sequence_count"] = len(order)
    expected_mlp = {name: keyed[FULL_PREFIX + tag + FULL_SUFFIX]
                    for name, tag in zip(NAMES, ("w1", "w3", "w2"), strict=True)}
    tapped = full.append_outputs(graph)
    module = tapped.module()
    for key, tensor in scales.items():
        dest = module.get_parameter(key) if key in tapped.graph_signature.parameters else module.get_buffer(key)
        fp.require(dest.data_ptr() == tensor.data_ptr(), "reconstructed_scales_not_bound_to_graph")
        dest.copy_(tensor.to(torch.bfloat16))
    module.get_buffer(split.B_KEY).copy_(arms["a"])
    return full.validate_outputs(torch, module(tokens)), expected_mlp


def capture_mlp(torch, args, config, x, *, layer=0):
    from safetensors import safe_open
    from torchao.quantization import Int8DynamicActivationIntxWeightConfig, quantize_
    from torchao.quantization.granularity import PerGroup
    from torchao.utils import unwrap_tensor_subclass

    fp.require(config["dim"] == WIDTH and config["hidden_dim"] == HIDDEN and config["norm_eps"] == 1e-6,
               "unexpected_first_mlp_config")
    with safe_open(args.model_dir / "model.safetensors", framework="pt", device="cpu") as source:
        norm = source.get_tensor(f"model.layers.{layer}.post_attention_layernorm.weight")
        weights = {key: source.get_tensor(f"model.layers.{layer}.mlp.{key}_proj.weight") for key in NAMES}
    fp.require(norm.shape == (WIDTH,) and [tuple(weights[k].shape) for k in NAMES] ==
               [(HIDDEN, WIDTH), (HIDDEN, WIDTH), (WIDTH, HIDDEN)]
               and all(t.dtype == torch.bfloat16 and torch.isfinite(t).all().item()
                       for t in (norm, *weights.values())), "unexpected_first_mlp_tensors")

    class FirstMLP(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.register_buffer("norm", norm.float())
            for key, weight in weights.items():
                fc = torch.nn.Linear(weight.shape[1], weight.shape[0], bias=False)
                fc.weight = torch.nn.Parameter(weight.float(), requires_grad=False)
                setattr(self, key, fc)

        def forward(self, x):
            h = x * torch.rsqrt(x.square().mean(-1, keepdim=True) + config["norm_eps"]) * self.norm
            g, u = self.gate(h), self.up(h)
            p = torch.nn.functional.silu(g) * u
            d = self.down(p)
            return h, g, u, p, d, x + d

    model = FirstMLP().eval()
    quantize_(model, Int8DynamicActivationIntxWeightConfig(
        weight_dtype=torch.int4, weight_granularity=PerGroup(split.GROUP),
        intx_choose_qparams_algorithm="hqq_scale_only"))
    unwrap_tensor_subclass(model)
    return torch.export.export(model, (x,), strict=True)


def emit_mlp(graph, directory, report, *, delegate_count=len(NAMES)):
    from executorch.backends.xnnpack.partition.xnnpack_partitioner import XnnpackDynamicallyQuantizedPartitioner
    from executorch.exir import to_edge_transform_and_lower
    from executorch.exir.schema import DelegateCall

    program = to_edge_transform_and_lower(
        graph, partitioner=[XnnpackDynamicallyQuantizedPartitioner(per_op_mode=True)]).to_executorch()
    plan, = program._emitter_output.program.execution_plan
    calls = [i.instr_args for chain in plan.chains for i in chain.instructions]
    fp.require([d.id for d in plan.delegates] == ["XnnpackBackend"] * delegate_count
               and sum(type(c) is DelegateCall for c in calls) == delegate_count,
               "unexpected_first_mlp_delegate_count")
    report["portable_operators"] = [f"{op.name}.{op.overload}" for op in plan.operators]
    with (directory / split.GRAPH).open("xb") as file:
        program.write_to_file(file)


def as_stages(torch, values, *, length=LENGTH):
    fp.require(isinstance(values, (tuple, list)) and len(values) == len(STAGES),
               "unexpected_stage_count")
    for value, n in zip(values, (WIDTH, HIDDEN, HIDDEN, HIDDEN, WIDTH, WIDTH), strict=True):
        fp.require(value.shape == (1, length, n) and value.dtype == torch.float32
                   and torch.isfinite(value).all().item(), "unexpected_first_mlp_stage")
    return dict(zip(STAGES, (value.clone() for value in values), strict=True))


def difference(torch, delta, ref):
    actual, denom = delta.double(), ref.double().square().mean(dim=-1).sqrt().clamp(min=1e-8)
    rms = actual.square().mean(dim=-1).sqrt()
    maximum = actual.abs().amax(dim=-1)
    return {"max": float(maximum.max()), "row_max": maximum[0].tolist(),
            "row_rms": rms[0].tolist(), "row_scaled_rms": (rms / denom)[0].tolist()}


def effect_report(torch, r):
    # First character is implementation, second is captured-input source.
    out = {}
    for key in STAGES:
        tt, tx, xt, xx = (r[arm][key].double() for arm in ("tt", "tx", "xt", "xx"))
        effects = {"native_gap": xx - tt, "t_backend_input_effect": tx - tt,
                   "x_backend_input_effect": xx - xt, "backend_same_t_input": xt - tt,
                   "backend_same_x_input": xx - tx, "interaction": (xx - xt) - (tx - tt)}
        out[key] = {label: difference(torch, value, tt) for label, value in effects.items()}
    return out


def qparam_report(torch, left, right, coder):
    p, ps, pz = coder(torch, left)
    q, qs, qz = coder(torch, right)
    diff = q - p
    inverse = pr.qd8_qparams(torch, left)[0] if coder is pr.qd8_model else ps.reciprocal()
    near = left * inverse
    rounded = near.floor() + 0.5
    ties = (near - rounded).abs()
    # Freeze the source inverse and zero point; both pinned paths round the
    # FP32 product before adding the zero point and clipping.
    q_frozen = ((right * inverse).round() + pz).clamp(-128, 127).to(torch.int64)
    p_frozen = (near.round() + pz).clamp(-128, 127).to(torch.int64)
    fp.require(torch.equal(p, p_frozen), "source_quantizer_frozen_formula_disagreed")
    changed = diff != 0
    return {
        "mismatched_codes_per_row": changed.sum(-1)[0].tolist(),
        "max_integer_code_gap_per_row": diff.abs().amax(-1)[0].tolist(),
        "scale_gap_per_row": (qs - ps).abs().flatten().tolist(),
        "zero_point_gap_per_row": (qz - pz).flatten().tolist(),
        "row_extremum_indices_unchanged": ((left.argmin(-1) == right.argmin(-1))
                                            & (left.argmax(-1) == right.argmax(-1)))[0].tolist(),
        "source_codes_equal_frozen_rule": bool(torch.equal(p, p_frozen)),
        "changed_codes_under_frozen_source_rule": (p_frozen != q_frozen).sum(-1)[0].tolist(),
        "largest_boundary_distance_among_changed": torch.where(changed, ties, 0).amax(-1)[0].tolist(),
    }


def verify_full_cross(torch, r, trace, locked, report):
    natural = {"t": r["tt"]["residual"], "x": r["xx"]["residual"]}
    truth = {"t": trace["t"][1], "x": trace["x"][1]}
    report["compact_vs_full_natural_mlp"] = {
        key: difference(torch, natural[key].double() - truth[key].double(), truth[key]) for key in truth}
    fp.require(all(torch.equal(natural[key], truth[key]) for key in truth), "compact_natural_mlp_output_drift")
    stored = locked["boundary_metrics"]["a"]
    report["reproduced_full_boundary_errors"] = all(
        difference(torch, trace["x"][i].double() - trace["t"][i].double(), trace["t"][i])["row_max"]
        == stored[i]["max_abs"] for i in (0, 1))
    fp.require(report["reproduced_full_boundary_errors"], "full_block0_error_receipt_drift")


def quantize_once(torch, args, config, trace, expected_mlp, report):
    from executorch.runtime import Runtime

    graph = capture_mlp(torch, args, config, trace["t"][0])
    quant, expected, keyed = pr.quantized_weights(torch, graph, names=NAMES, with_keys=True)
    fp.require(len(expected) == 3 and keyed == expected_mlp, "first_mlp_filter_fqn_fingerprint_mismatch")
    with tempfile.TemporaryDirectory(prefix="qwen-real-first-mlp-") as directory:
        directory = Path(directory)
        emit_mlp(graph, directory, report)
        pte = split.artifact_digest(directory / split.GRAPH)
        actual = scale.read_artifact(directory, {"pte": pte}, delegate_count=len(NAMES), executed=True)
        fp.require(actual == tuple(keyed[k] for k in NAMES), "compact_mlp_packed_weights_differ")
        report.update(pte=pte, matching_mlp_packed_pairs=len(actual))
        module = graph.module()
        for _, full_scale, rounded in quant.values():
            full_scale.copy_(rounded)
        runtime_program = Runtime.get().load_program(directory / split.GRAPH)
        method = runtime_program.load_method("forward")
        read = {}
        for source in ("t", "x"):
            inp = trace[source][0]
            before = scale.digest(inp.numpy().tobytes())
            read["t" + source] = as_stages(torch, module(inp))
            read["x" + source] = as_stages(torch, method.execute([inp]))
            repeated = as_stages(torch, method.execute([inp]))
            fp.require(all(torch.equal(t, repeated[k]) for k, t in read["x" + source].items())
                       and scale.digest(inp.numpy().tobytes()) == before, "mlp_runtime_or_input_not_stable")
    return quant, read


def compare_direct_down(torch, args, expected, read, report):
    from executorch.runtime import Runtime
    from safetensors import safe_open
    from torchao.quantization import Int8DynamicActivationIntxWeightConfig, quantize_
    from torchao.quantization.granularity import PerGroup
    from torchao.utils import unwrap_tensor_subclass

    with safe_open(args.model_dir / "model.safetensors", framework="pt", device="cpu") as source:
        w = source.get_tensor("model.layers.0.mlp.down_proj.weight").float()

    class Down(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.down = torch.nn.Linear(HIDDEN, WIDTH, bias=False)
            self.down.weight = torch.nn.Parameter(w, requires_grad=False)

        def forward(self, x):
            return self.down(x)

    model = Down().eval()
    quantize_(model, Int8DynamicActivationIntxWeightConfig(
        weight_dtype=torch.int4, weight_granularity=PerGroup(split.GROUP),
        intx_choose_qparams_algorithm="hqq_scale_only"))
    unwrap_tensor_subclass(model)
    graph = torch.export.export(model, (read["tt"]["product"],), strict=True)
    quant, _, keyed = pr.quantized_weights(torch, graph, names=("down",), with_keys=True)
    fp.require(keyed == {"down": expected}, "direct_down_wrong_weight_pair")
    stats = {}
    with tempfile.TemporaryDirectory(prefix="qwen-real-first-down-") as directory:
        directory = Path(directory)
        emit_mlp(graph, directory, stats, delegate_count=1)
        pte = split.artifact_digest(directory / split.GRAPH)
        actual = scale.read_artifact(directory, {"pte": pte}, delegate_count=1, executed=True)
        fp.require(actual == (expected,), "direct_down_packed_bytes_differ")
        module = graph.module()
        matrix, scale32, rounded = quant["down"]
        scale32.copy_(rounded)
        runtime_program = Runtime.get().load_program(directory / split.GRAPH)
        method = runtime_program.load_method("forward")

        def runtime(x):
            y, = method.execute([x])
            fp.require(y.shape == (1, LENGTH, WIDTH) and y.dtype == torch.float32
                       and torch.isfinite(y).all().item(), "unexpected_direct_down_output")
            return y.clone()

        stats["product_sources"], fixed_outputs = {}, {}
        for arm, stages in read.items():
            product = stages["product"]
            t, x = module(product), runtime(product)
            same_backend = t if arm.startswith("t") else x
            fp.require(torch.equal(same_backend, stages["down"]), "direct_down_native_stage_drift")
            ao, qd = pr.torchao_codes(torch, product), pr.qd8_model(torch, product)
            t_ref, _ = pr.grouped_oracle(torch, ao, matrix, rounded)
            x_ref, _ = pr.grouped_oracle(torch, qd, matrix, rounded)
            fixed_outputs[arm] = {"t": t, "x": x, "t_model": t_ref, "x_model": x_ref}
            stats["product_sources"][arm] = {
                "direct_matches_compact_natural_stage": bool(torch.equal(same_backend, stages["down"])),
                "direct_vs_compact_same_backend": difference(torch, same_backend.double() - stages["down"], stages["down"]),
                "same_input_backend_gap": difference(torch, x.double() - t, t),
                "source_models_code_mismatches_per_row": (ao[0] != qd[0]).sum(-1)[0].tolist(),
                "source_models_zero_point_gap_per_row": (qd[2] - ao[2]).flatten().tolist(),
                "source_models_step_gap_per_row": (qd[1] - ao[1]).abs().flatten().tolist(),
                "modeled_backend_delta": difference(torch, x_ref - t_ref, t_ref),
                "unexplained_modeled_backend_delta": difference(torch, (x.double() - t) - (x_ref - t_ref), t),
            }
        stats["cross_product_at_fixed_down"] = {}
        for left, right in (("tt", "xt"), ("tx", "xx"), ("tt", "xx")):
            pair = {}
            pl, pright = read[left]["product"], read[right]["product"]
            for key, coder in (("t", pr.torchao_codes), ("x", pr.qd8_model)):
                base, changed = (fixed_outputs[arm][key] for arm in (left, right))
                before, after = (fixed_outputs[arm][key + "_model"] for arm in (left, right))
                observed, predicted = changed.double() - base, after - before
                pair[key] = {"product_codes": qparam_report(torch, pl, pright, coder),
                             "observed": difference(torch, observed, base),
                             "predicted": difference(torch, predicted, before),
                             "unexplained": difference(torch, observed - predicted, base)}
            stats["cross_product_at_fixed_down"][left + "_to_" + right] = pair
        stats["single_channel_threshold"] = single_channel_threshold(
            torch, read["tt"]["product"], read["xt"]["product"], matrix, rounded, runtime)
    report["direct_down"] = stats


def single_channel_threshold(torch, source, peer_product, matrix, scales, runtime):
    """Fixed-extrema experiment; modeled codes are not a kernel readback."""
    pos = 3
    x = source[0, pos]
    inv, _ = pr.qd8_qparams(torch, source)
    inverse = inv[0, pos, 0]
    z = x * inverse
    halfway = z.floor() + 0.5
    eligible = ((x > x.min()) & (x < x.max()))
    base, peer = pr.qd8_model(torch, source), pr.qd8_model(torch, peer_product)
    actual_code_delta = peer[0][0, pos] - base[0][0, pos]
    # Prefer a channel where the untouched real products have a modeled code difference.
    rank = torch.where(eligible, (z - halfway).abs() - 2 * (actual_code_delta != 0), torch.inf).argsort()
    for channel in rank[:20].tolist():
        bound = halfway[channel] / inverse
        lower, upper = bound, bound
        for _ in range(8):
            lower = torch.nextafter(lower, torch.tensor(-torch.inf))
            upper = torch.nextafter(upper, torch.tensor(torch.inf))
        if not bool(lower > x.min() and upper < x.max() and (upper - lower) * inverse < .01):
            continue
        low, high = source.clone(), source.clone()
        low[0, pos, channel], high[0, pos, channel] = lower, upper
        lo, hi = pr.qd8_model(torch, low), pr.qd8_model(torch, high)
        q_delta = (hi[0] - lo[0])
        if not (torch.equal(lo[1], hi[1]) and torch.equal(lo[2], hi[2])
                and torch.count_nonzero(q_delta).item() == 1 and int(q_delta[0, pos, channel]) == 1):
            continue
        a, b = runtime(low), runtime(high)
        predicted = matrix[:, channel].double() * scales.reshape(WIDTH, -1)[:, channel // split.GROUP].double()
        predicted *= float(lo[1][0, pos, 0])
        observed = b[0, pos].double() - a[0, pos].double()
        other = b.double() - a.double()
        other[0, pos].zero_()
        real_sign = int(actual_code_delta[channel])
        real = runtime(peer_product)[0, pos].double() - runtime(source)[0, pos].double()
        return {"found": True, "modeled_code_delta_count": 1, "identical_scales_and_zero_points": True,
                "same_channel_as_real_modeled_code_change": bool(real_sign),
                "real_product_total_modeled_code_changes": int(torch.count_nonzero(actual_code_delta)),
                "predicted_jump_vs_signed_real_product_diff": float((real - predicted * real_sign).abs().max()),
                "other_rows_max": float(other.abs().max()), "observed_jump_max": float(observed.abs().max()),
                "predicted_jump_max": float(predicted.abs().max()),
                "observed_minus_predicted_max": float((observed - predicted).abs().max()),
                "observed_minus_predicted_rms": float((observed - predicted).square().mean().sqrt())}
    return {"found": False}


def oracle_report(torch, quant, read):
    out = {}
    for arm, stages in read.items():
        out[arm] = {}
        for name in NAMES:
            source = stages["product" if name == "down" else "rmsnorm"]
            codes = pr.torchao_codes(torch, source) if arm.startswith("t") else pr.qd8_model(torch, source)
            matrix, _, scales = quant[name]
            oracle, _ = pr.grouped_oracle(torch, codes, matrix, scales)
            out[arm][name] = difference(torch, stages[name].double() - oracle, oracle)
    return out


def measure(args, report):
    config = fp.preflight(args.model_dir, args.params, report)
    torch = split.guarded()
    locked = json.loads(LOCK.read_bytes())
    split.phase(report, "pinned_tapped_artifact")
    packed = scale.read_artifact(args.tapped_dir, locked, executed=True)
    split.phase(report, "native_trace")
    native_logits, x = native_trace(torch, args.tapped_dir, locked)
    with torch.no_grad():
        (ref_logits, t), expected_mlp = reference_trace(torch, args, config, packed, report)
        fp.require(fp.max_error(native_logits, ref_logits) == locked["aligned_final_logits_max_abs"]["a"],
                   "full_scale_aligned_logit_max_drift")
        trace = {"t": t[:2].clone(), "x": x[:2].clone()}
        del t, x, native_logits, ref_logits
        gc.collect()
        split.phase(report, "small_same_input_mlp")
        quant, read = quantize_once(torch, args, config, trace, expected_mlp, report)
        verify_full_cross(torch, read, trace, locked, report)
        report["crossed_effects"] = effect_report(torch, read)
        report["inputs"] = difference(torch, trace["x"][0].double() - trace["t"][0].double(), trace["t"][0])
        split.phase(report, "quantizer_diagnostics")
        report["qd8_code_diagnostics"] = {}
        for stage in ("rmsnorm", "product"):
            report["qd8_code_diagnostics"][stage] = {
                "t_cross_inputs": qparam_report(torch, read["tt"][stage], read["tx"][stage], pr.torchao_codes),
                "x_cross_inputs": qparam_report(torch, read["xt"][stage], read["xx"][stage], pr.qd8_model),
            }
        report["projection_oracles"] = oracle_report(torch, quant, read)
        split.phase(report, "fixed_product_down")
        compare_direct_down(torch, args, expected_mlp["down"], read, report)
    report.update(status="observed", phase="complete", prefix_length=LENGTH)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("model-dir", "params", "tapped-dir", "receipt"):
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
