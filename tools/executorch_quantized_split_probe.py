"""Check an 8da4w XNNPACK fixed branch plus one FP32 PTD on the pinned Linux host."""

import argparse
from importlib.resources import files
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.executorch_split_host_probe import (
    REVISION, SIDE_NAME, ProbeError, check_runtime, checked_bytes, fingerprint,
)

WIDTH = 256
GROUP = 128
OUTPUTS = 4
ROWS = 3
ADAPTERS = {"a": (0, 0, 0, 0), "b": (1, -4, 2, -1)}
DELTA_ATOL = 1e-6
REFERENCE_ATOL = 5e-3


def input_tensor(torch):
    # Two synthetic off-grid rows and a zero-input exact control, no random input.
    x = ((torch.arange((ROWS - 1) * WIDTH) % 37 - 18).reshape(ROWS - 1, WIDTH) / 21).float()
    return torch.cat((torch.zeros((1, WIDTH), dtype=torch.float32), x))


def verify_metadata(decoded, internal, *, rows=ROWS, width=WIDTH, outputs=OUTPUTS):
    def fail():
        raise ProbeError("unexpected_packed_xnnpack_graph")

    try:
        convert, linear = decoded["xnodes"]
        if [convert["xnode_union_type"], linear["xnode_union_type"]] != ["XNNConvert", "XNNFullyConnected"]:
            fail()
        edges = linear["xnode_union"]
        vals = [v["xvalue_union"] for v in decoded["xvalues"]]
        values = {v.get("tensor_value", v)["id_out"]: v for v in vals}
        activation, weights = (values[edges[k]] for k in ("input1_id", "filter_id"))
        a, w = activation["tensor_value"], weights["tensor_value"]
        wp = weights["quant_params"]
        if (convert["xnode_union"]["output_id"] != edges["input1_id"]
                or activation["quant_params_type"] != "PerTokenDynamicQuant"
                or a["datatype"] != "xnn_datatype_qdint8" or a["dims"] != [rows, width]
                or weights["quant_params_type"] != "PerChannelGroupQuant"
                or w["datatype"] != "xnn_datatype_qbint4" or w["dims"] != [outputs, width]
                or wp["channel_dim"] != 0 or wp["group_size"] != GROUP
                or wp["num_scales"] != outputs * width // GROUP):
            fail()
        constants = decoded["constant_data"]
        weight, scales = constants[w["constant_buffer_idx"]], constants[wp["scale_buffer_idx"]]
        keys = [weight["named_key"], scales["named_key"]]
        if (weight["size"] != outputs * width // 2 or scales["size"] != wp["num_scales"] * 2
                or len(set(keys)) != 2 or not all(k and k in internal for k in keys)):
            fail()
        return dict(activation=a["datatype"], packed_weight=w["datatype"],
                    group_size=wp["group_size"], scale_count=wp["num_scales"],
                    packed_weight_bytes=weight["size"], scale_bytes=scales["size"],
                    delegate_tensor_keys_inside_pte=True, scale_key=keys[1])
    except (KeyError, IndexError, TypeError, ValueError):
        fail()


def delegate_receipt(lowered, **dimensions):
    import executorch.backends.xnnpack.serialization as schemas
    from executorch.backends.xnnpack.serialization.xnnpack_graph_serialize import XNNHeader
    from executorch.exir._serialize._flatbuffer import _get_flatc_path

    graph = lowered.exported_program().graph_module
    calls = [node for node in graph.graph.nodes
             if node.op == "call_function" and str(node.target) == "executorch_call_delegate"]
    if len(calls) != 1 or calls[0].args[0].op != "get_attr":
        raise ProbeError("unexpected_delegate_count")
    delegate = getattr(graph, calls[0].args[0].target)
    data = delegate.processed_bytes
    header = XNNHeader.from_bytes(data[:XNNHeader.EXPECTED_LENGTH])
    start, size = header.flatbuffer_offset, header.flatbuffer_size
    if not (0 < start < start + size <= len(data)) or delegate.named_data_store_output is None:
        raise ProbeError("unexpected_delegate_artifacts")
    store = delegate.named_data_store_output
    if store.external_data:
        raise ProbeError("delegate_data_escaped_pte")
    with tempfile.TemporaryDirectory(prefix="p2p-xnn-meta-") as directory:
        path = Path(directory) / "delegate.bin"
        path.write_bytes(data[start:start + size])
        subprocess.run([_get_flatc_path(), "-t", "--strict-json", "--defaults-json", "-o",
                        directory, str(files(schemas) / "schema.fbs"), "--", str(path)],
                       capture_output=True, timeout=30, check=True)
        metadata = verify_metadata(json.loads(path.with_suffix(".json").read_bytes()), store.pte_data, **dimensions)
        scale_key = metadata.pop("scale_key")
        stored_scales = bytes(store.buffers[store.pte_data[scale_key].buffer_index])
        if len(stored_scales) != metadata["scale_bytes"]:
            raise ProbeError("unexpected_packed_scale_length")
        return metadata, stored_scales


def lower_fixed_linear(torch, model, x, *, outputs=OUTPUTS):
    """Check and lower exactly one fixed 8da4w linear branch."""
    from executorch.backends.xnnpack.partition.config.gemm_configs import LinearConfig
    from executorch.backends.xnnpack.partition.config.xnnpack_config import ConfigPrecisionType
    from executorch.backends.xnnpack.partition.xnnpack_partitioner import XnnpackDynamicallyQuantizedPartitioner
    from executorch.exir import to_edge_transform_and_lower
    from torchao.quantization import Int8DynamicActivationIntxWeightConfig, quantize_
    from torchao.quantization.granularity import PerGroup
    from torchao.utils import unwrap_tensor_subclass

    fp = model(x).detach()
    quantize_(model, Int8DynamicActivationIntxWeightConfig(
        weight_dtype=torch.int4, weight_granularity=PerGroup(GROUP), intx_choose_qparams_algorithm="hqq_scale_only"),
        filter_fn=lambda mod, name: name == "fixed" and isinstance(mod, torch.nn.Linear))
    unwrap_tensor_subclass(model)
    graph = torch.export.export(model, (x,), strict=True)
    calls = [n for n in graph.graph.nodes if n.op == "call_function"]
    names = [str(n.target) for n in calls]
    dequant_ranges = sorted(tuple(n.args[-2:]) for n in calls
                            if str(n.target) == "torchao.dequantize_affine.default")
    if (names.count("torchao.choose_qparams_affine.default") != 1 or
            names.count("torchao.quantize_affine.default") != 1 or dequant_ranges != [(-128, 127), (-8, 7)]):
        raise ProbeError("unexpected_quantized_reference_graph")
    ref = graph.module()(x).detach()
    weight_dequant, = [n for n in calls if str(n.target) == "torchao.dequantize_affine.default"
                      and tuple(n.args[-2:]) == (-8, 7)]
    scale_key = graph.graph_signature.inputs_to_parameters[weight_dequant.args[2].name]
    scales = graph.state_dict[scale_key]
    original_scales = scales.detach().clone()
    rounded_scales = scales.to(torch.bfloat16)
    if (scales.dtype != torch.float32 or not torch.isfinite(rounded_scales).all().item()
            or not torch.all(rounded_scales > 0).item()):
        raise ProbeError("unexpected_eager_quantization_scales")
    with torch.no_grad():
        try:
            scales.copy_(rounded_scales)
            bf16_ref = graph.module()(x).detach()
        finally:
            scales.copy_(original_scales)
    class FixedQuantizedLinear(LinearConfig):
        def check_constraints(self, node, ep):
            # The pinned generic LinearConfig accepts FP32 linears even with the
            # dynamic precision selector. Admit only this fixture's packed base.
            if self._detect_precision(node) != ConfigPrecisionType.DYNAMIC_QUANT:
                return False
            weight = node.args[1].args[0]
            return weight.name.startswith("p_fixed_") and super().check_constraints(node, ep)

    lowered = to_edge_transform_and_lower(graph, partitioner=[
        XnnpackDynamicallyQuantizedPartitioner(configs=[FixedQuantizedLinear], per_op_mode=True)])
    metadata, stored_scales = delegate_receipt(lowered, rows=x.shape[0], width=x.shape[1], outputs=outputs)
    if rounded_scales.contiguous().view(torch.uint16).numpy().tobytes() != stored_scales:
        raise ProbeError("eager_rounded_scales_differ_from_packed_scale_bytes")
    metadata.update(bf16_scales_match_delegate_bytes=True)
    return lowered, fp, ref, bf16_ref, metadata


def emit(torch, directory, adapter):
    from executorch.exir import ExecutorchBackendConfig
    from executorch.exir.schema import DelegateCall, KernelCall

    class Toy(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.fixed = torch.nn.Linear(WIDTH, OUTPUTS, bias=False, dtype=torch.float32)
            weights = ((torch.arange(OUTPUTS * WIDTH) % 19 - 9).reshape(OUTPUTS, WIDTH) / 17).float()
            self.fixed.weight = torch.nn.Parameter(weights, requires_grad=False)
            self.register_buffer("adapter", torch.tensor(adapter, dtype=torch.float32))

        def forward(self, x):
            return self.fixed(x) + self.adapter

    model = Toy().eval()
    x = input_tensor(torch)
    lowered, fp, ref, bf16_ref, metadata = lower_fixed_linear(torch, model, x)
    program = lowered.to_executorch(config=ExecutorchBackendConfig(
        external_constants=lambda node: "adapter" if node.name == "b_adapter" else None))
    if program._emitter_output.external_constant_map != {"adapter": {"adapter": 0}}:
        raise ProbeError("unexpected_external_constant_map")
    p, = program.executorch_program.execution_plan
    instructions = [i.instr_args for chain in p.chains for i in chain.instructions]
    if ([delegate.id for delegate in p.delegates] != ["XnnpackBackend"]
            or [(op.name, op.overload) for op in p.operators] != [("aten::add", "out")]
            or [type(i) for i in instructions] != [DelegateCall, KernelCall]):
        raise ProbeError("unexpected_serialized_plan")
    directory.mkdir()
    with (directory / "toy.pte").open("xb") as destination:
        program.write_to_file(destination)
    program.write_tensor_data_to_file(directory)
    if {p.name for p in directory.iterdir()} != {"toy.pte", SIDE_NAME}:
        raise ProbeError("unexpected_split_files")
    return fp, ref, bf16_ref, metadata


def worker(spec):
    pte = checked_bytes(Path(spec["pte"]), spec["expected_pte"])
    ptd = checked_bytes(Path(spec["ptd"]), spec["expected_ptd"])
    check_runtime()
    import torch
    from executorch.runtime import Runtime

    torch.set_num_threads(1)
    with tempfile.TemporaryDirectory(prefix="p2p-xnn-sidecar-") as directory:
        path = Path(directory) / SIDE_NAME
        path.write_bytes(ptd)
        path.chmod(0o400)
        method = Runtime.get().load_program(pte, data_path=path).load_method("forward")
        if method is None:
            raise ProbeError("missing_forward")
        result, = method.execute([input_tensor(torch)])
        if result.dtype != torch.float32 or tuple(result.shape) != (ROWS, OUTPUTS):
            raise ProbeError("unexpected_runtime_output_shape")
        return result.tolist()


def fresh(torch, graph, side, expected_graph, expected_side):
    spec = dict(pte=str(graph), ptd=str(side), expected_pte=expected_graph, expected_ptd=expected_side)
    result = subprocess.run([sys.executable, "-I", "-B", str(Path(__file__).resolve()), "--probe-worker"],
                            input=json.dumps(spec), capture_output=True, text=True, timeout=60, check=True)
    vals = json.loads(result.stdout)
    out = torch.tensor(vals, dtype=torch.float32)
    if tuple(out.shape) != (ROWS, OUTPUTS) or not torch.isfinite(out).all().item():
        raise ProbeError("invalid_runtime_output")
    return out


def measure(report):
    check_runtime()
    import torch

    torch.set_num_threads(1)
    with tempfile.TemporaryDirectory(prefix="p2p-xnn-split-") as td:
        home = Path(td)
        emitted = {}
        report["phase"] = "emit"
        for arm, adapter in ADAPTERS.items():
            emitted[arm] = emit(torch, home / arm, adapter)
        fp, ref, bf16_ref, metadata = emitted["a"]
        if emitted["b"][3] != metadata:
            raise ProbeError("inconsistent_delegate_structure")
        pte = home / "a/toy.pte"
        side = {arm: home / arm / SIDE_NAME for arm in ADAPTERS}
        expected = fingerprint(pte.read_bytes())
        manifests = {arm: fingerprint(path.read_bytes()) for arm, path in side.items()}
        if (expected != fingerprint((home / "b/toy.pte").read_bytes()) or
                manifests["a"] == manifests["b"]):
            raise ProbeError("expected_shared_pte_distinct_ptd")
        report.update(phase="runtime", pte=expected, ptd=manifests, delegate=metadata,
                      external_tensor="adapter", portable_kernel="aten::add.out")
        a, b, reopen = (fresh(torch, pte, side[arm], expected, manifests[arm]) for arm in ("a", "b", "a"))
        checked_bytes(pte, expected)
        if not torch.equal(a.view(torch.int32), reopen.view(torch.int32)):
            raise ProbeError("fresh_rollback_output_changed")
        delta = (b-a-torch.tensor(ADAPTERS["b"], dtype=torch.float32)).abs().max().item()
        reference = (a - ref).abs().amax(dim=1).tolist()
        conversion = (fp - ref).abs().amax(dim=1).tolist()
        aligned = (a - bf16_ref).abs().amax(dim=1).tolist()
        scale_only = (ref - bf16_ref).abs().amax(dim=1).tolist()
        if not all(math.isfinite(x) for x in [delta, *reference, *conversion, *aligned, *scale_only]) or delta > DELTA_ATOL:
            raise ProbeError("adapter_delta_error")
        report.update(status="observed", phase="complete", fresh_runtime_sequence=["a","b","a"],
                      rollback_bit_exact=True, adapter_delta_max_abs=delta, adapter_delta_atol=DELTA_ATOL,
                      lowered_vs_torchao_max_abs_by_row=reference, torchao_vs_fp32_max_abs_by_row=conversion,
                      lowered_vs_torchao_absolute_atol=REFERENCE_ATOL,
                      lowered_vs_torchao_reference_gate_met=max(reference) <= REFERENCE_ATOL,
                      lowered_vs_bf16_scale_reference_max_abs_by_row=aligned,
                      bf16_scale_rounding_effect_on_reference_max_abs_by_row=scale_only)


def main():
    if len(sys.argv) == 2 and sys.argv[1] == "--probe-worker":
        print(json.dumps(worker(json.load(sys.stdin)), allow_nan=False))
        return 0
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args()
    report = dict(schema_version=1, status="failed", phase="preconditions", source_revision=REVISION,
                  synthetic_only=True, qwen_loaded=False, android_exercised=False)
    with args.receipt.open("x", encoding="utf-8") as destination:
        try:
            measure(report)
        except ProbeError as exc:
            report["error"] = str(exc)
        except Exception as exc:
            report["error_type"] = type(exc).__name__
        finally:
            json.dump(report, destination, indent=2, allow_nan=False)
            destination.write("\n")
    return 0 if report["status"] == "observed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
