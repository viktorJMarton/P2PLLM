"""Audit packed XNNPACK bytes and isolate BF16 weight-scale rounding on Linux."""

import argparse
from collections import Counter
import hashlib
from importlib.resources import files
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import executorch_split_host_probe as host
from tools import qwen_full_graph_preflight as fp, qwen_full_split_block_probe as split
from tools import qwen_projection_split_probe as projection

RUN = "goal-qwen-full-block-scale-control-20261206"
LOCK = ROOT / "work/WORK-0006-private-shared-learning/qwen-full-block-split-20261206.json"
LIMIT_METADATA = 4 << 20


def digest(data):
    return hashlib.sha256(data).hexdigest()


def frozen_receipt():
    receipt = json.loads(LOCK.read_bytes())
    fp.require(receipt["status"] == "observed" and receipt["prefix_length"] == split.TOKEN_COUNT,
               "expected_verified_full_block_fixture")
    return receipt


def read_artifact(artifact_dir, previous, *, delegate_count=len(split.BASE_NAMES), ordered=False,
                  executed=False, token_count=split.TOKEN_COUNT):
    from executorch.exir._serialize._flatbuffer_program import _flatbuffer_to_program
    from executorch.exir._serialize._program import _get_extended_header
    from executorch.exir.schema import DataLocation, DelegateCall
    from executorch.backends.xnnpack.serialization.xnnpack_graph_serialize import XNNHeader
    import executorch.backends.xnnpack.serialization as schemas
    from executorch.exir._serialize._flatbuffer import _get_flatc_path

    path = artifact_dir / split.GRAPH
    fp.require(split.artifact_digest(path) == previous["pte"], "unverified_packed_pte")
    with path.open("rb") as binary, tempfile.TemporaryDirectory(prefix="qwen-delegate-schemas-") as directory:
        ext = _get_extended_header(binary.read(64))
        fp.require(ext is not None and 0 < ext.program_size <= LIMIT_METADATA
                   and ext.program_size <= ext.segment_base_offset
                   and ext.segment_base_offset + ext.segment_data_size == previous["pte"]["size"],
                   "unexpected_full_pte_segments")
        binary.seek(0)
        program = _flatbuffer_to_program(binary.read(ext.program_size))
        plan, = program.execution_plan
        named = {entry.key: entry.segment_index for entry in program.named_data}
        fp.require(len(named) == len(program.named_data), "duplicate_segment_name")

        def segment(index, limit):
            fp.require(type(index) is int and 0 <= index < len(program.segments), "invalid_segment_index")
            entry = program.segments[index]
            fp.require(0 < entry.size <= limit and 0 <= entry.offset
                       and entry.offset + entry.size <= ext.segment_data_size,
                       "invalid_segment_bounds")
            binary.seek(ext.segment_base_offset + entry.offset)
            raw = binary.read(entry.size)
            fp.require(len(raw) == entry.size, "short_segment")
            return raw

        inputs = []
        for i, delegate in enumerate(plan.delegates):
            fp.require(delegate.id == "XnnpackBackend" and delegate.processed.location == DataLocation.SEGMENT,
                       "unexpected_delegate_layout")
            raw = segment(delegate.processed.index, LIMIT_METADATA)
            info = XNNHeader.from_bytes(raw[:XNNHeader.EXPECTED_LENGTH])
            start, end = info.flatbuffer_offset, info.flatbuffer_offset + info.flatbuffer_size
            fp.require(0 < start < end <= len(raw), "invalid_delegate_metadata")
            input_path = Path(directory) / f"delegate{i:03d}.bin"
            input_path.write_bytes(raw[start:end])
            inputs.append(input_path)
        fp.require(len(inputs) == delegate_count, "unexpected_delegate_count")
        subprocess.run([_get_flatc_path(), "-t", "--strict-json", "--defaults-json", "-o", directory,
                        str(files(schemas) / "schema.fbs"), "--", *map(str, inputs)],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60, check=True)
        inventory = []
        for input_path in inputs:
            decoded = json.loads(input_path.with_suffix(".json").read_bytes())
            convert, linear = decoded["xnodes"]
            fp.require([convert["xnode_union_type"], linear["xnode_union_type"]] ==
                       ["XNNConvert", "XNNFullyConnected"], "unexpected_delegate_nodes")
            node = linear["xnode_union"]
            values = [v["xvalue_union"] for v in decoded["xvalues"]]
            by_id = {v.get("tensor_value", v)["id_out"]: v for v in values}
            x, w = (by_id[node[name]] for name in ("input1_id", "filter_id"))
            dims = w["tensor_value"]["dims"]
            n, k = dims
            q = w["quant_params"]
            input_dims = x["tensor_value"]["dims"]
            fp.require(convert["xnode_union"]["output_id"] == node["input1_id"]
                       and input_dims[-1] == k and math.prod(input_dims[:-1]) == token_count
                       and x["quant_params_type"] == "PerTokenDynamicQuant"
                       and x["tensor_value"]["datatype"] == "xnn_datatype_qdint8"
                       and w["quant_params_type"] == "PerChannelGroupQuant"
                       and w["tensor_value"]["datatype"] == "xnn_datatype_qbint4"
                       and q["group_size"] == split.GROUP and q["channel_dim"] == 0
                       and q["num_scales"] == n * k // split.GROUP, "unexpected_quantized_layout")

            def payload(index, size, prefix):
                entry = decoded["constant_data"][index]
                key = entry["named_key"]
                data = segment(named[key], size)
                fp.require(entry["size"] == len(data) == size and key == prefix + digest(data),
                           "named_data_bytes_do_not_match")
                return digest(data)

            scale_hash = payload(q["scale_buffer_idx"], n * k // split.GROUP * 2, "scale_")
            weight_hash = payload(w["tensor_value"]["constant_buffer_idx"], n * k // 2, "")
            inventory.append((n, k, scale_hash, weight_hash))
        if executed:
            calls = [i.instr_args.delegate_index for chain in plan.chains for i in chain.instructions
                     if type(i.instr_args) is DelegateCall]
            fp.require(sorted(calls) == list(range(delegate_count)), "unexpected_packed_call_sequence")
            return tuple(inventory[i] for i in calls)
        return tuple(inventory) if ordered else Counter(inventory)


def capture(torch, config, model_dir, report):
    from torchao.quantization import Int8DynamicActivationIntxWeightConfig, quantize_
    from torchao.quantization.granularity import PerGroup
    from torchao.utils import unwrap_tensor_subclass

    split.phase(report, "reference_checkpoint")
    model = fp.build(torch, config, fp.strict_model_weights(torch, model_dir, report), False)
    tokens = torch.tensor([fp.PREFIXES[0]], dtype=torch.long)
    arms = projection.b_values(torch)
    fp.install_synthetic_adapter(torch, model, arms["a"])
    selected = set()

    def select(module, name):
        if name in split.BASE_NAMES and isinstance(module, torch.nn.Linear):
            selected.add(name)
            return True
        return False

    split.phase(report, "reference_quantize")
    quantize_(model, Int8DynamicActivationIntxWeightConfig(weight_dtype=torch.int4,
              weight_granularity=PerGroup(split.GROUP), intx_choose_qparams_algorithm="hqq_scale_only"),
              filter_fn=select)
    fp.require(selected == split.BASE_NAMES, "missing_reference_quantized_linears")
    unwrap_tensor_subclass(model)
    split.phase(report, "reference_capture")
    return torch.export.export(model, (tokens,), strict=True), tokens, arms


def reference_inventory(torch, graph, *, with_keys=False):
    keys = set()
    scales = {}
    manifest = Counter()
    keyed = {}
    for node in graph.graph.nodes:
        if str(node.target) != "torchao.dequantize_affine.default" or tuple(node.args[-2:]) != (-8, 7):
            continue
        weight_key, scale_key = (split.node_key(graph, node.args[i].name) for i in (0, 2))
        fp.require(weight_key in split.PACKED_KEYS and weight_key not in keys
                   and scale_key not in scales, "unexpected_reference_weight_provenance")
        matrix, scale = (graph.state_dict[key] for key in (weight_key, scale_key))
        zero_arg = node.args[3]
        zero = None if zero_arg is None else graph.state_dict[split.node_key(graph, zero_arg.name)]
        fp.require(tuple(node.args[1]) == (1, split.GROUP)
                   and (zero is None or torch.count_nonzero(zero).item() == 0),
                   "unexpected_reference_weight_group_or_zero_point")
        n, k = matrix.shape
        fp.require(matrix.min().item() >= -8 and matrix.max().item() <= 7
                   and matrix.dtype == torch.int8 and scale.dtype == torch.float32 and scale.is_contiguous()
                   and scale.numel() == n * k // split.GROUP and torch.isfinite(scale).all().item()
                   and (scale > 0).all().item(), "unexpected_reference_codes_or_scales")
        # Offset signed codes by eight and put consecutive pairs in low/high nibbles.
        codes = matrix.contiguous().view(-1).to(torch.uint8) + 8
        packed = codes[::2] | (codes[1::2] << 4)
        rounded = scale.to(torch.bfloat16)
        fp.require(rounded.is_contiguous() and rounded.storage_offset() == 0
                   and rounded.numel() * rounded.element_size() == rounded.untyped_storage().nbytes()
                   and torch.isfinite(rounded).all().item() and (rounded > 0).all().item(),
                   "rounded_scale_storage_not_canonical")
        payload = rounded.view(torch.uint16).numpy().tobytes()
        item = (n, k, digest(payload), digest(packed.numpy().tobytes()))
        manifest[item] += 1
        keyed[weight_key] = item
        keys.add(weight_key)
        scales[scale_key] = scale
    fp.require(keys == split.PACKED_KEYS, "missing_reference_weight_provenance")
    return (manifest, scales, keyed) if with_keys else (manifest, scales)


def metric(torch, actual, expect):
    error = (actual - expect).double()
    result = {"max_abs": float(error.abs().max()), "rms": float(error.square().mean().sqrt()),
              "per_position_max_abs": [float(x) for x in error.abs().amax(dim=-1)[0]]}
    candidates = expect.topk(2, dim=-1).values
    agrees = actual.argmax(dim=-1) == expect.argmax(dim=-1)
    result["top1_equal_positions"] = int(agrees.sum())
    robust = candidates[..., 0] - candidates[..., 1] > 2 * error.abs().amax(dim=-1)
    result["positions_with_margin_above_twice_error"] = int(robust.sum())
    return result


def compare(torch, actual, expect):
    values = {arm: metric(torch, actual[arm], expect[arm]) for arm in ("a", "b")}
    values["delta"] = metric(torch, actual["b"] - actual["a"], expect["b"] - expect["a"])
    # Margins on a perturbation are not token predictions.
    del values["delta"]["top1_equal_positions"], values["delta"]["positions_with_margin_above_twice_error"]
    return values


def run_runtime(artifact_dir, previous):
    out = {}
    for arm in ("a", "b"):
        spec = dict(arm=arm, pte=previous["pte"], ptd=previous["ptd"])
        result = split.launch("--worker", [artifact_dir], json.dumps(spec).encode(), limit=65)
        fp.require(result.returncode == 0 and digest(result.stdout) == previous[f"{arm}_sha256"],
                   "runtime_does_not_reproduce_pin")
        out[arm] = result.stdout
    return out


def measure(args, report):
    # Positive proof uses only digest-bound local lab files, never peer inputs.
    config = fp.preflight(args.model_dir, args.params, report)
    previous = frozen_receipt()
    split.phase(report, "packed_program_audit")
    artifact = read_artifact(args.artifact_dir, previous)
    report.update(delegate_layout_count=sum(artifact.values()),
                  verified_int4_bytes=sum(n * k * count // 2 for (n, k, _, _), count in artifact.items()),
                  verified_bf16_scalars=sum(n * k * count // split.GROUP
                                            for (n, k, _, _), count in artifact.items()),
                  packed_paired_multiset_sha256=digest(json.dumps(sorted(artifact.items()),
                                                               separators=(",", ":")).encode()))
    split.phase(report, "runtime_replay")
    actual_bytes = run_runtime(args.artifact_dir, previous)
    torch = split.guarded()
    actual = {arm: torch.frombuffer(bytearray(raw), dtype=torch.float32).reshape(1, split.TOKEN_COUNT, 151936)
              for arm, raw in actual_bytes.items()}
    split.phase(report, "independent_reference")
    with torch.no_grad():
        graph, tokens, arms = capture(torch, config, args.model_dir, report)
        split.phase(report, "reference_inventory")
        expected, scales = reference_inventory(torch, graph)
        report.update(paired_payload_multiset_match=artifact == expected,
                      reference_scale_count=len(scales), packed_multiset_rows=sum(expected.values()))
        fp.require(artifact == expected, "packed_code_or_scale_bytes_mismatch")
        module = graph.module()
        b = module.get_buffer(split.B_KEY)

        def evaluate():
            output = {}
            for arm in ("a", "b"):
                b.copy_(arms[arm])
                output[arm] = fp.fixed_logits(torch, module(tokens), split.TOKEN_COUNT)
            return output

        split.phase(report, "reference_evaluation")
        unrounded = evaluate()
        for key, tensor in scales.items():
            dest = module.get_parameter(key) if key in graph.graph_signature.parameters else module.get_buffer(key)
            fp.require(dest.data_ptr() == tensor.data_ptr(), "reference_scales_not_bound_to_execution")
            dest.copy_(tensor.to(torch.bfloat16))
        aligned = evaluate()
        report["runtime_vs_unrounded"] = compare(torch, actual, unrounded)
        for arm in ("a", "b", "delta"):
            fp.require(report["runtime_vs_unrounded"][arm]["max_abs"] ==
                       previous["torchao_graph_diagnostic"][f"{arm}_max_abs"], "previous_float_scale_baseline_drift")
        report.update(runtime_vs_aligned=compare(torch, actual, aligned),
                      aligned_vs_unrounded=compare(torch, aligned, unrounded))
        for arm in ("a", "b", "delta"):
            before = report["runtime_vs_unrounded"][arm]["rms"]
            after = report["runtime_vs_aligned"][arm]["rms"]
            fp.require(before > 0, "missing_reference_error")
            report.setdefault("rms_reduction_fraction", {})[arm] = (before - after) / before
    report.update(phase="complete", status="observed", prefix_length=split.TOKEN_COUNT,
                  pte_sha256=previous["pte"]["sha256"], runtime_output_reproduced=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", required=True, type=Path)
    parser.add_argument("--params", required=True, type=Path)
    parser.add_argument("--artifact-dir", required=True, type=Path)
    parser.add_argument("--receipt", required=True, type=Path)
    args = parser.parse_args()
    report = {"run_id": RUN, "status": "failed", "phase": "validation"}
    try:
        measure(args, report)
    except Exception as error:
        report["reason"] = error.args[0] if type(error) is host.ProbeError else type(error).__name__
        import traceback
        report["probe_location"] = [f"line_{frame.lineno}" for frame in traceback.extract_tb(error.__traceback__)
                                    if Path(frame.filename).name == Path(__file__).name]
    args.receipt.write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    return int(report["status"] != "observed")


if __name__ == "__main__":
    raise SystemExit(main())
