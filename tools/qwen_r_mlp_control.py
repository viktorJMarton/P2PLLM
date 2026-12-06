"""Cross exact R block-8 MLP inputs and fixed Linux packed execution shapes."""

import argparse
import json
from pathlib import Path
import sys
import tempfile
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import qwen_first_mlp_control as mlp
from tools import qwen_r_boundary_localization as loc

holdout, prior, cache, fp, base = loc.holdout, loc.prior, loc.cache, loc.fp, loc.base
PIN = prior.EVIDENCE / "qwen-r-boundaries-20261206.json"
RUN = "goal-qwen-r-mlp-control-20261206"
LAYER, ROW, MATCH = 8, 2, 5e-5


def read_trace(torch, directory, recorded, mode):
    pin = recorded["artifact_pins"]["tapped_" + mode]
    spec = dict(pin, arm="a", cache=mode == "cached")
    logits, traces = prior.split(holdout.invoke("cached_trace", directory, spec, heldout=True))
    fp.require(logits[:prior.CROPS] == logits[prior.CROPS:] and traces[0] == traces[1]
               and prior.digest(logits[:prior.CROPS]) == recorded["hashes"][mode]["logits_sha256"]
               and prior.digest(traces[0]) == recorded["hashes"][mode]["trace_sha256"],
               "R_trace_changed")
    paired = prior.trace_tensor(torch, traces[0])[2 * LAYER:2 * LAYER + 2].clone()
    return paired[0], paired[1], pin


def run_shape(torch, args, config, length, inputs, directory, archive_pairs):
    from executorch.runtime import Runtime

    graph = mlp.capture_mlp(torch, args, config, inputs["uncached"][:, :length].contiguous(), layer=LAYER)
    quant, _, keyed = mlp.pr.quantized_weights(torch, graph, names=mlp.NAMES, with_keys=True)
    order = tuple(keyed[k] for k in mlp.NAMES)
    fp.require(order == archive_pairs, "compact_weight_provenance_changed")
    report = {}
    mlp.emit_mlp(graph, directory, report)
    pte = base.artifact_digest(directory / base.GRAPH)
    executed = cache.packed.read_artifact(directory, {"pte": pte}, delegate_count=3,
                                         executed=True, token_count=length)
    fp.require(executed == order, "compact_executed_weights_changed")
    program = Runtime.get().load_program(directory / base.GRAPH)
    method = program.load_method("forward")

    def runtime(x):
        fp.require(x.shape[1] == length, "unexpected_mlp_shape")
        return mlp.as_stages(torch, method.execute([x.contiguous()]), length=length)

    def evaluate(x):
        if length == 1:
            individual = [runtime(x[:, i:i+1]) for i in range(cache.ROWS)]
            return {k: torch.cat([item[k] for item in individual], dim=1) for k in mlp.STAGES}
        return runtime(x)

    reports = {}
    for key, x in inputs.items():
        first = evaluate(x)
        second = evaluate(x.clone())
        fp.require(all(torch.equal(first[k], second[k]) for k in mlp.STAGES), "compact_sham_changed")
        reports[key] = first
    return reports, quant, pte


def effect(torch, x, y):
    return mlp.pr.metric(torch, x, y)


def gap_record(torch, measured, predicted):
    err = measured.double() - predicted.double()
    return {"max": float(err.abs().max()), "rms": float(err.square().mean().sqrt())}


def measure(args, report):
    config = fp.preflight(args.model_dir, args.params, report)
    torch = base.guarded()
    recorded = json.loads(PIN.read_bytes())
    inputs, native, pairs, table, quants = {}, {}, {}, {}, {}
    with torch.no_grad(), tempfile.TemporaryDirectory(prefix="qwen-r-mlp-") as tmp:
        for mode, directory, length in (("cached", args.traced_cached, 1),
                                        ("uncached", args.traced_uncached, cache.ROWS)):
            base.phase(report, "native_" + mode)
            inputs[mode], native[mode], pin = read_trace(torch, directory, recorded, mode)
            all_pairs = cache.packed.read_artifact(directory, pin, executed=True, token_count=length)
            fp.require(len(all_pairs) == 196, "unexpected_archived_weight_count")
            pairs[mode] = all_pairs[7 * LAYER + 4:7 * LAYER + 7]
        fp.require(pairs["cached"] == pairs["uncached"], "archived_block8_packed_pairs_differ")
        report["native_input"] = effect(torch, inputs["cached"], inputs["uncached"])
        report["native_output"] = effect(torch, native["cached"], native["uncached"])
        fp.require(report["native_output"]["row_max"][ROW] ==
                   recorded["first_crossings"]["max_abs"][ROW]["value"], "R_block8_anchor_changed")
        for mode, length in (("cached", 1), ("uncached", cache.ROWS)):
            base.phase(report, "compact_" + mode)
            directory = Path(tmp) / mode
            directory.mkdir()
            table[mode], quants[mode], pte = run_shape(torch, args, config, length, inputs, directory, pairs[mode])
            report.setdefault("compact_pte", {})[mode] = pte
        report["ordered_packed_pairs_equal"] = len(pairs["cached"])
        report["natural_output_error"] = {
            k: effect(torch, table[k][k]["residual"], native[k]) for k in table}
        report["compact_verified_on_native"] = all(
            values["max"] <= MATCH for values in report["natural_output_error"].values())
        report["input_effect_at_fixed_shape"] = {
            mode: {k: effect(torch, variants["cached"][k], variants["uncached"][k]) for k in mlp.STAGES}
            for mode, variants in table.items()}
        report["shape_effect_at_fixed_input"] = {
            src: {k: effect(torch, table["cached"][src][k], table["uncached"][src][k]) for k in mlp.STAGES}
            for src in inputs}
        report["modeled_activations"] = {}
        for mode, variants in table.items():
            left, right = (variants[src] for src in ("cached", "uncached"))
            rec = {}
            for name in mlp.NAMES:
                at = "product" if name == "down" else "rmsnorm"
                acts = tuple(mlp.pr.qd8_model(torch, arm[at][:, ROW:ROW+1]) for arm in (left, right))
                matrix, _, scales = quants[mode][name]
                oracle = [mlp.pr.grouped_oracle(torch, act, matrix, scales)[0] for act in acts]
                observed = left[name][:, ROW:ROW+1].double() - right[name][:, ROW:ROW+1].double()
                rec[name] = {
                    "row2_code_changes": int(torch.count_nonzero(acts[0][0] != acts[1][0])),
                    "row2_oracle_on_signed_delta": gap_record(torch, observed, oracle[0] - oracle[1]),
                }
            report["modeled_activations"][mode] = rec
    report.update(status="observed", phase="complete")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("model-dir", "params", "traced-uncached", "traced-cached", "receipt"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    report = dict(run_id=RUN, status="failed", phase="validation", layer=LAYER, row=ROW,
                  arm="a", fixed_native_binding_max=MATCH, android_exercised=False)
    with args.receipt.open("x", encoding="utf-8") as file:
        try:
            measure(args, report)
        except Exception as error:
            report.update(reason=error.args[0] if type(error) is base.host.ProbeError else type(error).__name__,
                          location=[f.lineno for f in traceback.extract_tb(error.__traceback__)
                                    if Path(f.filename).name == Path(__file__).name])
        json.dump(report, file, indent=2, sort_keys=True)
        file.write("\n")
    return int(report["status"] != "observed")


if __name__ == "__main__":
    raise SystemExit(main())
