"""Split a single verified Qwen projection into one packed PTE and synthetic B sidecars."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import executorch_quantized_split_probe as xnn, qwen_freeze_a_one_step as one
from tools import stage_qwen_reference_inputs as staging

WIDTH, OUTPUTS, RANK, ROWS = 2048, 1024, 2, 4
RECIPE = "002dcc95987a7125bbae07244d341bae10db479cfa6a64dddf289fd046a54079"
TARGET = one.TARGET_MODULE + ".weight"
DELTA_ATOL = 1e-5
PTE_LIMIT = 4 << 20


def frozen_a(torch):
    i = torch.arange(WIDTH, dtype=torch.int64)
    a = torch.stack(tuple((1 - 2 * ((i >> r) & 1)).to(torch.float32) / 32 for r in range(RANK)))
    if one.tensor_hash(a) != one.A_SHA256:
        raise xnn.ProbeError("frozen_a_bytes_mismatch")
    return a


def b_values(torch):
    i = torch.arange(OUTPUTS, dtype=torch.int64)
    b = torch.stack(((i % 11 - 5).float() / 32, (i % 13 - 6).float() / 64), dim=1)
    zero = torch.zeros_like(b)
    if one.tensor_hash(zero) != one.B0_SHA256:
        raise xnn.ProbeError("zero_b_bytes_mismatch")
    return {"a": zero, "b": b}


def fixture(torch, a):
    off_grid = ((torch.arange(WIDTH) % 37 - 18) / 64).float()
    return torch.stack((torch.zeros_like(off_grid), a[0] / 2, a[1] / 2, off_grid))


def load_projection(torch, model_dir, report):
    from safetensors import safe_open

    entries = staging.pinned_entries(json.loads((ROOT / "config/model-baselines.json").read_text()))
    entry, = [e for e in entries if e["path"] == "model.safetensors"]
    artifact = staging.stage(model_dir, entry, False)
    with safe_open(model_dir / entry["path"], framework="pt", device="cpu") as handle:
        weight = handle.get_tensor(TARGET)
        if tuple(weight.shape) != (OUTPUTS, WIDTH) or weight.dtype != torch.bfloat16:
            raise xnn.ProbeError("unexpected_original_projection")
        widened = weight.to(torch.float32)
    if not torch.isfinite(widened).all().item():
        raise xnn.ProbeError("nonfinite_original_projection")
    report.update(checkpoint=artifact, model_revision=staging.REVISION, tensor_name=TARGET,
                  original_dtype="bfloat16", projection_shape=[OUTPUTS, WIDTH],
                  projection_sha256=one.tensor_hash(weight.contiguous().view(torch.uint16)))
    return widened


def emit(torch, weights, a, b, x, directory):
    from executorch.exir import ExecutorchBackendConfig
    from executorch.exir.schema import DelegateCall, KernelCall

    class Projection(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.fixed = torch.nn.Linear(WIDTH, OUTPUTS, bias=False, dtype=torch.float32)
            self.fixed.weight = torch.nn.Parameter(weights.clone(), requires_grad=False)
            self.register_buffer("adapter_a", a)
            self.register_buffer("adapter_b", b)

        def forward(self, inputs):
            z = torch.nn.functional.linear(inputs, self.adapter_a)
            return self.fixed(inputs) + torch.nn.functional.linear(z, self.adapter_b)

    lowered, fp, ref, bf16_ref, metadata = xnn.lower_fixed_linear(
        torch, Projection().eval(), x, outputs=OUTPUTS)
    program = lowered.to_executorch(config=ExecutorchBackendConfig(
        external_constants=lambda node: "adapter" if node.name == "b_adapter_b" else None))
    emitted = program._emitter_output
    if emitted.external_constant_map != {"adapter": {"adapter_b": 0}}:
        raise xnn.ProbeError("expected_only_b_external")
    a_bytes = a.contiguous().numpy().tobytes()
    if not any(bytes(buf.storage) == a_bytes for buf in emitted.program.constant_buffer):
        raise xnn.ProbeError("expected_a_in_canonical_pte")
    plan, = emitted.program.execution_plan
    instructions = [i.instr_args for chain in plan.chains for i in chain.instructions]
    portable = [(op.name, op.overload) for op in plan.operators]
    execution = [portable[i.op_index] for i in instructions if type(i) is KernelCall]
    expected = sorted([("aten::permute_copy", "out"), ("aten::mm", "out")] * 2 + [("aten::add", "out")])
    if ([delegate.id for delegate in plan.delegates] != ["XnnpackBackend"]
            or sorted(execution) != expected or len(instructions) != 6
            or sum(type(i) is DelegateCall for i in instructions) != 1):
        raise xnn.ProbeError("unexpected_projection_runtime_plan")
    directory.mkdir()
    with (directory / "projection.pte").open("xb") as destination:
        program.write_to_file(destination)
    program.write_tensor_data_to_file(directory)
    if {p.name for p in directory.iterdir()} != {"projection.pte", xnn.SIDE_NAME}:
        raise xnn.ProbeError("unexpected_projection_files")
    from executorch.extension.flat_tensor.serialize.serialize import _deserialize_to_flat_tensor
    named, = _deserialize_to_flat_tensor((directory / xnn.SIDE_NAME).read_bytes()).named_data
    if (named.key != "adapter_b" or tuple(named.tensor_layout.sizes) != (OUTPUTS, RANK)
            or named.tensor_layout.scalar_type.name != "FLOAT"):
        raise xnn.ProbeError("unexpected_sidecar_tensor_layout")
    return fp, ref, bf16_ref, dict(**metadata, portable_kernels=portable)


def worker(spec):
    graph = xnn.checked_bytes(Path(spec["pte"]), spec["expected_pte"], max_bytes=PTE_LIMIT)
    data = xnn.checked_bytes(Path(spec["ptd"]), spec["expected_ptd"])
    xnn.check_runtime()
    import torch
    from executorch.runtime import Runtime

    torch.set_num_threads(1)
    with tempfile.TemporaryDirectory(prefix="p2p-qwen-proj-side-") as directory:
        path = Path(directory) / xnn.SIDE_NAME
        path.write_bytes(data)
        path.chmod(0o400)
        method = Runtime.get().load_program(graph, data_path=path).load_method("forward")
        if method is None:
            raise xnn.ProbeError("missing_forward")
        result, = method.execute([fixture(torch, frozen_a(torch))])
        if result.dtype != torch.float32 or tuple(result.shape) != (ROWS, OUTPUTS):
            raise xnn.ProbeError("unexpected_projection_output")
        return result.tolist()


def fresh(torch, graph, side, expected_graph, expected_side):
    spec = dict(pte=str(graph), ptd=str(side), expected_pte=expected_graph, expected_ptd=expected_side)
    child = subprocess.run([sys.executable, "-I", "-B", str(Path(__file__).resolve()), "--probe-worker"],
                           input=json.dumps(spec), capture_output=True, text=True, timeout=60, check=True)
    output = torch.tensor(json.loads(child.stdout), dtype=torch.float32)
    if tuple(output.shape) != (ROWS, OUTPUTS) or not torch.isfinite(output).all().item():
        raise xnn.ProbeError("invalid_projection_output")
    return output


def measure(model_dir, report):
    xnn.check_runtime()
    import torch

    torch.set_num_threads(1)
    report["phase"] = "load_public_projection"
    weights = load_projection(torch, model_dir, report)
    a, bs = frozen_a(torch), b_values(torch)
    x = fixture(torch, a)
    latent = x[:3] @ a.T
    if not torch.equal(latent, torch.tensor([[0, 0], [1, 0], [0, 1]], dtype=torch.float32)):
        raise xnn.ProbeError("fixture_does_not_isolate_two_rank_directions")
    with tempfile.TemporaryDirectory(prefix="p2p-qwen-projection-") as td:
        tmp = Path(td)
        report["phase"] = "emit"
        emitted = {arm: emit(torch, weights, a, b, x, tmp / arm) for arm, b in bs.items()}
        fp, ref, aligned, metadata = emitted["a"]
        if metadata != emitted["b"][3]:
            raise xnn.ProbeError("delegate_metadata_drift")
        pte = tmp / "a/projection.pte"
        side = {arm: tmp / arm / xnn.SIDE_NAME for arm in bs}
        graph = xnn.fingerprint(pte.read_bytes())
        manifests = {arm: xnn.fingerprint(path.read_bytes()) for arm, path in side.items()}
        if (graph != xnn.fingerprint((tmp / "b/projection.pte").read_bytes())
                or manifests["a"] == manifests["b"]):
            raise xnn.ProbeError("expected_shared_pte_distinct_ptd")
        report.update(phase="runtime", pte=graph, ptd=manifests, delegate=metadata,
                      a_sha256=one.A_SHA256, b_sha256={k: one.tensor_hash(b) for k, b in bs.items()},
                      external_tensor="adapter_b", external_dtype="float32", external_shape=[OUTPUTS,RANK])
        first, changed, reopened = (fresh(torch, pte, side[arm], graph, manifests[arm])
                                    for arm in ("a", "b", "a"))
        xnn.checked_bytes(pte, graph, max_bytes=PTE_LIMIT)
        report.update(rollback_bit_exact=torch.equal(first.view(torch.int32), reopened.view(torch.int32)),
                      zero_row_exact=not (torch.count_nonzero(first[0]).item()
                                          or torch.count_nonzero(changed[0]).item()),
                      zero_row_output_max_abs=max(first[0].abs().max().item(), changed[0].abs().max().item()),
                      zero_row_change_max_abs=(changed[0] - first[0]).abs().max().item(),
                      reopen_max_abs=(reopened - first).abs().max().item())
        oracle = x.double() @ (bs["b"].double() @ a.double()).T
        delta = (changed.double() - first.double() - oracle).abs().amax(dim=1).tolist()
        ordinary_error = (first-ref).abs().amax(dim=1).tolist()
        aligned_error = (first-aligned).abs().amax(dim=1).tolist()
        quant_error = (ref-fp).abs().amax(dim=1).tolist()
        if (not all(math.isfinite(v) for v in [*delta, *ordinary_error, *aligned_error, *quant_error])
                or max(delta) > DELTA_ATOL):
            raise xnn.ProbeError("independent_delta_oracle_failed")
        report.update(status="observed",phase="complete", fresh_runtime_sequence=["a","b","a"],
                      rank_directions_independently_exercised=True,
                      delta_fp64_oracle_max_abs_by_row=delta, delta_atol=DELTA_ATOL,
                      lowered_vs_torchao_max_abs_by_row=ordinary_error,
                      lowered_vs_bf16_scale_reference_max_abs_by_row=aligned_error,
                      torchao_vs_fp32_max_abs_by_row=quant_error, reference_atol=xnn.REFERENCE_ATOL,
                      original_reference_gate_met=max(ordinary_error) <= xnn.REFERENCE_ATOL,
                      aligned_reference_gate_met=max(aligned_error) <= xnn.REFERENCE_ATOL)
        if not report["rollback_bit_exact"] or not report["zero_row_exact"]:
            report.update(status="failed", phase="control_comparison")
            raise xnn.ProbeError("reopen_or_zero_control_failed")


def main():
    if len(sys.argv) == 2 and sys.argv[1] == "--probe-worker":
        print(json.dumps(worker(json.load(sys.stdin)), allow_nan=False))
        return 0
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model_directory", type=Path)
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args()
    report = dict(schema_version=1, status="failed", phase="preconditions", source_revision=xnn.REVISION,
                  exact_single_model_tensor=True, full_qwen_loaded=False, source_pickle=False,
                  test_data_used=False, android_exercised=False, network_exercised=False)
    with args.receipt.open("x", encoding="utf-8") as destination:
        try:
            recipe = ROOT / "work/WORK-0006-private-shared-learning/qwen-projection-8da4w-split-control.md"
            if hashlib.sha256(recipe.read_bytes()).hexdigest() != RECIPE:
                raise xnn.ProbeError("projection_recipe_changed")
            measure(args.model_directory, report)
        except xnn.ProbeError as exc:
            report["error"] = str(exc)
        except Exception as exc:
            report["error_type"] = type(exc).__name__
        finally:
            json.dump(report, destination, indent=2, allow_nan=False)
            destination.write("\n")
    return 0 if report["status"] == "observed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
