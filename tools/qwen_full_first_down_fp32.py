"""One self-contained precision substitution in the pinned fixed-prefix Linux Qwen."""

import argparse
from collections import Counter
import copy
import gc
import json
from pathlib import Path
import statistics
import subprocess
import sys
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import executorch_split_host_probe as host
from tools import qwen_first_mlp_control as mlp
from tools import qwen_first_projection_control as pr
from tools import qwen_full_block_scale_control as scale
from tools import qwen_full_boundary_control as full
from tools import qwen_full_graph_preflight as fp, qwen_full_split_block_probe as split
from tools import qwen_full_seed_intervention as seed

RUN = "goal-qwen-first-down-fp32-20261206"
KEY = mlp.FULL_PREFIX + "w2" + mlp.FULL_SUFFIX
EXPECTED = split.PACKED_KEYS - {KEY}
LENGTH, WIDTH, HIDDEN = split.TOKEN_COUNT, 1024, 3072
RUN_REPEATS = 3


def ordered_fqns(graph):
    result = []
    for node in graph.graph.nodes:
        if str(node.target) != "aten.linear.default":
            continue
        w = node.args[1]
        if str(getattr(w, "target", "")) == "torchao.dequantize_affine.default":
            result.append(split.node_key(graph, w.args[0].name))
    fp.require(len(result) == len(split.PACKED_KEYS) and set(result) == split.PACKED_KEYS,
               "original_linear_provenance_changed")
    return result


def expand_weight(torch, codes, scales):
    fp.require(tuple(codes.shape) == (WIDTH, HIDDEN) and codes.dtype == torch.int8
               and scales.dtype == torch.float32 and scales.numel() == WIDTH * HIDDEN // split.GROUP,
               "unexpected_down_weight_layout")
    dense = (codes.float().reshape(WIDTH, -1, split.GROUP) *
             scales.to(torch.bfloat16).float().reshape(WIDTH, -1, 1)).reshape(WIDTH, HIDDEN).contiguous()
    fp.require(torch.isfinite(dense).all().item(), "nonfinite_expanded_weight")
    return dense


def target_linear(graph):
    target, = (node for node in graph.graph.nodes if str(node.target) == "aten.linear.default"
               and str(getattr(node.args[1], "target", "")) == "torchao.dequantize_affine.default"
               and split.node_key(graph, node.args[1].args[0].name) == KEY)
    activation, weight = target.args[:2]
    packed, _, scale_node, zero = weight.args[:4]
    quantizer = activation.args[0]
    direct = quantizer.args[0]
    fp.require(not target.kwargs and (len(target.args) == 2 or target.args[2] is None)
               and tuple(weight.users) == (target,) and tuple(activation.users) == (target,)
               and str(activation.target) == "torchao.dequantize_affine.default"
               and str(quantizer.target) == "torchao.quantize_affine.default"
               and tuple(direct.meta["val"].shape) == (1, LENGTH, HIDDEN)
               and full.owner(direct) == mlp.FULL_PREFIX[:-1],
               "first_down_source_or_consumers_changed")
    return target, packed, scale_node, zero, direct, activation


def rewrite(torch, graph, report):
    node, packed, scales, zero, direct, old_activation = target_linear(graph)
    scale_key = split.node_key(graph, scales.name)
    sig = copy.deepcopy(graph.graph_signature)
    state = dict(graph.state_dict)
    w = expand_weight(torch, state[KEY], state[scale_key])
    # Explicit same-kernel oracle arithmetic on equal raw and modeled qd8 inputs
    # is collected below from the original down input sample, before export.
    old_repr = packed.meta["val"]
    packed.meta["val"] = old_repr.new_empty(old_repr.shape, dtype=torch.float32)
    state[KEY] = torch.nn.Parameter(w, requires_grad=False) if isinstance(state[KEY], torch.nn.Parameter) else w
    node.args = (direct, packed, *node.args[2:])
    graph.graph.eliminate_dead_code()
    dead = {n.name for n in (scales, zero) if n is not None and not n.users}
    fp.require(scales.name in dead and all(n.op == "placeholder" for n in (scales, zero) if n is not None),
               "unused_old_weight_parameters_not_proven")
    for n in (scales, zero):
        if n is not None and n.name in dead:
            del state[split.node_key(graph, n.name)]
            graph.graph.erase_node(n)
    sig.input_specs[:] = [spec for spec in sig.input_specs if spec.arg.name not in dead]
    fp.require(all(n is not old_activation for n in graph.graph.nodes)
               and tuple(packed.users) == (node,), "down_quantization_path_remained")
    graph.graph.lint()
    graph.graph_module.recompile()
    variant = graph._update(graph.graph_module, sig, state_dict=state)
    variant.validate()
    report.update(expanded_weight_bytes=w.numel() * w.element_size(),
                  expanded_weight_sha256=scale.digest(seed.byte_form(w)),
                  original_weight_fqn=KEY, direct_input_fp32=True)
    return variant, w


def same_kernel_control(torch, graph, tokens, w):
    from torch.export.graph_signature import OutputKind, OutputSpec, TensorArgument
    from torch.utils._pytree import tree_structure

    _, _, _, _, direct, _ = target_linear(graph)
    output, = (n for n in graph.graph.nodes if n.op == "output")
    pristine = output.args
    sig = copy.deepcopy(graph.graph_signature)
    sig.output_specs.append(OutputSpec(OutputKind.USER_OUTPUT, TensorArgument(direct.name), None))
    try:
        output.args = ((*pristine[0], direct),)
        graph.graph_module.recompile()
        probe = graph._update(graph.graph_module, sig)
        probe.module_call_graph[0].signature.out_spec = tree_structure((0, 0))
        _, sample = probe.module()(tokens)
    finally:
        output.args = pristine
        graph.graph_module.recompile()
    q, step, zero = pr.qd8_model(torch, sample)
    qdq = (q - zero).float() * step
    p, c = (torch.nn.functional.linear(x, w) for x in (sample, qdq))
    return mlp.difference(torch, p.double() - c.double(), c)


def set_scales(torch, module, graph, scales, rounded):
    for key, raw in scales.items():
        dest = module.get_parameter(key) if key in graph.graph_signature.parameters else module.get_buffer(key)
        dest.copy_(raw.to(torch.bfloat16) if rounded else raw)


def prepare(torch, args, config, packed, report):
    graph, tokens, arms = scale.capture(torch, config, args.model_dir, report)
    inv, refs, keyed = scale.reference_inventory(torch, graph, with_keys=True)
    names = ordered_fqns(graph)
    fp.require(inv == Counter(packed) and tuple(keyed[k] for k in names) == packed, "original_executed_filters_changed")
    target_idx = names.index(KEY)
    report["replaced_call_index"] = target_idx
    report["original_q4_bf16_fingerprint"] = list(packed[target_idx])
    raw = {k: v.clone() for k, v in refs.items()}
    module = graph.module()
    # The independent comparator is the unchanged scale-aligned TorchAO graph.
    set_scales(torch, module, graph, raw, True)
    source = full.evaluate(torch, module, tokens, arms, tapped=False)
    _, _, sc, _, _, _ = target_linear(graph)
    expected_weight = expand_weight(torch, graph.state_dict[KEY], raw[split.node_key(graph, sc.name)])
    report["same_fp32_kernel_raw_vs_modeled_qd8"] = same_kernel_control(torch, graph, tokens, expected_weight)
    set_scales(torch, module, graph, raw, False)
    del module
    split.phase(report, "one_projection_fx_rewrite")
    variant, w = rewrite(torch, graph, report)
    fp.require(torch.equal(expected_weight, w), "expanded_weight_oracle_mismatch")
    del expected_weight
    variant = full.append_outputs(variant)
    args.artifact_dir.mkdir(mode=0o700)
    split.lower_packed(torch, variant, args.artifact_dir, report, arms, packed_keys=EXPECTED,
                       portable_constant=seed.byte_form(w))
    # Also compare to a matched-precision TorchAO run to separate suffix divergence from the change in math.
    matching = variant.module()
    set_scales(torch, matching, variant, {k: v for k, v in raw.items() if k in variant.state_dict}, True)
    same_variant = full.evaluate(torch, matching, tokens, arms, tapped=True)
    return source, same_variant


def worker(directory, spec):
    import resource
    import time
    import torch
    from executorch.runtime import Runtime

    host.check_runtime()
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    model = directory / split.GRAPH
    side = (directory if spec["arm"] == "a" else directory / "changed") / split.SIDE
    fp.require(split.artifact_digest(model) == spec["pte"] and split.artifact_digest(side) == spec["ptd"][spec["arm"]],
               "unauthorized_runtime_artifact")
    tokens = torch.tensor([fp.PREFIXES[0]], dtype=torch.long)
    start = time.monotonic_ns()
    rp = Runtime.get().load_program(model, data_path=side)
    method = rp.load_method("forward")
    load_ms = (time.monotonic_ns() - start) / 1e6
    elapsed = []
    first = None
    trace = None
    for _ in range(1 + RUN_REPEATS):
        start = time.monotonic_ns()
        out = method.execute([tokens])
        elapsed.append((time.monotonic_ns() - start) / 1e6)
        if spec["tapped"]:
            logits, trace = full.validate_outputs(torch, out)
        else:
            logits, = out
            fp.fixed_logits(torch, logits, LENGTH)
        raw = seed.byte_form(logits)
        full_raw = raw + (seed.byte_form(trace) if trace is not None else b"")
        fp.require(first is None or full_raw == first, "repeated_forward_not_exact")
        first = full_raw
    record = {"setup_ms": load_ms, "first_forward_ms": elapsed[0], "warm_forward_ms": elapsed[1:],
              "maxrss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    return json.dumps(record).encode() + b"\n" + first


def runtime_result(torch, directory, spec, report):
    child = subprocess.run([sys.executable, "-I", "-B", str(Path(__file__).resolve()),
                            "--worker", str(directory)], input=json.dumps(spec).encode(),
                           capture_output=True, timeout=160)
    if child.returncode != 0:
        err = child.stderr.decode(errors="replace").strip().splitlines()[-1:]
        phase = report.get("phase", "runtime")
        raise host.ProbeError(f"{phase}_worker_{child.returncode}_{err[0] if err else 'absent'}")
    statistics_raw, raw = child.stdout.split(b"\n", 1)
    timing = json.loads(statistics_raw)
    logits_bytes = LENGTH * 151936 * 4
    trace_bytes = full.BOUNDARIES * LENGTH * WIDTH * 4 if spec["tapped"] else 0
    fp.require(len(raw) == logits_bytes + trace_bytes, "invalid_mixed_precision_output_payload")
    logits = torch.frombuffer(bytearray(raw[:logits_bytes]), dtype=torch.float32).reshape(1, LENGTH, 151936)
    trace = (torch.frombuffer(bytearray(raw[logits_bytes:]), dtype=torch.float32)
             .reshape(full.BOUNDARIES, 1, LENGTH, WIDTH)) if spec["tapped"] else None
    return logits, trace, timing, raw


def timed_replays(torch, args, report, prior, original_tapped):
    runs = {"baseline": {}, "variant": {}}
    artifact_choices = {"baseline": (args.tapped_dir, original_tapped, True),
                        "variant": (args.artifact_dir, report, True)}
    stats = []
    for lane, arm in (("baseline", "a"), ("variant", "a"), ("variant", "b"), ("baseline", "b"),
                      ("baseline", "a"), ("variant", "a")):
        path, info, tapped = artifact_choices[lane]
        spec = {"arm": arm, "pte": info["pte"], "ptd": info["ptd"], "tapped": tapped}
        logits, trace, timing, raw = runtime_result(torch, path, spec, report)
        if lane == "baseline":
            fp.require(scale.digest(seed.byte_form(logits)) == prior[arm + "_sha256"], "pinned_baseline_runtime_logit_drift")
        if arm in runs[lane]:
            fp.require(runs[lane][arm][-1] == raw, "a_fresh_reopen_changed")
        stats.append({"lane": lane, "arm": arm, **timing})
        runs[lane][arm] = (logits, trace, raw)
    report["timing_observations"] = stats
    report["timing_summary"] = {lane: {
        "warm_median_ms": statistics.median(v for r in stats if r["lane"] == lane for v in r["warm_forward_ms"]),
        "max_worker_rss_kib": max(r["maxrss_kib"] for r in stats if r["lane"] == lane)}
        for lane in runs}
    report["baseline_and_variant_a_restore_exact"] = True
    return runs


def summarize(torch, runs, source, same_variant, baseline_taps, frozen, report):
    a_b = {}
    for lane, arms in runs.items():
        native = {a: arms[a][0] for a in ("a", "b")}
        a_b[lane] = native
        report[lane + "_against_fixed_packed_torchao"] = scale.compare(torch, native, source)
        report[lane + "_logit_hashes"] = {a: scale.digest(seed.byte_form(native[a])) for a in native}
    for arm in ("a", "b"):
        fp.require(report["baseline_against_fixed_packed_torchao"][arm]["max_abs"] ==
                   frozen["aligned_final_logits_max_abs"][arm], "unchanged_reference_fixture_drift")
    report["variant_against_matching_torchao"] = scale.compare(torch, a_b["variant"],
                                                             {a: same_variant[a][0] for a in ("a", "b")})
    report["variant_direct_logit_and_adapter_change"] = scale.compare(torch, a_b["variant"], a_b["baseline"])
    xt = runs["variant"]["a"][1]
    fp.require(seed.equal(torch, xt[0], baseline_taps[0]), "replaced_math_changed_prior_attention")
    report["block0_attention_prior_tap_bitwise"] = True
    # The matched variant is the honest numerical comparator at the altered block.
    report["variant_vs_matching_torchao_early_taps"] = full.metrics(torch, xt, same_variant["a"][1])[:4]
    report["variant_vs_original_native_early_taps"] = full.metrics(torch, xt, baseline_taps)[:4]


def measure(args, report):
    config = fp.preflight(args.model_dir, args.params, report)
    torch = split.guarded()
    prior = scale.frozen_receipt()
    tapped = json.loads(mlp.LOCK.read_bytes())
    fp.require(tapped["ptd"] == prior["ptd"], "unrecognized_tapped_receipt")
    split.phase(report, "audited_model_baselines")
    packed = scale.read_artifact(args.baseline_dir, prior, executed=True)
    _, baseline_taps = mlp.native_trace(torch, args.tapped_dir, tapped)
    with torch.no_grad():
        source, same_variant = prepare(torch, args, config, packed, report)
    gc.collect()
    split.phase(report, "variant_packed_artifact_audit")
    check = scale.read_artifact(args.artifact_dir, report, delegate_count=len(EXPECTED), executed=True)
    i = report["replaced_call_index"]
    fp.require(check == packed[:i] + packed[i + 1:] and report["ptd"] == prior["ptd"],
               "non_target_packed_payload_or_adapters_changed")
    report.update(other_packed_calls_unchanged=len(check), original_sidecars_exact=True,
                  pte_growth_bytes=report["pte"]["size"] - tapped["pte"]["size"])
    split.phase(report, "compare_real_forward_paths")
    runs = timed_replays(torch, args, report, prior, tapped)
    summarize(torch, runs, source, same_variant, baseline_taps, tapped, report)
    report.update(status="observed", phase="complete", prefix_length=LENGTH)


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--worker":
        try:
            sys.stdout.buffer.write(worker(Path(sys.argv[2]), json.load(sys.stdin)))
        except Exception as error:
            print((error.args[0] if type(error) is host.ProbeError else type(error).__name__), file=sys.stderr)
            return 1
        return 0
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("model-dir", "params", "baseline-dir", "tapped-dir", "artifact-dir", "receipt"):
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
