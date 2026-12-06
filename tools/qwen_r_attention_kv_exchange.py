"""Measure signed local R block-9 K/V slot-2 effects on native inputs."""

import argparse
import json
from pathlib import Path
import tempfile
import sys
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import qwen_r_attention_witness as witness

c, u, base, fp, cache, prior = witness.c, witness.u, witness.base, witness.fp, witness.cache, witness.prior
ROW = u.seed.ROW
STAGES = ("pre_o", "o", "residual")
MODES = ("cached", "uncached")
RUN = "goal-qwen-r-attention-kv-exchange-20261206"


def native_tapes(torch, args, report):
    result = {}
    for mode in MODES:
        path = getattr(args, mode + "_witness")
        pin = witness.pinned(mode)
        witness.validate_emission(path, pin)
        if mode == "cached":
            payload = c.invoke(path, pin)
            decode = c.unpack
        else:
            spec = {"arm": "a", "pte": pin["pte"], "side": pin["ptd"]["a"]}
            payload = u.holdout.invoke("uncached_taps", path, spec, heldout=True)
            decode = u.holdout.unpack
        fp.require(prior.digest(payload) == pin["tapped_wire_sha256"], "pinned_native_operand_tape_changed")
        _, data = decode(torch, payload)
        result[mode] = data if mode == "cached" else data[0]
    report["pinned_native_tapes_reproduced"] = True
    return result


def native_values(torch, modes):
    current = {}
    for key in ("k", "v"):
        cached = modes["cached"]
        one = cached[ROW][key][:, :, ROW:ROW+1].contiguous()
        full = modes["uncached"][key][:, :, ROW:ROW+1].contiguous()
        for x in (one, full):
            fp.require(torch.equal(x[:, ::2], x[:, 1::2]), "expanded_gqa_head_pairs_changed")
        fp.require(all(torch.equal(one, a[key][:, :, ROW:ROW+1]) for a in cached[ROW:]),
                   "cached_slot_two_drift")
        current[key] = {"cached": one, "uncached": full}
    return current


def edited(x, t, value):
    out = x.clone()
    out[:, :, t:t+1] = value
    return out


def attention(torch, core, mode, a, args):
    qkv = [args.get(name, a[name]) for name in ("q", "k", "v")]
    y, = core[mode](*qkv, a["mask"])
    return y.transpose(1, 2).reshape(1, qkv[0].shape[-2], 2048).contiguous()


def audit_masks(torch, geometry, payloads):
    _, _, core, _, _ = geometry
    uncached = payloads["uncached"]
    expected = torch.ones(cache.ROWS, cache.ROWS, dtype=torch.bool).tril()
    fp.require(torch.equal(expected, uncached["mask"]), "uncached_mask_changed")
    for mode in MODES:
        for i in range(cache.ROWS):
            if mode == "cached":
                a = payloads[mode][i]
                fp.require(torch.equal(a["mask"], c.expected_mask(torch, i)), "cached_mask_changed")
                shape = "row16"
            else:
                a = dict(uncached, q=uncached["q"][:, :, i:i+1].contiguous(),
                         mask=uncached["mask"][i:i+1].contiguous())
                shape = "row5"
            natural = attention(torch, core, shape, a, {})
            for fv, fk in ((-13, 11), (19, -17)):
                noisy_k, noisy_v = a["k"].clone(), a["v"].clone()
                noisy_k[:, :, i+1:] = fk
                noisy_v[:, :, i+1:] = fv
                fp.require(torch.equal(natural, attention(torch, core, shape, a, {"k": noisy_k, "v": noisy_v})),
                           "masked_filler_changed_valid_query")


def stages(torch, g, mode, payloads, slot_values):
    _, o, core, _, _ = g

    def one(a, geometry, size):
        edit = {key: edited(a[key], ROW, value) for key, value in slot_values.items()}
        pre = attention(torch, core, geometry, a, edit)
        out, = o[size](pre)
        return {"pre_o": pre, "o": out, "residual": a["incoming"] + out}

    if mode == "uncached":
        return one(payloads[mode], "batch5", cache.ROWS)
    each = [one(a, "row16", 1) for a in payloads[mode]]
    return {stage: torch.cat([x[stage] for x in each], dim=1) for stage in STAGES}


def results(torch, perturb, ref):
    metric = u.cross.proj.metric
    rows = slice(ROW+1, None)
    a, b = perturb[:, rows], ref[:, rows]
    error = a - b
    denom = b.square().sum(dim=-1)[0]
    corr = (a*b).sum(dim=-1)[0]
    return {"change": metric(torch, perturb, torch.zeros_like(perturb)),
            "later_error": metric(torch, a, b),
            "later_signed_projection": [float(x/y) if float(y)>0 else None for x,y in zip(corr, denom, strict=True)],
            "later_error_rms": error.square().mean(dim=-1).sqrt()[0].tolist()}


def experiment(torch, g, tapes, report):
    values = native_values(torch, tapes)
    audit_masks(torch, g, tapes)
    baseline = {}
    for mode in MODES:
        real = {key: value[mode] for key, value in values.items()}
        natural = stages(torch, g, mode, tapes, {})
        sham = stages(torch, g, mode, tapes, real)
        for stage in STAGES:
            native = tapes[mode][stage] if mode == "uncached" else torch.cat(
                [a[stage] for a in tapes[mode]], dim=1)
            fp.require(torch.equal(natural[stage], sham[stage]) and torch.equal(natural[stage], native),
                       "native_stage_or_own_slot_sham_changed")
        baseline[mode] = natural
    report.update(native_stage_and_sham_match=True, two_masked_filler_controls=True,
                  stable_native_slot_two=True, swaps={})
    for src, dst in (MODES, MODES[::-1]):
        observed = {stage: baseline[dst][stage].double() - baseline[src][stage].double() for stage in STAGES}
        deltas = {}
        for label, keys in (("k_only", ("k",)), ("v_only", ("v",)), ("both", ("k", "v"))):
            swapped = stages(torch, g, src, tapes, {key: values[key][dst] for key in keys})
            fp.require(all(torch.equal(swapped[stage][:, :ROW], baseline[src][stage][:, :ROW])
                           for stage in STAGES), "donor_changed_earlier_rows")
            deltas[label] = {stage: swapped[stage].double() - baseline[src][stage].double() for stage in STAGES}
        deltas["interaction"] = {stage: deltas["both"][stage] - deltas["k_only"][stage] - deltas["v_only"][stage]
                                 for stage in STAGES}
        report["swaps"][f"{src}_toward_{dst}"] = {
            label: {stage: results(torch, val, observed[stage]) for stage, val in d.items()}
            for label, d in deltas.items()}
    for stage in STAGES:
        left, right = (baseline[mode][stage] for mode in MODES)
        report.setdefault("natural_recorded_gap", {})[stage] = u.cross.proj.metric(torch, left, right)


def measure(args, report):
    args.config = fp.preflight(args.model_dir, args.params, report)
    torch = base.guarded()
    prior_receipt = witness.pinned("cached")
    cached_boundary = json.loads(u.r.PIN.read_bytes())["artifact_pins"]["tapped_cached"]
    with torch.no_grad(), tempfile.TemporaryDirectory(prefix="qwen-r-kv-exchange-") as tmp:
        base.phase(report, "load_pinned_native_witnesses")
        tapes = native_tapes(torch, args, report)
        base.phase(report, "verify_exact_compact_shapes_and_packs")
        geometry = u.cross.geometry(torch, args, report, cached_boundary, Path(tmp), layer=u.LAYER)
        fp.require(report["replay_artifacts"] == prior_receipt["replay_artifacts"], "compact_artifacts_changed")
        base.phase(report, "verify_and_exchange_native_slot_two")
        experiment(torch, geometry, tapes, report)
    report.update(status="observed", phase="complete")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("model-dir", "params", "traced-cached", "cached-witness", "uncached-witness", "receipt"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    report = dict(run_id=RUN, status="failed", phase="validation", layer=u.LAYER, row=ROW,
                  arm="a", android_exercised=False, full_model_intervention=False)
    with args.receipt.open("x", encoding="utf-8") as file:
        try:
            measure(args, report)
        except Exception as error:
            report.update(reason=error.args[0] if type(error) is base.host.ProbeError else type(error).__name__,
                          location=[f"{Path(f.filename).name}:{f.lineno}"
                                    for f in traceback.extract_tb(error.__traceback__)[-5:]])
        json.dump(report, file, indent=2, sort_keys=True, allow_nan=False)
        file.write("\n")
    return int(report["status"] != "observed")


if __name__ == "__main__":
    raise SystemExit(main())
