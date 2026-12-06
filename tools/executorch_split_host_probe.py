"""Run an isolated synthetic ExecuTorch PTE/PTD substitution probe on Linux."""

import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

REVISION = "3b60683923245cf472b7323426920e15623ba361"
SIDE_NAME = "adapter.ptd"
INPUTS = ((1, 2), (3, -1))
ADAPTERS = {"a": (1, -4), "b": (-3, 2)}
EXPECTED = {"a": ((3, 12), (7, -12)), "b": ((-1, 18), (3, -6))}
MAX_ARTIFACT_BYTES = 1 << 20


class ProbeError(RuntimeError):
    pass


def fingerprint(raw):
    return {"size": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def checked_bytes(path, expected, *, max_bytes=MAX_ARTIFACT_BYTES):
    try:
        with path.open("rb") as source:
            raw = source.read(max_bytes + 1)
    except FileNotFoundError:
        raise ProbeError("missing_artifact") from None
    if not raw or len(raw) > max_bytes or fingerprint(raw) != expected:
        raise ProbeError("artifact_digest_mismatch")
    return raw


def check_runtime():
    import platform
    from importlib.metadata import version
    from executorch.version import git_version

    if (sys.platform != "linux" or platform.machine() != "x86_64" or sys.version_info[:2] != (3, 12)
            or version("torch") != "2.14.0+cpu" or version("executorch") != "1.5.1"
            or git_version != REVISION):
        raise ProbeError("unexpected_linux_export_environment")


def emit(directory, values):
    import torch
    from executorch.exir import ExecutorchBackendConfig, to_edge

    class Toy(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.register_buffer("foundation", torch.tensor([2, 8], dtype=torch.float32))
            self.register_buffer("adapter", torch.tensor(values, dtype=torch.float32))

        def forward(self, x):
            return self.foundation * x + self.adapter

    x = torch.tensor(INPUTS[0], dtype=torch.float32)
    export = torch.export.export(Toy().eval(), (x,), strict=True)
    tag = lambda node: "adapter" if node.name == "b_adapter" else None
    program = to_edge(export).to_executorch(config=ExecutorchBackendConfig(external_constants=tag))
    emitted = program._emitter_output  # inspected only for this exact pinned lab probe
    if emitted.external_constant_map != {"adapter": {"adapter": 0}}:
        raise ProbeError("unexpected_external_constant_map")
    buffers = emitted.program.constant_buffer
    if not any(bytes(record.storage) == struct.pack("<ff", 2, 8) for record in buffers):
        raise ProbeError("foundation_not_embedded_in_graph")
    directory.mkdir()
    with (directory / "toy.pte").open("xb") as destination:
        program.write_to_file(destination)
    program.write_tensor_data_to_file(directory)
    if {p.name for p in directory.iterdir()} != {"toy.pte", SIDE_NAME}:
        raise ProbeError("unexpected_artifact_set")


def run_worker(spec):
    """Use only the guarded bytes; malformed negatives are never parsed."""
    graph = checked_bytes(Path(spec["pte"]), spec["expected_pte"])
    side = checked_bytes(Path(spec["ptd"]), spec["expected_ptd"])
    check_runtime()
    import torch
    from executorch.runtime import Runtime

    # PTD takes a path, unlike PTE. Copy the already verified bytes to a
    # fresh private directory owned by this process, not a mutable live slot.
    with tempfile.TemporaryDirectory(prefix="p2p-et-sidecar-") as directory:
        path = Path(directory) / SIDE_NAME
        path.write_bytes(side)
        path.chmod(0o400)
        program = Runtime.get().load_program(graph, data_path=path)
        forward = program.load_method("forward")
        if forward is None:
            raise ProbeError("method_not_found")
        for values, expected in zip(INPUTS, EXPECTED[spec["adapter"]], strict=True):
            result = forward.execute([torch.tensor(values, dtype=torch.float32)])
            if (len(result) != 1 or result[0].shape != (2,) or result[0].dtype != torch.float32
                    or not torch.equal(result[0], torch.tensor(expected, dtype=torch.float32))):
                raise ProbeError("incorrect_runtime_output")


def verify_in_child(pte, ptd, expected_pte, expected_ptd, adapter, negative=None):
    spec = dict(pte=str(pte), ptd=str(ptd), expected_pte=expected_pte,
                expected_ptd=expected_ptd, adapter=adapter)
    command = [sys.executable, "-I", "-B", str(Path(__file__).resolve()), "--probe-worker"]
    result = subprocess.run(command, input=json.dumps(spec), capture_output=True, text=True,
                            timeout=45, check=False)
    if negative:
        if result.returncode != 3 or result.stdout.strip() != negative:
            raise ProbeError("worker_did_not_reject_at_artifact_guard")
    elif result.returncode or result.stdout.strip() != "verified":
        raise ProbeError("worker_did_not_verify_runtime_output")


def run_probe(report):
    check_runtime()
    report["phase"] = "emit"
    with tempfile.TemporaryDirectory(prefix="p2p-et-variants-") as temporary:
        temp = Path(temporary)
        for key, values in ADAPTERS.items():
            emit(temp / key, values)
        # One canonical PTE is used for all opens; B's PTE is never executed.
        pte = temp / "a/toy.pte"
        side = {key: temp / key / SIDE_NAME for key in ADAPTERS}
        expected_pte = fingerprint(pte.read_bytes())
        manifests = {key: fingerprint(path.read_bytes()) for key, path in side.items()}
        if manifests["a"] == manifests["b"]:
            raise ProbeError("expected_distinct_sidecar_bytes")
        report.update(phase="substitution", pte=expected_pte, ptd=manifests,
                      external_tensor="adapter", bundled_foundation=True)
        for key in ("a", "b", "a"):
            verify_in_child(pte, side[key], expected_pte, manifests[key], key)
        checked_bytes(pte, expected_pte)
        for key, path in side.items():
            checked_bytes(path, manifests[key])
        report["phase"] = "negative_guard"
        damaged = bytearray(side["a"].read_bytes())
        damaged[-1] ^= 1
        corrupt = temp / "bad.ptd"
        corrupt.write_bytes(damaged)
        negatives = {"missing": (temp / "missing.ptd", "missing_artifact"),
                     "changed_same_length": (corrupt, "artifact_digest_mismatch"),
                     "valid_b_when_a_expected": (side["b"], "artifact_digest_mismatch")}
        for path, negative in negatives.values():
            verify_in_child(pte, path, expected_pte, manifests["a"], "a", negative)
        report.update(phase="complete", status="observed", fresh_runtime_sequence=["a", "b", "a"],
                      exact_float32_cases_per_open=len(INPUTS),
                      negative_guard_cases=list(negatives))


def main():
    if len(sys.argv) == 2 and sys.argv[1] == "--probe-worker":
        try:
            run_worker(json.load(sys.stdin))
        except ProbeError as exc:
            print(exc)
            return 3
        print("verified")
        return 0
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args()
    report = dict(schema_version=1, status="failed", phase="preconditions", source_revision=REVISION,
                  synthetic_only=True, qwen_loaded=False, android_exercised=False,
                  network_exercised=False, durable_activation_exercised=False)
    with args.receipt.open("x", encoding="utf-8") as destination:
        try:
            run_probe(report)
        except ProbeError as exc:
            report["error"] = str(exc)
        except Exception as exc:
            report["error_type"] = type(exc).__name__
        finally:
            json.dump(report, destination, indent=2)
            destination.write("\n")
    return 0 if report["status"] == "observed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
