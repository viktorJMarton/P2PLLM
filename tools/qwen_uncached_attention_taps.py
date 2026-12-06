"""Trace actual uncached Qwen layer-12 SDPA and replay its inputs on Linux."""

import argparse
import copy
import gc
import json
from pathlib import Path
import subprocess
import sys
import traceback
import tempfile
from math import prod

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import qwen_cached_attention_cross as cross
from tools import qwen_cached_boundary_control as prior
from tools import qwen_full_boundary_control as boundary

cache, base, fp = prior.cache, prior.base, prior.fp
N = cache.ROWS
LABELS = ("incoming", "q", "k", "v", "mask", "pre_o", "o", "residual")
SHAPES = ((1, N, 1024), *((1, 16, N, 128),)*3, (N, N),
          (1, N, 2048), (1, N, 1024), (1, N, 1024))
RUN = "goal-qwen-uncached-attention-taps-20261206"


def append(graph, report, *, layer=cross.LAYER, token_count=N, shapes=SHAPES):
    from torch.export.graph_signature import OutputKind, OutputSpec, TensorArgument
    from torch.fx import Node
    from torch.utils._pytree import tree_structure

    out, logits, residuals = boundary.exact_boundaries(graph, token_count=token_count)
    fp.require(1 <= layer < len(residuals) // 2, "invalid_attention_tap_layer")
    incoming, residual = residuals[2 * layer - 1:2 * layer + 1]
    attention = f"layers.{layer}.attention"
    sdpa_owner = attention if token_count == N else attention + ".SDPA"
    sdpa_nodes = [n for n in graph.graph.nodes
                  if str(n.target) == "aten.scaled_dot_product_attention.default"
                  and boundary.owner(n) == sdpa_owner]
    fp.require(len(sdpa_nodes) == 1, "unexpected_sdpa_node_count")
    sdpa, = sdpa_nodes
    if len(sdpa.args) == 4 and not sdpa.kwargs:
        q, k, v, mask = sdpa.args
    else:
        fp.require(len(sdpa.args) == 3 and set(sdpa.kwargs) == {"attn_mask"},
                   "unexpected_sdpa_signature")
        q, k, v = sdpa.args
        mask = sdpa.kwargs["attn_mask"]
    projection = boundary.value_source(residual.args[1])
    fp.require(str(projection.target) == "aten.linear.default"
               and boundary.owner(projection) == attention + ".wo", "unexpected_o_projection")
    activation, weight = projection.args[:2]
    quantizer = activation.args[0]
    fp.require(str(weight.target) == "torchao.dequantize_affine.default"
               and base.node_key(graph, weight.args[0].name).startswith(attention + ".wo.")
               and str(activation.target) == "torchao.dequantize_affine.default"
               and str(quantizer.target) == "torchao.quantize_affine.default"
               and tuple(activation.users) == (projection,),
               "unverified_o_quantization_ancestry")
    pre_o = quantizer.args[0]
    # Export can materialize the transpose before reshaping, without changing
    # values or order; verify the precise unary ancestry rather than skip it.
    root, transforms = pre_o, []
    reshape = {"aten.reshape.default", "aten.view.default", "aten._unsafe_view.default"}
    materialize = {"aten.clone.default", "aten.contiguous.default"}
    transpose = "aten.transpose.int"
    for _ in range(5):
        if root is sdpa:
            break
        target = str(root.target)
        transforms.append(target)
        if target == transpose:
            fp.require(root.args[1:] == (1, 2), "unexpected_attention_output_axes")
        elif target not in reshape | materialize:
            break
        root = root.args[0]
    report["pre_o_transform_targets"] = transforms
    structure = ["reshape" if t in reshape else t for t in transforms if t not in materialize]
    fp.require(root is sdpa and structure == ["reshape", transpose], "pre_o_not_sourced_from_sdpa")
    taps = (incoming, q, k, v, mask, pre_o, projection, residual)
    fp.require(all(isinstance(n, Node) and tuple(n.meta["val"].shape) == shape
                   for n, shape in zip(taps, shapes, strict=True)), "unexpected_attention_tap_shape")
    sig = copy.deepcopy(graph.graph_signature)
    fp.require(len(sig.output_specs) == 1 and sig.output_specs[0].kind is OutputKind.USER_OUTPUT
               and sig.output_specs[0].arg.name == logits.name, "unexpected_original_output_signature")
    sig.output_specs.extend(OutputSpec(OutputKind.USER_OUTPUT, TensorArgument(x.name), None) for x in taps)
    out.args = ((logits, *taps),)
    graph.graph.lint()
    graph.graph_module.recompile()
    tapped = graph._update(graph.graph_module, sig)
    tapped.module_call_graph[0].signature.out_spec = tree_structure(tuple(range(1 + len(taps))))
    tapped.validate()
    return tapped


def worker(directory, spec):
    torch = base.guarded()
    from executorch.runtime import Runtime

    pte = directory / base.GRAPH
    side = (directory if spec["arm"] == "a" else directory / "changed") / base.SIDE
    fp.require(base.artifact_digest(pte) == spec["pte"] and base.artifact_digest(side) == spec["side"],
               "wrong_trace_artifact_digest")
    program = Runtime.get().load_program(pte, data_path=side)
    method = program.load_method("forward")
    checked = []
    with torch.no_grad():
        for prefix in cache.PREFIXES:
            logits, *taps = method.execute([torch.tensor([prefix], dtype=torch.long)])
            fp.require(len(taps) == len(LABELS), "bad_tap_count")
            logits = fp.fixed_logits(torch, logits, N)
            for name, t, shape in zip(LABELS, taps, SHAPES, strict=True):
                fp.require(tuple(t.shape) == shape and t.dtype == (torch.bool if name == "mask" else torch.float32)
                           and torch.isfinite(t).all().item(), "bad_tap_value")
            checked.extend(t.contiguous().numpy().tobytes() for t in (logits, *taps))
    return b"".join(checked)


def invoke(torch, directory, spec):
    r = subprocess.run([sys.executable, "-I", "-B", str(Path(__file__).resolve()), "--worker", str(directory)],
                       input=json.dumps(spec).encode(), capture_output=True, timeout=100)
    fp.require(r.returncode == 0, "attention_tap_worker_failed")
    offset = 0
    logs, taps = [], []
    for _ in cache.PREFIXES:
        size = N * cache.VOCAB * 4
        logs.append(r.stdout[offset:offset+size])
        offset += size
        row = {}
        for name, shape in zip(LABELS, SHAPES, strict=True):
            size = prod(shape) * (1 if name == "mask" else 4)
            row[name] = torch.frombuffer(bytearray(r.stdout[offset:offset+size]),
                                         dtype=torch.bool if name == "mask" else torch.float32).reshape(shape)
            offset += size
        taps.append(row)
    fp.require(offset == len(r.stdout), "wrong_trace_size")
    return b"".join(logs), taps, prior.digest(r.stdout)


def measure(args, report):
    config = fp.preflight(args.model_dir, args.params, report)
    torch = base.guarded()
    with torch.no_grad():
        graph, _, arms = cache.packed.capture(torch, config, args.model_dir, report)
        base.phase(report, "trace_graph_signature")
        tapped = append(graph, report)
        args.artifact_dir.mkdir(mode=0o700)
        base.lower_packed(torch, tapped, args.artifact_dir, report, arms)
        del graph, tapped, arms
        gc.collect()
        reference = cache.packed.read_artifact(args.uncached_reference, cache.SIDE_ARTIFACTS, executed=True)
        actual = cache.packed.read_artifact(args.artifact_dir, report, executed=True)
        fp.require(len(actual) == 196 and actual == reference and report["ptd"] == cache.SIDE_ARTIFACTS["ptd"],
                   "tap_changed_ordered_packed_bytes_or_sidecars")
        report["ordered_packed_pairs_unchanged"] = len(actual)
        base.phase(report, "bitwise_original_logits")
        collected = {}
        for arm in ("a", "b", "a"):
            logits, taps, digest = invoke(torch, args.artifact_dir,
                                         {"arm": arm, "pte": report["pte"], "side": report["ptd"][arm]})
            if arm in collected:
                fp.require(collected[arm][0] == digest, "fresh_tapped_reopen_changed")
            else:
                original = cache.launch(args.uncached_reference, dict(cache.SIDE_ARTIFACTS, arm=arm, kind="uncached"),
                                        N*len(cache.PREFIXES))
                fp.require(logits == original, "taps_changed_original_logits")
            collected[arm] = digest, taps, prior.digest(logits)
        report.update(both_prefix_both_arm_logits_bitwise=True, fresh_a_reopen_bitwise=True)

        # The independent residual-tap build ensures that tapping SDPA does not change
        # the very residual being diagnosed, even if logits alone would hide it.
        old = json.loads(prior.FULL_RECEIPT.read_bytes())
        logs, raw = prior.traced_replay(args.traced_uncached, old, "a", False)
        cached = json.loads(cross.LOCK.read_bytes())
        fp.require([prior.digest(r) for r in raw] == cached["trace_sha256"]["uncached"]["a"]
                   and prior.digest(logs) == collected["a"][2], "old_trace_pin_changed")
        base.phase(report, "compare_actual_inputs_and_replay")
        args.config = config
        with tempfile.TemporaryDirectory(dir=args.artifact_dir) as d:
            qkv, out, core, norms, rope = cross.geometry(torch, args, report, cached, Path(d))
            result = {}
            metric = lambda a, b: cross.metric(torch, a, b)
            for label, blob, a, b in zip(("p", "q"), raw, collected["a"][1], collected["b"][1], strict=True):
                trace = prior.trace_tensor(torch, blob)
                reference_nodes = [trace[23], trace[24]]
                fp.require(all(torch.equal(a[key], value) for key, value in zip(
                    ("incoming", "residual"), reference_nodes, strict=True)), "trace_changed_existing_residual")
                fp.require(all(torch.equal(a[k], b[k]) for k in LABELS), "last_adapter_changed_early_taps")
                fp.require(torch.equal(a["mask"], torch.ones(N, N, dtype=torch.bool).tril()), "noncausal_full_mask")
                q, k, v = [t.reshape(1, N, -1, 128) for t in qkv[N](norms[0](a["incoming"]))]
                q, k = rope(norms[1](q), norms[2](k), *rope.get_freqs(None, N))
                q, k, v = (t.transpose(1, 2).contiguous() for t in (q, k, v))
                k, v = (t.repeat_interleave(2, 1).contiguous() for t in (k, v))
                def attention(q, k, v):
                    y, = core["batch5"](q.contiguous(), k.contiguous(), v.contiguous(), a["mask"])
                    return y.transpose(1, 2).reshape(1, N, 2048).contiguous()
                expected_pre_o = attention(q, k, v)
                true_input_pre_o = attention(a["q"], a["k"], a["v"])
                expected_o, = out[N](a["pre_o"].contiguous())
                replayed_o, = out[N](true_input_pre_o)
                standalone_o, = out[N](expected_pre_o)
                expected_residual = a["incoming"] + expected_o
                experiment = {
                    "standalone_to_actual_sdpa_inputs": {s: metric(t, a[s])
                                                         for s, t in zip(("q", "k", "v"), (q, k, v), strict=True)},
                    "standalone_pre_o_vs_actual": metric(expected_pre_o, a["pre_o"]),
                    "actual_inputs_replayed_pre_o_vs_actual": metric(true_input_pre_o, a["pre_o"]),
                    "actual_pre_o_replayed_o_vs_actual": metric(expected_o, a["o"]),
                    "replayed_attention_then_o_vs_actual_o": metric(replayed_o, a["o"]),
                    "standalone_attention_then_o_vs_actual_o": metric(standalone_o, a["o"]),
                    "actual_pre_o_replayed_residual_vs_actual": metric(expected_residual, a["residual"]),
                }
                # Last row measured separately so an unrelated earlier-row gap cannot localize P4.
                experiment["last_row"] = {
                    "standalone_pre_o": metric(expected_pre_o[:, -1:], a["pre_o"][:, -1:]),
                    "actual_inputs_replayed_pre_o": metric(true_input_pre_o[:, -1:], a["pre_o"][:, -1:]),
                    "actual_pre_o_replayed_o": metric(expected_o[:, -1:], a["o"][:, -1:]),
                    "actual_inputs_replayed_attention_and_o": metric(replayed_o[:, -1:], a["o"][:, -1:]),
                    "standalone_attention_and_o": metric(standalone_o[:, -1:], a["o"][:, -1:]),
                    "actual_pre_o_replayed_residual": metric(expected_residual[:, -1:], a["residual"][:, -1:]),
                }
                result[label] = experiment
        report.update(status="observed", phase="complete", comparisons=result, both_old_residuals_bitwise=True)


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--worker":
        # Set the existing runtime/logging guard before loading the native runtime.
        try:
            sys.stdout.buffer.write(worker(Path(sys.argv[2]), json.load(sys.stdin)))
        except Exception as error:
            print(type(error).__name__, file=sys.stderr)
            return 1
        return 0
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("model-dir", "params", "uncached-reference", "traced-uncached", "traced-cached",
                "artifact-dir", "receipt"):
        parser.add_argument("--"+key, type=Path, required=True)
    args = parser.parse_args()
    report = {"run_id": RUN, "status": "failed", "phase": "validation", "android_exercised": False}
    with args.receipt.open("x", encoding="utf-8") as file:
        try:
            measure(args, report)
        except Exception as error:
            report["reason"] = error.args[0] if type(error) is base.host.ProbeError else type(error).__name__
            report["probe_location"] = [f"line_{f.lineno}" for f in traceback.extract_tb(error.__traceback__)
                                        if Path(f.filename).name == Path(__file__).name]
        json.dump(report, file, indent=2, sort_keys=True)
        file.write("\n")
    return int(report["status"] != "observed")


if __name__ == "__main__":
    raise SystemExit(main())
