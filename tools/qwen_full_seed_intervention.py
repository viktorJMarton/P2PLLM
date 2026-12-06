"""A/B zero-mask and one-row causal intervention on the pinned Linux Qwen graph."""

import argparse
from collections import Counter
import copy
import gc
import json
from pathlib import Path
import subprocess
import sys
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import executorch_split_host_probe as host
from tools import qwen_first_mlp_control as mlp
from tools import qwen_full_block_scale_control as scale
from tools import qwen_full_boundary_control as full
from tools import qwen_full_graph_preflight as fp, qwen_full_split_block_probe as split

RUN = "goal-qwen-full-seed-intervention-20261206"
LENGTH, WIDTH, VOCAB = split.TOKEN_COUNT, 1024, 151936
SHAPE = (1, LENGTH, WIDTH)
LOGIT_SHAPE = (1, LENGTH, VOCAB)
TARGET = 3
FUTURE = 4
RAW_BYTES = LENGTH * WIDTH * 4
LOGIT_BYTES = LENGTH * VOCAB * 4
MODES = ("none", "target", "future")
TAPS = ("raw_block0_mlp", "selected_block0_mlp", "block1_attention", "block1_mlp")
RESPONSE_FLOOR = 1e-8


def instrument(torch, graph, tokens):
    from torch.export.graph_signature import InputKind, InputSpec, OutputKind, OutputSpec, TensorArgument
    from torch.utils._pytree import tree_structure

    output, logits, residuals = full.exact_boundaries(graph)
    _, raw, block1_attn, block1_mlp = residuals[:4]
    sig = copy.deepcopy(graph.graph_signature)
    placeholders = [n for n in graph.graph.nodes if n.op == "placeholder"]
    fp.require(len(sig.user_inputs) == 1 and placeholders[-1].name == sig.user_inputs[0]
               and len(sig.output_specs) == 1 and sig.output_specs[0].arg.name == logits.name,
               "unexpected_original_export_io")
    previous_users = tuple(raw.users)
    fp.require(len(previous_users) > 0 and output not in previous_users,
               "residual_original_use_not_proven")
    old_meta = raw.meta["val"]
    fp.require(tuple(old_meta.shape) == SHAPE and old_meta.dtype == torch.float32 and old_meta.device.type == "cpu",
               "unexpected_raw_injection_layout")
    with graph.graph.inserting_after(placeholders[-1]):
        patch = graph.graph.placeholder("qwen_probe_replacement")
    with graph.graph.inserting_after(patch):
        mask = graph.graph.placeholder("qwen_probe_mask")
    patch.meta["val"] = old_meta.new_empty(SHAPE)
    mask.meta["val"] = old_meta.new_empty((1, LENGTH, 1), dtype=torch.bool)
    with graph.graph.inserting_after(raw):
        selected = graph.graph.call_function(torch.ops.aten.where.self, (mask, patch, raw))
    selected.meta = {**raw.meta, "val": old_meta.new_empty(SHAPE)}
    for user in previous_users:
        user.replace_input_with(raw, selected)
    fp.require(tuple(raw.users) == (selected,) and set(selected.users) == set(previous_users),
               "original_residual_users_not_preserved")
    for node in (patch, mask):
        sig.input_specs.append(InputSpec(InputKind.USER_INPUT, TensorArgument(node.name), None))
    taps = (raw, selected, block1_attn, block1_mlp)
    for node in taps:
        sig.output_specs.append(OutputSpec(OutputKind.USER_OUTPUT, TensorArgument(node.name), None))
    output.args = ((logits, *taps),)
    graph.graph.lint()
    graph.graph_module.recompile()
    modified = graph._update(graph.graph_module, sig)
    inputs = ((tokens, torch.zeros(SHAPE), torch.zeros((1, LENGTH, 1), dtype=torch.bool)), {})
    modified._example_inputs = inputs
    call = modified.module_call_graph[0].signature
    call.in_spec = tree_structure(inputs)
    call.out_spec = tree_structure(tuple(0 for _ in range(1 + len(taps))))
    if call.forward_arg_names is not None:
        call.forward_arg_names = [*call.forward_arg_names, patch.name, mask.name]
    modified.validate()
    return modified


def values(torch, out):
    fp.require(len(out) == 1 + len(TAPS), "unexpected_seed_injection_output_count")
    logits = fp.fixed_logits(torch, out[0], LENGTH)
    fp.require(all(tuple(t.shape) == SHAPE and t.dtype == torch.float32 and torch.isfinite(t).all().item()
                   for t in out[1:]), "unexpected_seed_injection_taps")
    return (logits.clone(), *(t.clone() for t in out[1:]))


def equal(torch, a, b):
    # Compare float32 bits, including signed zeros.
    return bool(torch.equal(a.contiguous().view(torch.int32), b.contiguous().view(torch.int32)))


def byte_form(t):
    return t.detach().contiguous().numpy().tobytes()


def do_modes(torch, execute, alternate):
    mask = torch.zeros((1, LENGTH, 1), dtype=torch.bool)
    # Nonzero alternate bytes under the false mask test genuine non-use.
    off = values(torch, execute(alternate, mask))
    off_zero = values(torch, execute(torch.zeros_like(alternate), mask))
    fp.require(all(equal(torch, a, b) for a, b in zip(off, off_zero, strict=True)),
               "false_mask_depended_on_replacement_values")
    mask[..., TARGET, :] = True
    own = values(torch, execute(off[1], mask))
    fp.require(all(equal(torch, a, b) for a, b in zip(off, own, strict=True)), "self_injection_changed_native_trace")
    results = {"none": off}
    for mode, position in (("target", TARGET), ("future", FUTURE)):
        mask.zero_()
        mask[..., position, :] = True
        patch = values(torch, execute(alternate, mask))
        fp.require(equal(torch, patch[1], off[1]) and equal(torch, patch[2], torch.where(mask, alternate, off[1]))
                   and not equal(torch, patch[2], off[2]), "injection_did_not_change_exactly_chosen_nonzero_row")
        fp.require(all(equal(torch, p[:, :position], b[:, :position])
                       for p, b in zip(patch, off, strict=True)), "intervention_changed_causal_prefix")
        results[mode] = patch
    return results


def worker(directory, spec, raw):
    import torch
    from executorch.runtime import Runtime

    host.check_runtime()
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    model = directory / split.GRAPH
    side = (directory if spec["arm"] == "a" else directory / "changed") / split.SIDE
    fp.require(split.artifact_digest(model) == spec["pte"] and split.artifact_digest(side) == spec["ptd"][spec["arm"]]
               and len(raw) == RAW_BYTES, "invalid_injection_artifacts_or_data")
    native = Runtime.get().load_program(model, data_path=side)
    method = native.load_method("forward")
    tokens = torch.tensor([fp.PREFIXES[0]], dtype=torch.long)
    peer = torch.frombuffer(bytearray(raw), dtype=torch.float32).reshape(SHAPE)
    fp.require(torch.isfinite(peer).all().item(), "nonfinite_injection_data")
    seen = do_modes(torch, lambda patch, mask: method.execute([tokens, patch, mask]), peer)
    return b"".join(byte_form(t) for mode in MODES for t in seen[mode])


def replay(torch, args, report, prior, reference_row, native_taps):
    per_mode = LOGIT_BYTES + len(TAPS) * RAW_BYTES
    results, payloads = {}, {}
    for arm in ("a", "b", "a"):
        spec = {"arm": arm, "pte": report["pte"], "ptd": report["ptd"]}
        wire = json.dumps(spec).encode() + b"\n" + byte_form(reference_row)
        child = subprocess.run([sys.executable, "-I", "-B", str(Path(__file__).resolve()),
                                "--worker", str(args.artifact_dir)],
                               input=wire, capture_output=True, timeout=110)
        fp.require(child.returncode == 0 and len(child.stdout) == per_mode * len(MODES), "injection_runtime_worker_failed")
        payload = child.stdout
        fp.require(scale.digest(payload[:LOGIT_BYTES]) == prior[f"{arm}_sha256"],
                   "mask_false_changed_pinned_native_logit_bytes")
        fp.require(payload[LOGIT_BYTES:LOGIT_BYTES + RAW_BYTES] == byte_form(native_taps[1])
                   and payload[LOGIT_BYTES + 2 * RAW_BYTES:per_mode] ==
                   byte_form(native_taps[2]) + byte_form(native_taps[3]), "injection_graph_changed_block0_or_block1_taps")
        if arm in payloads:
            fp.require(payloads[arm] == payload, "native_a_reopen_intervention_not_bitwise")
        payloads[arm] = payload
        decoded = {}
        for j, mode in enumerate(MODES):
            start = j * per_mode
            logits = torch.frombuffer(bytearray(payload[start:start + LOGIT_BYTES]), dtype=torch.float32).reshape(LOGIT_SHAPE)
            taps = torch.frombuffer(bytearray(payload[start + LOGIT_BYTES:start + per_mode]), dtype=torch.float32)
            decoded[mode] = (logits, *taps.reshape(len(TAPS), *SHAPE).unbind())
        results[arm] = decoded
    report.update(native_original_logits_bitwise={"a": True, "b": True}, native_a_reopen_all_modes_bitwise=True,
                  native_no_patch_block0_and_block1_reproduce=True)
    return results


def prepare(torch, args, config, packed, native_taps, report):
    graph, tokens, arms = scale.capture(torch, config, args.model_dir, report)
    expected, scales = scale.reference_inventory(torch, graph)
    fp.require(expected == Counter(packed), "reconstructed_packed_payloads_changed")
    original = full.evaluate(torch, graph.module(), tokens, arms, tapped=False)
    split.phase(report, "inject_existing_fx_boundary")
    modified = instrument(torch, graph, tokens)
    module = modified.module()
    patch, mask = modified.example_inputs[0][1:]
    adapter = module.get_buffer(split.B_KEY)
    for arm in ("a", "b"):
        adapter.copy_(arms[arm])
        out = values(torch, module(tokens, patch, mask))
        fp.require(equal(torch, original[arm], out[0]), "mask_false_changed_torchao_original")
    adapter.copy_(arms["a"])
    report["torchao_original_no_patch_logits_bitwise"] = True
    args.artifact_dir.mkdir(mode=0o700)
    split.lower_packed(torch, modified, args.artifact_dir, report, arms, user_input_count=3, portable_where=True)
    split.phase(report, "aligned_and_reverse_path")
    for key, tensor in scales.items():
        dest = module.get_parameter(key) if key in modified.graph_signature.parameters else module.get_buffer(key)
        fp.require(dest.data_ptr() == tensor.data_ptr(), "patched_reference_scales_not_bound")
        dest.copy_(tensor.to(torch.bfloat16))
    result = {}
    for arm in ("a", "b"):
        adapter.copy_(arms[arm])
        result[arm] = do_modes(torch, lambda p, m: module(tokens, p, m), native_taps[1])
    fp.require(equal(torch, result["a"]["none"][1], result["b"]["none"][1]), "early_reference_a_b_trace_shifted")
    return result


def vector_scores(torch, delta, response):
    error = delta - response
    rms = delta.square().mean(dim=-1).sqrt()[0]
    remain = error.square().mean(dim=-1).sqrt()[0]
    dot = (delta * response).sum(dim=-1)[0]
    raw, move = delta.square().sum(dim=-1).sqrt()[0], response.square().sum(dim=-1).sqrt()[0]
    return {"remaining_max": error.abs().amax(dim=-1)[0].tolist(), "remaining_rms": remain.tolist(),
            "response_max": response.abs().amax(dim=-1)[0].tolist(),
            "suppression": [float(1 - e / v) if v > RESPONSE_FLOOR else None for e, v in zip(remain, rms, strict=True)],
            "directional_gain": [float(d / (b * b)) if b > RESPONSE_FLOOR else None for d, b in zip(dot, raw, strict=True)],
            "cosine": [float(d / (b * m)) if b > RESPONSE_FLOOR and m > RESPONSE_FLOOR else None
                       for d, b, m in zip(dot, raw, move, strict=True)]}


def characterize(torch, native, reference, report):
    report["logits"] = {}
    for arm in ("a", "b"):
        x, t = native[arm], reference[arm]
        by_arm = {}
        for i, stage in ((0, "logits"), (3, "block1_attention"), (4, "block1_mlp")):
            base_x, base_t = x["none"][i].double(), t["none"][i].double()
            delta = base_x - base_t
            by_arm[stage] = {"baseline": mlp.difference(torch, delta, base_t), "one_sided": {}}
            for mode in ("target", "future"):
                native_move = base_x - x[mode][i].double()
                reverse_move = t[mode][i].double() - base_t
                by_arm[stage]["one_sided"][mode] = {
                    "native_reference_row": vector_scores(torch, delta, native_move),
                    "reference_native_row": vector_scores(torch, delta, reverse_move)}
        by_arm["top1_agreement"] = {mode: {
            "native_reference_row": int((x[mode][0].argmax(-1) == t["none"][0].argmax(-1)).sum()),
            "reference_native_row": int((x["none"][0].argmax(-1) == t[mode][0].argmax(-1)).sum()),
        } for mode in MODES}
        report["logits"][arm] = by_arm
    x_delta = {m: native["b"][m][0].double() - native["a"][m][0].double() for m in MODES}
    t_delta = {m: reference["b"][m][0].double() - reference["a"][m][0].double() for m in MODES}
    e = x_delta["none"] - t_delta["none"]
    report["paired_adapter_effect"] = {
        "baseline": mlp.difference(torch, e, t_delta["none"]),
        "interventions": {m: {
            "native_reference_row": vector_scores(torch, e, x_delta["none"] - x_delta[m]),
            "reference_native_row": vector_scores(torch, e, t_delta[m] - t_delta["none"])}
            for m in ("target", "future")}}


def measure(args, report):
    config = fp.preflight(args.model_dir, args.params, report)
    torch = split.guarded()
    prior = scale.frozen_receipt()
    tapped = json.loads(mlp.LOCK.read_bytes())
    fp.require(prior["ptd"] == tapped["ptd"], "unknown_tapped_sidecars")
    split.phase(report, "original_native_replay")
    packed = scale.read_artifact(args.tapped_dir, tapped, executed=True)
    native_a, raw = mlp.native_trace(torch, args.tapped_dir, tapped)
    with torch.no_grad():
        ref = prepare(torch, args, config, packed, raw, report)
    gc.collect()
    split.phase(report, "new_packed_program_audit")
    emitted = scale.read_artifact(args.artifact_dir, report, executed=True)
    fp.require(emitted == packed and report["ptd"] == prior["ptd"],
               "intervention_changed_ordered_packed_payload_or_sidecar")
    fp.require(fp.max_error(native_a, ref["a"]["none"][0]) == tapped["aligned_final_logits_max_abs"]["a"],
               "native_a_and_reference_original_max_drift")
    report.update(unchanged_ordered_packed_calls=len(emitted), unchanged_sidecars=True, false_mask_distinct_replacement_controls=True)
    split.phase(report, "native_intervention_replays")
    native = replay(torch, args, report, prior, ref["a"]["none"][1], raw)
    for arm in ("a", "b"):
        fp.require(fp.max_error(native[arm]["none"][0], ref[arm]["none"][0]) == tapped["aligned_final_logits_max_abs"][arm],
                   "native_and_reference_original_max_drift")
    characterize(torch, native, ref, report)
    report.update(status="observed", phase="complete", prefix_length=LENGTH, patch_token_index=TARGET,
                  future_control_index=FUTURE, repeatability_rms_floor=RESPONSE_FLOOR)


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--worker":
        try:
            head = sys.stdin.buffer.readline(4096)
            raw = sys.stdin.buffer.read(RAW_BYTES + 1)
            sys.stdout.buffer.write(worker(Path(sys.argv[2]), json.loads(head), raw))
        except Exception as error:
            print((error.args[0] if type(error) is host.ProbeError else type(error).__name__), file=sys.stderr)
            return 1
        return 0
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("model-dir", "params", "tapped-dir", "artifact-dir", "receipt"):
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
