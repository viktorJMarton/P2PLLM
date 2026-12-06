"""Isolate the observed exact-zero residual in the same Qwen fixed branch without any adapter."""

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import qwen_projection_split_probe as p


def measure(model_directory, report):
    p.xnn.check_runtime()
    import torch
    from executorch.runtime import Runtime

    torch.set_num_threads(1)

    class Fixed(torch.nn.Module):
        def __init__(self, weights):
            super().__init__()
            self.fixed = torch.nn.Linear(p.WIDTH, p.OUTPUTS, bias=False, dtype=torch.float32)
            self.fixed.weight = torch.nn.Parameter(weights, requires_grad=False)

        def forward(self, inputs):
            return self.fixed(inputs)

    w = p.load_projection(torch, model_directory, report)
    x = p.fixture(torch, p.frozen_a(torch))
    lowered, _, reference, aligned, metadata = p.xnn.lower_fixed_linear(
        torch, Fixed(w).eval(), x, outputs=p.OUTPUTS)
    program = lowered.to_executorch()
    if program._emitter_output.external_constant_map:
        raise p.xnn.ProbeError("unexpected_external_data_in_foundation_control")
    method = Runtime.get().load_program(program.buffer).load_method("forward")
    if method is None:
        raise p.xnn.ProbeError("missing_forward")

    def row_stats(xs, row):
        output, = method.execute([xs])
        z = output[row]
        if z.shape != (p.OUTPUTS,) or not torch.isfinite(z).all().item():
            raise p.xnn.ProbeError("unexpected_foundation_control_output")
        return {"nonzero_count": torch.count_nonzero(z).item(), "max_abs": z.abs().max().item()}

    report.update(status="observed", delegate=metadata, adapter_present=False,
                  same_zero_first_row=row_stats(x, 0), zero_row_moved_last=row_stats(x.roll(-1, dims=0), p.ROWS-1),
                  all_zero_first_row=row_stats(torch.zeros_like(x), 0),
                  torchao_reference_zero_row_abs=reference[0].abs().max().item(),
                  aligned_reference_zero_row_abs=aligned[0].abs().max().item())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model_directory", type=Path)
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args()
    report = dict(schema_version=1, status="failed", source_revision=p.xnn.REVISION,
                  exact_single_model_tensor=True, full_qwen_loaded=False, android_exercised=False)
    with args.receipt.open("x", encoding="utf-8") as destination:
        try:
            measure(args.model_directory, report)
        except p.xnn.ProbeError as exc:
            report["error"] = str(exc)
        except Exception as exc:
            report["error_type"] = type(exc).__name__
        finally:
            json.dump(report, destination, indent=2, allow_nan=False)
            destination.write("\n")
    return 0 if report["status"] == "observed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
