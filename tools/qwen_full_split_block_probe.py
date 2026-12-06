"""One fixed-length Linux Qwen artifact with packed block matrices and external B."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import executorch_split_host_probe as host, export_qwen as guard
from tools import qwen_full_graph_preflight as fp, qwen_projection_split_probe as projection

RUN = "goal-qwen-full-split-blocks-20261206"
GROUP = 128
A_KEY, B_KEY = [fp.TARGET + ".adapter_" + arm for arm in ("a", "b")]
GRAPH = "qwen-blocks.pte"
SIDE = "adapter.ptd"
TOKEN_COUNT = len(fp.PREFIXES[0])
LINEARS = ("attention.wq", "attention.wk", "attention.wv", "attention.wo",
           "feed_forward.w1", "feed_forward.w2", "feed_forward.w3")
BASE_NAMES = {f"layers.{n}.{suffix}" for n in range(28) for suffix in LINEARS}
BASE_NAMES.remove(fp.TARGET)
BASE_NAMES.add(fp.TARGET + ".fixed")
PACKED_KEYS = frozenset(name + ".parametrizations.weight.original0" for name in BASE_NAMES)
MAX_MODEL_BYTES = 2 << 30


def phase(report, name):
    report["phase"] = name
    print(name, file=sys.stderr, flush=True)


def artifact_digest(path):
    size = path.stat().st_size
    fp.require(path.is_file() and not path.is_symlink() and 0 < size <= MAX_MODEL_BYTES,
               "missing_or_unbounded_artifact")
    return {"size": size, "sha256": guard.sha256(path)}


def node_key(ep, name):
    return {**ep.graph_signature.inputs_to_parameters,
            **ep.graph_signature.inputs_to_buffers}.get(name)


def sidecar(a_path, b_path, values):
    from executorch.exir._serialize.data_serializer import DataEntry, DataPayload
    from executorch.extension.flat_tensor.serialize.serialize import FlatTensorSerializer

    serializer = FlatTensorSerializer()
    data = serializer.deserialize(a_path.read_bytes())
    entry, = data.named_data.values()
    fp.require(list(data.named_data) == [B_KEY] and list(entry.tensor_layout.sizes) == [1024, 2]
               and entry.tensor_layout.scalar_type.name == "FLOAT",
               "unexpected_emitted_b_key_or_layout")
    raw_a = values["a"].contiguous().numpy().tobytes()
    fp.require(bytes(data.buffers[entry.buffer_index]) == raw_a, "ptd_a_payload_not_exact")
    raw_b = values["b"].contiguous().numpy().tobytes()
    with b_path.open("xb") as file:
        serializer.serialize(DataPayload([raw_b], {
            B_KEY: DataEntry(0, entry.alignment, entry.tensor_layout),
        })).write_to_file(file)
    changed = serializer.deserialize(b_path.read_bytes())
    b_entry, = changed.named_data.values()
    fp.require(list(changed.named_data) == [B_KEY] and b_entry.tensor_layout == entry.tensor_layout
               and bytes(changed.buffers[b_entry.buffer_index]) == raw_b, "ptd_b_payload_not_exact")


def emit(torch, model_dir, config, directory, report):
    from torchao.quantization import Int8DynamicActivationIntxWeightConfig, quantize_
    from torchao.quantization.granularity import PerGroup
    from torchao.utils import unwrap_tensor_subclass

    phase(report, "checkpoint")
    model = fp.build(torch, config, fp.strict_model_weights(torch, model_dir, report), False)
    inputs = torch.tensor([fp.PREFIXES[0]], dtype=torch.long)
    values = projection.b_values(torch)
    fp.install_synthetic_adapter(torch, model, values["a"])
    phase(report, "quantize_owned_linears")
    selected = set()

    def quantize_filter(module, name):
        if name in BASE_NAMES and isinstance(module, torch.nn.Linear):
            fp.require(module.in_features % GROUP == 0, "incompatible_quant_group")
            selected.add(name)
            return True
        return False

    quantize_(model, Int8DynamicActivationIntxWeightConfig(
        weight_dtype=torch.int4, weight_granularity=PerGroup(GROUP),
        intx_choose_qparams_algorithm="hqq_scale_only"), filter_fn=quantize_filter)
    fp.require(selected == BASE_NAMES, "missing_block_linears")
    unwrap_tensor_subclass(model)
    report["quantized_block_linears"] = len(selected)
    phase(report, "strict_capture")
    graph = torch.export.export(model, (inputs,), strict=True)
    phase(report, "quantized_graph_reference")
    callable_graph = graph.module()
    a_ref = fp.fixed_logits(torch, callable_graph(inputs), TOKEN_COUNT)
    b_buffer = callable_graph.get_buffer(B_KEY)
    b_buffer.copy_(values["b"])
    try:
        b_ref = fp.fixed_logits(torch, callable_graph(inputs), TOKEN_COUNT)
    finally:
        b_buffer.copy_(values["a"])
    del callable_graph

    lower_packed(torch, graph, directory, report, values)
    return a_ref, b_ref


def lower_packed(torch, graph, directory, report, values, *, user_input_count=1,
                 portable_where=False, packed_keys=PACKED_KEYS, portable_constant=None):
    from executorch.backends.xnnpack.partition.config.gemm_configs import LinearConfig
    from executorch.backends.xnnpack.partition.config.xnnpack_config import ConfigPrecisionType
    from executorch.backends.xnnpack.partition.xnnpack_partitioner import XnnpackDynamicallyQuantizedPartitioner
    from executorch.exir import ExecutorchBackendConfig, to_edge_transform_and_lower
    from executorch.exir.schema import DelegateCall

    b_node, = [name for name, key in graph.graph_signature.inputs_to_buffers.items() if key == B_KEY]
    fp.require(A_KEY in graph.graph_signature.buffers and len(graph.graph_signature.user_inputs) == user_input_count,
               "missing_portable_adapter_buffers")

    # Use known graph-signature provenance rather than a spelling heuristic
    # or generic dynamic-precision selection. No broad second FP32 partition.
    owned = set()

    class OwnedLinear(LinearConfig):
        def check_constraints(self, node, ep):
            if self._detect_precision(node) != ConfigPrecisionType.DYNAMIC_QUANT:
                return False
            weight = node.args[1].args[0]
            key = node_key(ep, weight.name)
            if key not in packed_keys:
                return False
            if super().check_constraints(node, ep):
                owned.add(key)
                return True
            return False

    phase(report, "block_lowering")
    edge = to_edge_transform_and_lower(graph, partitioner=[
        XnnpackDynamicallyQuantizedPartitioner(configs=[OwnedLinear], per_op_mode=True)])
    report["admitted_packed_weights"] = len(owned)
    fp.require(owned == packed_keys, "full_block_delegation_not_observed")
    phase(report, "emission")
    program = edge.to_executorch(config=ExecutorchBackendConfig(
        external_constants=lambda node: "adapter" if node.name == b_node else None))
    emitted = program._emitter_output
    report["external_keys"] = sorted(emitted.external_constant_map.get("adapter", {}))
    fp.require(set(emitted.external_constant_map) == {"adapter"} and report["external_keys"] == [B_KEY],
               "adapter_not_only_b_external")
    a_payload = projection.frozen_a(torch).contiguous().numpy().tobytes()
    fp.require(any(len(buf.storage) == len(a_payload) and bytes(buf.storage) == a_payload
                   for buf in emitted.program.constant_buffer), "missing_internal_frozen_a")
    report["constant_a_verified"] = True
    if portable_constant is not None:
        fp.require(any(len(buf.storage) == len(portable_constant) and bytes(buf.storage) == portable_constant
                       for buf in emitted.program.constant_buffer), "missing_internal_expanded_weight")
        report["portable_expanded_constant_verified"] = True
    plan, = emitted.program.execution_plan
    fp.require(len(plan.inputs) == user_input_count, "serialized_user_input_count_changed")
    if portable_where:
        fp.require(any(op.name == "aten::where" and op.overload == "self_out" for op in plan.operators),
                   "portable_where_op_missing")
        report["portable_where_and_three_inputs_verified"] = True
    calls = [i.instr_args for chain in plan.chains for i in chain.instructions]
    counts = Counter(d.id for d in plan.delegates)
    report.update(delegate_count=dict(counts), delegate_calls=sum(type(c) is DelegateCall for c in calls),
                  portable_operator_count=len(plan.operators))
    fp.require(counts == {"XnnpackBackend": len(packed_keys)}
               and report["delegate_calls"] == len(packed_keys), "unexpected_full_graph_delegates")
    with (directory / GRAPH).open("xb") as file:
        program.write_to_file(file)
    program.write_tensor_data_to_file(directory)
    with_b = directory / "changed"
    with_b.mkdir()
    phase(report, "sidecar_verify")
    sidecar(directory / SIDE, with_b / SIDE, values)
    report["pte"] = artifact_digest(directory / GRAPH)
    report["ptd"] = {name: artifact_digest(path) for name, path in
                     {"a": directory / SIDE, "b": with_b / SIDE}.items()}
    phase(report, "emitted")


def worker(directory, spec):
    import torch
    from executorch.runtime import Runtime

    host.check_runtime()
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    model = directory / GRAPH
    side = (directory if spec["arm"] == "a" else directory / "changed") / SIDE
    fp.require(artifact_digest(model) == spec["pte"] and artifact_digest(side) == spec["ptd"][spec["arm"]],
               "artifact_hash_changed_before_runtime")
    method = Runtime.get().load_program(model, data_path=side).load_method("forward")
    out, = method.execute([torch.tensor([fp.PREFIXES[0]], dtype=torch.long)])
    result = fp.fixed_logits(torch, out, TOKEN_COUNT)
    return result.contiguous().numpy().tobytes()


def guarded():
    guard.install_logging_guard()
    sys.addaudithook(guard.deny_export_event)
    host.check_runtime()
    import torch

    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    torch.use_deterministic_algorithms(True)
    torch.manual_seed(0)
    torch.load = torch.save = guard.forbidden_serialization
    return torch


def launch(mode, args, data=None, limit=300):
    return subprocess.run([sys.executable, "-I", "-B", str(Path(__file__).resolve()),
                           mode, *map(str, args)], input=data, capture_output=True, timeout=limit)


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
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--artifact-dir", type=Path, required=True)
    args = parser.parse_args()
    report = {"run_id": RUN, "status": "failed", "phase": "validation", "prefix_length": TOKEN_COUNT,
              "embedding_and_head": "tied_fp32", "block_group_size": GROUP}
    try:
        config = fp.preflight(args.model_dir, args.params, report)
        # One private newly created directory; no peer-provided artifact input.
        args.artifact_dir.mkdir(mode=0o700)
        torch = guarded()
        with torch.no_grad():
            a_ref, b_ref = emit(torch, args.model_dir, config, args.artifact_dir, report)
        phase(report, "fresh_process_replay")
        results = []
        for arm in ("a", "b", "a"):
            spec = {key: report[key] for key in ("pte", "ptd")}
            spec["arm"] = arm
            child = launch("--worker", [args.artifact_dir], json.dumps(spec).encode(), limit=60)
            fp.require(child.returncode == 0, "host_runtime_failed")
            fp.require(len(child.stdout) == TOKEN_COUNT * 151936 * 4, "unexpected_worker_logits_size")
            results.append(child.stdout)
        a_runtime, b_runtime = [torch.frombuffer(bytearray(result), dtype=torch.float32).reshape_as(a_ref)
                                for result in results[:2]]
        delta = b_runtime - a_runtime
        reference_delta = b_ref - a_ref
        report.update(torchao_graph_diagnostic={
            "a_max_abs": fp.max_error(a_runtime, a_ref),
            "b_max_abs": fp.max_error(b_runtime, b_ref),
            "delta_max_abs": fp.max_error(delta, reference_delta),
            "reference_signal_max_abs": float(reference_delta.abs().max()),
        })
        report.update(a_reopen_bitwise=results[0] == results[2], adapter_signal_max_abs=float(delta.abs().max()),
                      a_sha256=hashlib.sha256(results[0]).hexdigest(), b_sha256=hashlib.sha256(results[1]).hexdigest())
        fp.require(report["a_reopen_bitwise"] and report["adapter_signal_max_abs"] >= fp.SIGNAL_FLOOR,
                   "fresh_process_replay_gate_failed")
        report.update(phase="complete", status="observed")
    except Exception as error:
        report["reason"] = error.args[0] if type(error) is host.ProbeError else type(error).__name__
        report["probe_location"] = [f"line_{frame.lineno}" for frame in traceback.extract_tb(error.__traceback__)
                                    if Path(frame.filename).name == Path(__file__).name]
    args.receipt.write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    return int(report["status"] != "observed")


if __name__ == "__main__":
    raise SystemExit(main())
