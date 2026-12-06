"""Measure layer-12 packed O sensitivity to source-model int8 code transitions."""

import argparse
import json
from pathlib import Path
import sys
import tempfile
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import qwen_uncached_attention_taps as tap
from tools import qwen_first_mlp_control as mlp

cross, cache, fp, base, prior = tap.cross, tap.cache, tap.fp, tap.base, tap.prior
proj = cross.proj
N, POS = tap.N, 4
PIN = prior.EVIDENCE / "qwen-uncached-attention-taps-20261206.json"
RUN = "goal-qwen-attention-code-20261206"


def render_input(torch, a, qkv, core, norms, rope):
    q, k, v = [t.reshape(1, N, -1, 128) for t in qkv[N](norms[0](a["incoming"]))]
    q, k = rope(norms[1](q), norms[2](k), *rope.get_freqs(None, N))
    q, k, v = (t.transpose(1, 2).contiguous() for t in (q, k, v))
    k, v = (t.repeat_interleave(2, 1).contiguous() for t in (k, v))
    z, = core["batch5"](q, k, v, a["mask"])
    return z.transpose(1, 2).reshape(1, N, 2048).contiguous()


def measure(args, report):
    args.config = fp.preflight(args.model_dir, args.params, report)
    torch = base.guarded()
    prior_run = json.loads(PIN.read_bytes())
    spec = {"arm": "a", "pte": prior_run["pte"], "side": prior_run["ptd"]["a"]}
    logits, taps, trace_digest = tap.invoke(torch, args.traced_uncached, spec)
    baseline = cache.launch(args.uncached_reference, dict(cache.SIDE_ARTIFACTS, arm="a", kind="uncached"), N*2)
    fp.require(logits == baseline, "reference_original_logits_changed")
    report.update(tapped_input_pte=prior_run["pte"], two_prefix_trace_sha256=trace_digest)
    cached = json.loads(cross.LOCK.read_bytes())
    with torch.no_grad(), tempfile.TemporaryDirectory() as work:
        qkv, out, core, norms, rope = cross.geometry(torch, args, report, cached, Path(work))
        w, _, _ = cross.layer_weights(torch, args.model_dir, args.config)
        graph = proj.project(torch, w[-1:], torch.zeros(1, N, 2048), ("o",))
        packs, _, keyed = proj.quantized_weights(torch, graph, ("o",), with_keys=True)
        reference = cache.packed.read_artifact(args.traced_cached, cached, executed=True, token_count=1)[12*7+3]
        fp.require(keyed["o"] == reference, "oracle_weights_changed")
        matrix, _, scales = packs["o"]

        def runtime(x):
            y, = out[N](x.contiguous())
            return y

        records = {}
        for label, a in zip(("p", "q"), taps, strict=True):
            raw = a["pre_o"]
            altered = render_input(torch, a, qkv, core, norms, rope)
            y0, y1 = runtime(raw), runtime(altered)
            fp.require(torch.equal(y0, a["o"]), "tapped_o_not_reproduced")
            diff = (y1 - y0)[0, POS]
            actual_peak = float(diff.abs().max())
            fp.require(actual_peak == prior_run["comparisons"][label]["last_row"]["standalone_attention_and_o"]["max_abs"],
                       "prior_observed_jump_not_reproduced")
            natural = mlp.qparam_report(torch, raw, altered, proj.qd8_model)
            c0, s0, z0 = proj.qd8_model(torch, raw)
            c1, s1, z1 = proj.qd8_model(torch, altered)
            o0, _ = proj.grouped_oracle(torch, (c0, s0, z0), matrix, scales)
            o1, _ = proj.grouped_oracle(torch, (c1, s1, z1), matrix, scales)
            pred = (o1-o0)[0, POS]
            record = {"natural_codes": natural, "observed_last_row_peak": actual_peak,
                      "modeled_last_row_peak": float(pred.abs().max()),
                      "modeled_vs_actual_last_row": cross.metric(torch, pred, diff)}
            changed = (c1-c0)[0, POS]
            rows = changed.nonzero(as_tuple=True)[0]
            if len(rows) == 1 and int(changed[rows[0]].abs()) == 1:
                channel = int(rows[0])
                # Replace only the real changed coordinate, leaving all other
                # source coordinates and the runtime graph untouched.
                x = raw.clone()
                x[0, POS, channel] = altered[0, POS, channel]
                cx, sx, zx = proj.qd8_model(torch, x)
                d = cx-c0
                exact_swap = (torch.equal(sx,s0) and torch.equal(zx,z0) and int(d.count_nonzero())==1
                              and int(d[0,POS,channel]) == int(changed[channel]))
                record["natural_coordinate_swap"] = {"channel":channel, "exact_modeled_flip":exact_swap,
                    "code_count":int(d.count_nonzero()), "scale_stable":bool(torch.equal(sx,s0)),
                    "zero_stable":bool(torch.equal(zx,z0)),
                    "runtime_jump":cross.metric(torch,runtime(x)[0,POS],y0[0,POS])}
                inverse,_ = proj.qd8_qparams(torch,raw)
                u=raw[0,POS,channel]*inverse[0,POS,0]
                boundary=(u.floor()+.5)/inverse[0,POS,0]
                lower=upper=boundary
                for _ in range(8):
                    lower=torch.nextafter(lower,torch.tensor(float("-inf")))
                    upper=torch.nextafter(upper,torch.tensor(float("inf")))
                lo,hi=raw.clone(),raw.clone()
                lo[0,POS,channel]=lower
                hi[0,POS,channel]=upper
                lc,ls,lz=proj.qd8_model(torch,lo)
                hc,hs,hz=proj.qd8_model(torch,hi)
                code_diff=hc-lc
                bounded=bool(lower>raw[0,POS].min() and upper<raw[0,POS].max())
                isolated=(bounded and torch.equal(ls,hs) and torch.equal(lz,hz)
                          and int(code_diff.count_nonzero())==1 and int(code_diff[0,POS,channel])==1)
                record["bracket"]={"channel":channel,"eligible_non_extreme":bounded,
                    "one_code_model_not_runtime_readback":isolated}
                if isolated:
                    low,high=runtime(lo),runtime(hi)
                    delta=(high-low)[0,POS]
                    signed=delta*int(changed[channel])
                    column=matrix[:,channel].double()*scales.reshape(matrix.shape[0],-1)[:,channel//base.GROUP].double()
                    column*=float(ls[0,POS,0])
                    record["bracket"].update({"planned_flip_output":float(delta.abs().max()),
                       "neighbors_bitwise":bool(torch.equal(high[0,:POS],low[0,:POS])),
                       "vs_weight_column_prediction":cross.metric(torch,delta,column),
                       "signed_vs_actual_natural_jump":cross.metric(torch,signed,diff)})
            records[label] = record
    report.update(status="observed", comparisons=records)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("model-dir", "params", "uncached-reference", "traced-uncached", "traced-cached", "receipt"):
        parser.add_argument("--"+key, type=Path, required=True)
    args = parser.parse_args()
    report = {"run_id": RUN, "status": "failed", "android_exercised": False, "held_out_r_used": False}
    with args.receipt.open("x", encoding="utf-8") as file:
        try:
            measure(args, report)
        except Exception as error:
            report["reason"] = error.args[0] if type(error) is base.host.ProbeError else type(error).__name__
            report["location"] = [f.lineno for f in traceback.extract_tb(error.__traceback__)
                                  if Path(f.filename).name == Path(__file__).name]
        json.dump(report, file, indent=2, sort_keys=True)
        file.write("\n")
    return int(report["status"] != "observed")


if __name__ == "__main__":
    raise SystemExit(main())
