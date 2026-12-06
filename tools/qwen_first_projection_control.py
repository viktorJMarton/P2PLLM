"""Isolate real Qwen layer-0 Q/K/V from later-token effects on pinned Linux."""

import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import tempfile
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import executorch_split_host_probe as host
from tools import qwen_full_block_scale_control as scale
from tools import qwen_full_graph_preflight as fp, qwen_full_split_block_probe as split

RUN = "goal-qwen-first-projection-20261206"
NAMES = ("q", "k", "v")


def read_fixture(torch, config, model_dir):
    from safetensors import safe_open

    fp.require(config["dim"] == 1024 and config["head_dim"] == 128
               and (config["n_heads"], config["n_kv_heads"]) == (16, 8)
               and config["norm_eps"] == 1e-6 and not config["attention_qkv_bias"],
               "unexpected_first_attention_config")
    with safe_open(model_dir / "model.safetensors", framework="pt", device="cpu") as source:
        embedding = source.get_slice("model.embed_tokens.weight")
        fp.require(embedding.get_shape() == [151936, 1024], "unexpected_embedding_shape")
        emb = torch.cat([embedding[i:i + 1] for i in fp.PREFIXES[0]]).unsqueeze(0)
        norm = source.get_tensor("model.layers.0.input_layernorm.weight")
        weights = tuple(source.get_tensor(f"model.layers.0.self_attn.{name}_proj.weight")
                        for name in NAMES)
        norms = tuple(source.get_tensor(f"model.layers.0.self_attn.{name}_norm.weight")
                      for name in NAMES[:2])
    fp.require(norm.shape == (1024,) and emb.shape == (1, split.TOKEN_COUNT, 1024)
               and [tuple(w.shape) for w in weights] == [(2048, 1024), (1024, 1024), (1024, 1024)]
               and all(t.dtype == torch.bfloat16 and torch.isfinite(t).all().item()
                       for t in (emb, norm, *weights)), "invalid_fixture_tensor")
    fp.require(all(t.shape == (128,) and t.dtype == torch.bfloat16 and torch.isfinite(t).all().item()
                   for t in norms), "invalid_qk_norm_tensors")
    x = emb.float()
    return (x * torch.rsqrt(x.square().mean(-1, keepdim=True) + config["norm_eps"])
            * norm.float(), weights, norms)


def project(torch, weights, x, names=NAMES):
    from torchao.quantization import Int8DynamicActivationIntxWeightConfig, quantize_
    from torchao.quantization.granularity import PerGroup
    from torchao.utils import unwrap_tensor_subclass

    class QKV(torch.nn.Module):
        def __init__(self):
            super().__init__()
            for name, w in zip(names, weights, strict=True):
                linear = torch.nn.Linear(w.shape[1], w.shape[0], bias=False)
                linear.weight = torch.nn.Parameter(w.float(), requires_grad=False)
                setattr(self, name, linear)

        def forward(self, x):
            return tuple(getattr(self, name)(x) for name in names)

    module = QKV().eval()
    quantize_(module, Int8DynamicActivationIntxWeightConfig(
        weight_dtype=torch.int4, weight_granularity=PerGroup(split.GROUP),
        intx_choose_qparams_algorithm="hqq_scale_only"))
    unwrap_tensor_subclass(module)
    return torch.export.export(module, (x,), strict=True)


def quantized_weights(torch, graph, names=NAMES, *, with_keys=False):
    result = {}
    manifest = Counter()
    keyed = {}
    for node in graph.graph.nodes:
        if str(node.target) != "torchao.dequantize_affine.default" or tuple(node.args[-2:]) != (-8, 7):
            continue
        key, scale_key = (split.node_key(graph, node.args[i].name) for i in (0, 2))
        name = key.split(".", 1)[0]
        fp.require(name in names and name not in result and key == name + ".parametrizations.weight.original0",
                   "wrong_projection_provenance")
        matrix, s = (graph.state_dict[k] for k in (key, scale_key))
        zero = None if node.args[3] is None else graph.state_dict[split.node_key(graph, node.args[3].name)]
        n, k = matrix.shape
        fp.require(tuple(node.args[1]) == (1, split.GROUP)
                   and matrix.dtype == torch.int8 and int(matrix.min()) >= -8 and int(matrix.max()) <= 7
                   and s.dtype == torch.float32 and s.numel() == n * k // split.GROUP
                   and (zero is None or torch.count_nonzero(zero).item() == 0),
                   "wrong_projection_quantization")
        code = matrix.contiguous().view(-1).to(torch.uint8) + 8
        packed = code[::2] | (code[1::2] << 4)
        rounded = s.to(torch.bfloat16).contiguous()
        fp.require(torch.isfinite(rounded).all().item() and (rounded > 0).all().item(),
                   "invalid_projection_scale")
        item = (n, k, scale.digest(rounded.view(torch.uint16).numpy().tobytes()),
                scale.digest(packed.numpy().tobytes()))
        manifest[item] += 1
        keyed[name] = item
        result[name] = (matrix, s, rounded)
    fp.require(set(result) == set(names), "incomplete_projection_quantization")
    return (result, manifest, keyed) if with_keys else (result, manifest)


def emit(graph, directory, names=NAMES):
    from executorch.backends.xnnpack.partition.xnnpack_partitioner import XnnpackDynamicallyQuantizedPartitioner
    from executorch.exir import to_edge_transform_and_lower
    from executorch.exir.schema import DelegateCall

    program = to_edge_transform_and_lower(
        graph, partitioner=[XnnpackDynamicallyQuantizedPartitioner(per_op_mode=True)]).to_executorch()
    plan, = program._emitter_output.program.execution_plan
    calls = [i.instr_args for chain in plan.chains for i in chain.instructions]
    fp.require([d.id for d in plan.delegates] == ["XnnpackBackend"] * len(names)
               and len(calls) == len(names) and all(type(c) is DelegateCall for c in calls)
               and not plan.operators, "expected_qkv_delegates_only")
    with (directory / split.GRAPH).open("xb") as file:
        program.write_to_file(file)


def qd8_qparams(torch, x):
    # Source-level hypothesis, not a readback of dispatched microkernel codes.
    lo, hi = x.amin(dim=-1, keepdim=True).clamp(max=0), x.amax(dim=-1, keepdim=True).clamp(min=0)
    inv = torch.where(lo == hi, 1.0, 255.0 / (hi - lo))
    a, b = lo * inv, hi * inv
    zero = torch.where((-128 + a) + (127 + b) > 0, -128 - a, 127 - b).clamp(-128, 127).round()
    return inv, zero.to(torch.int64)


def qd8_model(torch, x):
    inv, zero = qd8_qparams(torch, x)
    codes = ((x * inv).round() + zero).clamp(-128, 127).to(torch.int64)
    return codes, inv.reciprocal(), zero


def torchao_codes(torch, x):
    from torchao.quantization.quant_primitives import MappingType, choose_qparams_affine, quantize_affine

    block = (1, 1, x.shape[-1])
    s, z = choose_qparams_affine(x, MappingType.ASYMMETRIC, block, target_dtype=torch.int8,
                                 quant_min=-128, quant_max=127, zero_point_dtype=torch.int8)
    q = quantize_affine(x, block, s, z, output_dtype=torch.int8, quant_min=-128, quant_max=127)
    return q.to(torch.int64), s.unsqueeze(-1), z.to(torch.int64).unsqueeze(-1)


def grouped_oracle(torch, activation, weight, scales):
    q, step, zero = activation
    # Pure int64 products/sums; no approximate floating GEMM in the integer dot.
    rows = (q - zero).reshape(-1, weight.shape[1] // split.GROUP, split.GROUP)
    codes = weight.to(torch.int64).reshape(weight.shape[0], -1, split.GROUP)
    dots = (rows[:, None] * codes[None]).sum(dim=-1)
    terms = dots.double() * scales.reshape(1, weight.shape[0], -1).double()
    terms *= step.view(-1, 1, 1).double()
    return (terms.sum(dim=-1).unsqueeze(0), terms.abs().sum(dim=-1).unsqueeze(0))


def metric(torch, left, right):
    error = left.double() - right.double()
    return {"max": float(error.abs().max()), "rms": float(error.square().mean().sqrt()),
            "row_max": error.abs().amax(dim=-1)[0].tolist()}


def same_row_controls(torch, x, run, base):
    shuffled = [4, 3, 2, 1, 0]
    perm = run(x[:, shuffled].contiguous())
    repeated = run(x[:, :1].expand_as(x).contiguous())
    perturbed = x.clone()
    perturbed[:, 0] *= -64
    neighbor = run(perturbed)
    zero = run(torch.zeros_like(x))
    return {key: {
        "permutation_max": metric(torch, perm[i], base[i][:, shuffled])["max"],
        "duplicate_row_max": metric(torch, repeated[i], base[i][:, :1].expand_as(base[i]))["max"],
        "untouched_rows_max": metric(torch, neighbor[i][:, 1:], base[i][:, 1:])["max"],
        "zero_max": float(zero[i].abs().max()),
        "zero_nonzero": int(torch.count_nonzero(zero[i])),
    } for i, key in enumerate(NAMES)}


def compare_attention(torch, config, norms, variants, directory):
    from executorch.examples.models.llama.model_args import ModelArgs
    from executorch.examples.models.llama.rope import Rope
    from executorch.exir import to_edge
    from executorch.runtime import Runtime

    params = ModelArgs(**config, max_seq_len=16, max_context_len=16, max_batch_size=1,
                       use_kv_cache=False, enable_dynamic_shape=False)
    fp.require(params.use_hf_rope and params.use_qk_norm and params.qk_norm_before_rope
               and not params.rms_norm_add_unit_offset and params.scale_query_by == 1.0,
               "unsupported_qkv_attention_shape")
    rope = Rope(params)
    length = split.TOKEN_COUNT
    freqs = rope.get_freqs(None, length)
    mask = torch.ones(length, length, dtype=torch.bool).tril()

    def prepare(outputs):
        q, k, v = (t.reshape(1, length, -1, params.head_dim) for t in outputs)
        q, k = tuple(t * torch.rsqrt(t.square().mean(-1, keepdim=True) + params.norm_eps) * w.float()
                     for t, w in zip((q, k), norms, strict=True))
        q, k = rope(q, k, *freqs)
        return (q.transpose(1, 2).contiguous(),
                k.transpose(1, 2).repeat_interleave(2, dim=1).contiguous(),
                v.transpose(1, 2).repeat_interleave(2, dim=1).contiguous())

    class Core(torch.nn.Module):
        def forward(self, q, k, v, mask):
            return torch.nn.functional.scaled_dot_product_attention(q, k, v, attn_mask=mask, dropout_p=0.0)

    args = {name: prepare(qkv) for name, qkv in variants.items()}
    for i, key in enumerate(NAMES):
        args[key + "_only"] = tuple(args["runtime"][j] if i == j else args["torchao"][j] for j in range(3))
    model = Core().eval()
    edge = to_edge(torch.export.export(model, (*args["torchao"], mask), strict=True)).to_executorch()
    plan, = edge._emitter_output.program.execution_plan
    fp.require(not plan.delegates, "unexpected_sdpa_delegate")
    path = directory / "qwen-first-sdpa.pte"
    with path.open("xb") as file:
        edge.write_to_file(file)
    runtime = Runtime.get().load_program(path)
    method = runtime.load_method("forward")

    def runtime_attn(qkv):
        y, = method.execute([*qkv, mask])
        fp.require(y.shape == qkv[0].shape and y.dtype == torch.float32 and torch.isfinite(y).all().item(),
                   "invalid_portable_attention_result")
        return y.clone()

    def explicit(qkv):
        q, k, v = (t.double() for t in qkv)
        scores = q @ k.transpose(-2, -1) / (params.head_dim ** 0.5)
        p = scores.masked_fill(~mask, -torch.inf).softmax(dim=-1)
        fp.require(int(torch.count_nonzero(p.masked_select(~mask))) == 0
                   and float((p.sum(-1) - 1).abs().max()) < 2e-15, "invalid_oracle_mask")
        return scores, p, p @ v

    def error(left, right):
        positions = (left.double() - right.double()).abs().amax(dim=(0, 1, 3)).tolist()
        return {"max": max(positions), "row_max": positions}

    ref_scores, ref_p, ref_y = explicit(args["torchao"])
    results = {"portable_operators": [f"{op.name}.{op.overload}" for op in plan.operators]}
    for name, qkv in args.items():
        scores, p, y = explicit(qkv)
        eager = model(*qkv, mask)
        deployed = runtime_attn(qkv)
        results[name] = {
            "portable_vs_eager_same_qkv": error(deployed, eager),
            "eager_vs_fp64_same_qkv": error(eager, y),
            "portable_vs_fp64_same_qkv": error(deployed, y),
            "portable_t0_vs_v0": float((deployed[:, :, 0] - qkv[2][:, :, 0]).abs().max()),
            "allowed_score_max_vs_torchao_qkv": float((scores - ref_scores).masked_select(mask).abs().max()),
            "attention_probability_tv_max_vs_torchao_qkv": float(((p - ref_p).abs().sum(-1) / 2).max()),
            "fp64_output_vs_torchao_qkv": error(y, ref_y),
        }
    q, k, v = args["torchao"]
    changed = (q, k.clone(), v.clone())
    changed[1][:, :, -1] *= -64
    changed[2][:, :, -1] *= -64
    base = runtime_attn(args["torchao"])
    counter = runtime_attn(changed)
    results["future_perturbation"] = {"earlier_positions_max": error(counter[:, :, :-1], base[:, :, :-1])["max"],
                                      "changed_position_max": error(counter[:, :, -1:], base[:, :, -1:])["max"]}
    return results


def measure(args, report):
    config = fp.preflight(args.model_dir, args.params, report)
    torch = split.guarded()
    from executorch.runtime import Runtime

    x, weights, norms = read_fixture(torch, config, args.model_dir)
    full = scale.read_artifact(args.artifact_dir, scale.frozen_receipt())
    with torch.no_grad(), tempfile.TemporaryDirectory(prefix="qwen-real-first-qkv-") as directory:
        directory = Path(directory)
        split.phase(report, "quantize_first_qkv")
        graph = project(torch, weights, x)
        quant, expected = quantized_weights(torch, graph)
        fp.require(len(expected) == len(NAMES) and expected <= full, "qkv_not_in_full_packed_inventory")
        source_model = graph.module()
        unaligned = source_model(x)
        split.phase(report, "lower_first_qkv")
        emit(graph, directory)
        pte = split.artifact_digest(directory / split.GRAPH)
        actual = scale.read_artifact(directory, {"pte": pte}, delegate_count=len(NAMES))
        fp.require(actual == expected, "different_first_qkv_packed_bytes")
        report.update(pte=pte, matching_qkv_pairs=len(actual), input_shape=list(x.shape))
        for _, full_scale, rounded in quant.values():
            full_scale.copy_(rounded)
        aligned = source_model(x)
        runtime_program = Runtime.get().load_program(directory / split.GRAPH)
        method = runtime_program.load_method("forward")

        def run(rows):
            results = tuple(out.clone() for out in method.execute([rows]))
            fp.require([tuple(t.shape) for t in results] == [tuple(t.shape) for t in aligned]
                       and all(t.dtype == torch.float32 and torch.isfinite(t).all().item() for t in results),
                       "invalid_runtime_qkv_output")
            return results

        split.phase(report, "same_row_and_oracle")
        observed = run(x)
        counters = same_row_controls(torch, x, run, observed)
        fp.require(all(torch.equal(a, b) for a, b in zip(observed, run(x), strict=True)),
                   "baseline_runtime_qkv_not_reproducible")
        ao = torchao_codes(torch, x)
        qd = qd8_model(torch, x)
        report["source_qd8_hypothesis"] = {
            "code_mismatches_per_row": (ao[0] != qd[0]).sum(dim=-1)[0].tolist(),
            "zero_point_equal_rows": int((ao[2] == qd[2]).sum()),
            "step_max_abs": float((ao[1] - qd[1]).abs().max()),
        }
        report["projections"] = {}
        for i, key in enumerate(NAMES):
            w, _, s = quant[key]
            oracle_ao, _ = grouped_oracle(torch, ao, w, s)
            oracle_qd, magnitude = grouped_oracle(torch, qd, w, s)
            # Diagnostic rounding envelope, not an operator conformance waiver.
            tolerance = 32 * torch.finfo(torch.float32).eps * magnitude + 1e-7
            report["projections"][key] = {
                "runtime_vs_unaligned": metric(torch, observed[i], unaligned[i]),
                "runtime_vs_aligned": metric(torch, observed[i], aligned[i]),
                "torchao_vs_own_integer_oracle": metric(torch, aligned[i], oracle_ao),
                "runtime_vs_source_qd8_oracle": metric(torch, observed[i], oracle_qd),
                "oracle_entries_outside_rounding_diagnostic": int(
                    ((observed[i] - oracle_qd).abs() > tolerance).sum()),
                **counters[key],
            }
        split.phase(report, "same_qkv_causal_attention")
        report["attention"] = compare_attention(
            torch, config, norms, {"torchao": aligned, "runtime": observed}, directory)
    report.update(status="observed", phase="complete")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("model-dir", "params", "artifact-dir", "receipt"):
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
