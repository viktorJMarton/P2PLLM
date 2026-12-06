"""Measure forward/reverse residual row-2 exchange in exact R block-9 Linux attention."""

import argparse
import json
from pathlib import Path
import sys
import tempfile
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import qwen_cached_attention_cross as cross
from tools import qwen_r_mlp_control as r

cache, fp, base = r.cache, r.fp, r.base
LAYER, ROW = 9, 2
RUN = "goal-qwen-r-attention-seed-20261206"
MODES = ("cached", "uncached")


def read_native(torch, directory, recorded, mode):
    pin = recorded["artifact_pins"]["tapped_" + mode]
    spec = dict(pin, arm="a", cache=mode == "cached")
    logits, traces = r.prior.split(r.holdout.invoke("cached_trace", directory, spec, heldout=True))
    fp.require(logits[:r.prior.CROPS] == logits[r.prior.CROPS:] and traces[0] == traces[1]
               and r.prior.digest(logits[:r.prior.CROPS]) == recorded["hashes"][mode]["logits_sha256"]
               and r.prior.digest(traces[0]) == recorded["hashes"][mode]["trace_sha256"],
               "R_trace_changed")
    taps = r.prior.trace_tensor(torch, traces[0])
    pairs = cache.packed.read_artifact(directory, pin, executed=True,
                                       token_count=1 if mode == "cached" else cache.ROWS)
    fp.require(len(pairs) == 196, "unexpected_archived_weight_count")
    return taps[2*LAYER-1].clone(), taps[2*LAYER].clone(), pairs[7*LAYER:7*LAYER+4], pin


def exchange(x, donor):
    out = x.clone()
    out[:, ROW:ROW+1] = donor[:, ROW:ROW+1]
    return out


def evaluate(torch, g, x, mode):
    from executorch.examples.models.llama.attention import KVCache

    qkv, out, core, norms, rope = g
    n = cache.ROWS
    norm = norms[0](x)
    row_route = mode == "cached"
    if row_route:
        parts = [qkv[1](norm[:, i:i+1].contiguous()) for i in range(n)]
        proj = [torch.cat(a, dim=1) for a in zip(*parts, strict=True)]
    else:
        proj = qkv[n](norm)
    q, k, v = (t.reshape(1, n, -1, 128) for t in proj)
    q, k = rope(norms[1](q), norms[2](k), *rope.get_freqs(None, n))
    q, k, v = (t.transpose(1, 2).contiguous() for t in (q, k, v))
    mask = torch.ones(n, n, dtype=torch.bool).tril()

    def flatten(t):
        return t.transpose(1, 2).reshape(1, -1, 2048).contiguous()

    if not row_route:
        y, = core["batch5"](q, k.repeat_interleave(2, 1), v.repeat_interleave(2, 1), mask)
        z, = out[n](flatten(y))
        return x + z

    kv = KVCache(1, cross.CAPACITY, 8, 128, False)
    residuals = []
    for i in range(n):
        ks, vs = kv.update(torch.tensor([i]), k[:, :, i:i+1], v[:, :, i:i+1])
        causal = torch.nn.functional.pad(mask[i:i+1], (0, cross.CAPACITY-n), value=False)
        y, = core["row16"](q[:, :, i:i+1].contiguous(), ks.repeat_interleave(2, 1),
                           vs.repeat_interleave(2, 1), causal)
        z, = out[1](flatten(y))
        residuals.append(x[:, i:i+1] + z)
    return torch.cat(residuals, dim=1)


def measure(args, report):
    args.config = fp.preflight(args.model_dir, args.params, report)
    torch = base.guarded()
    recorded = json.loads(r.PIN.read_bytes())
    inputs, native, pairs, pins, natural = {}, {}, {}, {}, {}
    metric = cross.proj.metric
    with torch.no_grad(), tempfile.TemporaryDirectory(prefix="qwen-r-attention-") as tmp:
        for mode in MODES:
            base.phase(report, "native_" + mode)
            directory = getattr(args, "traced_" + mode)
            inputs[mode], native[mode], pairs[mode], pins[mode] = read_native(torch, directory, recorded, mode)
        fp.require(pairs["cached"] == pairs["uncached"], "archived_block9_packed_pairs_differ")
        report["native_input_gap"] = metric(torch, *inputs.values())
        report["native_output_gap"] = metric(torch, *native.values())
        for row in (3, 4):
            fp.require(report["native_output_gap"]["row_max"][row] ==
                       recorded["first_crossings"]["max_abs"][row]["value"], "R_block9_anchor_changed")
        base.phase(report, "verify_compact_replay")
        geometry = cross.geometry(torch, args, report, pins["cached"], Path(tmp), layer=LAYER)
        for mode in MODES:
            x = inputs[mode]
            natural[mode] = evaluate(torch, geometry, x, mode)
            sham = evaluate(torch, geometry, exchange(x, x), mode)
            fp.require(torch.equal(sham, natural[mode]), "identity_sham_changed")
        report["native_replay_error"] = {
            k: metric(torch, natural[k], native[k]) for k in MODES}
        fp.require(all(v["max"] <= r.MATCH for v in report["native_replay_error"].values()),
                   "compact_native_replay_out_of_tolerance")
        report["identity_shams_bitwise"] = True
        base.phase(report, "exchange_row_2")
        report["row_2_exchange"] = {}
        for src, dst in (MODES, MODES[::-1]):
            changed = evaluate(torch, geometry, exchange(inputs[src], inputs[dst]), src)
            fp.require(torch.equal(changed[:, :ROW], natural[src][:, :ROW]), "causal_earlier_rows_changed")
            diff = changed.double() - natural[src].double()
            target = native[dst].double() - native[src].double()
            report["row_2_exchange"][f"{src}_toward_{dst}"] = {
                "earlier_rows_bitwise": True,
                "change": metric(torch, diff, torch.zeros_like(diff)),
                "later_signed_error": metric(torch, diff[:, ROW+1:], target[:, ROW+1:]),
                "later_remaining_gap": metric(torch, changed[:, ROW+1:], native[dst][:, ROW+1:]),
            }
    report.update(status="observed", phase="complete")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("model-dir", "params", "traced-uncached", "traced-cached", "receipt"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    report = dict(run_id=RUN, status="failed", phase="validation", layer=LAYER, row=ROW,
                  arm="a", fixed_native_binding_max=r.MATCH, android_exercised=False)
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
