"""Blind synthetic R check of the layer-12 packed-O threshold hypothesis."""
import argparse
import json
from math import prod
from pathlib import Path
import subprocess
import sys
import tempfile
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools import qwen_attention_code_control as control

tap, prior, cache = control.tap, control.prior, control.cache
base, fp, cross, proj = control.base, control.fp, control.cross, control.proj
RUN="goal-qwen-attention-r-holdout-20261206"
R=(117,17,1206,32,741)
S=(17,117,1206,32,741)
PREDECLARED={"r":R,"s":S}
N=cache.ROWS
SIGNAL=0.001
REPLAY_TOL=5e-5
CODE_TOL=5e-5
CODE_LOCK=prior.EVIDENCE/"qwen-attention-code-20261206.json"


def worker(directory,spec):
    # This preset is internal and synthetic, not an arbitrary prompt input.
    # Duplicating it keeps the frozen worker wire format and checks context rewrite.
    kind=spec.pop("path_kind")
    if spec.pop("heldout"):
        prefix=PREDECLARED[spec.pop("prefix","r")]
        cache.PREFIXES=(prefix,prefix)
    if kind=="uncached_taps":
        return tap.worker(directory,spec)
    if kind=="cached_trace":
        return prior.worker(directory,spec)
    return cache.worker(directory,spec)


def invoke(kind,directory,spec,*,heldout=False,prefix="r"):
    fp.require(prefix in PREDECLARED and (heldout or prefix=="r"),"invalid_prespecified_prefix")
    request=dict(spec,path_kind=kind,heldout=heldout,prefix=prefix)
    r=subprocess.run([sys.executable,"-I","-B",str(Path(__file__).resolve()),"--worker",str(directory)],
                     input=json.dumps(request).encode(),capture_output=True,timeout=110)
    fp.require(r.returncode==0,"holdout_worker_failed_"+kind)
    return r.stdout


def unpack(torch, raw):
    record=prior.CROPS+sum(prod(s)*(1 if k=="mask" else 4) for k,s in zip(tap.LABELS,tap.SHAPES,strict=True))
    fp.require(len(raw)==record*2,"bad_uncached_tap_wire_size")
    logits=[]
    rows=[]
    for i in range(2):
        cursor=i*record
        logits.append(raw[cursor:cursor+prior.CROPS])
        cursor+=prior.CROPS
        row={}
        for name,shape in zip(tap.LABELS,tap.SHAPES,strict=True):
            end=cursor+prod(shape)*(1 if name=="mask" else 4)
            row[name]=torch.frombuffer(bytearray(raw[cursor:end]),dtype=torch.bool if name=="mask" else torch.float32).reshape(shape)
            cursor=end
        rows.append(row)
    return b"".join(logits),rows


def measure(args,report):
    args.config=fp.preflight(args.model_dir,args.params,report)
    torch=base.guarded()
    tp=json.loads(control.PIN.read_bytes())
    ct=json.loads(cross.LOCK.read_bytes())
    cb=json.loads(prior.CACHE_RECEIPT.read_bytes())
    prior_codes=json.loads(CODE_LOCK.read_bytes())
    ts={"arm":"a","pte":tp["pte"],"side":tp["ptd"]["a"]}
    cs={"arm":"a","pte":ct["pte"],"ptd":ct["ptd"],"cache":True}
    plain_cached={"arm":"a","pte":cb["pte"],"ptd":cb["ptd"],"kind":"cached"}
    plain_uncached=dict(cache.SIDE_ARTIFACTS,arm="a",kind="uncached")
    base.phase(report,"reproduce_frozen_PQ_before_holdout")
    old=invoke("uncached_taps",args.traced_uncached,ts)
    fp.require(prior.digest(old)==prior_codes["two_prefix_trace_sha256"],"frozen_pq_taps_changed")
    fresh=invoke("uncached_taps",args.traced_uncached,ts,heldout=True)
    pu,rows=unpack(torch,old)
    u,rr=unpack(torch,fresh)
    c,raw=prior.split(invoke("cached_trace",args.traced_cached,cs,heldout=True))
    fp.require(raw[0]==raw[1] and u[:prior.CROPS]==u[prior.CROPS:]
               and fresh[:len(fresh)//2]==fresh[len(fresh)//2:] and c[:prior.CROPS]==c[prior.CROPS:],
               "repeat_R_not_bitwise")
    base.phase(report,"verify_original_holdout_logits")
    fp.require(u==invoke("plain",args.uncached_reference,plain_uncached,heldout=True)
               and c==invoke("plain",args.cached_reference,plain_cached,heldout=True),
               "R_taps_changed_logits")
    cached=prior.trace_tensor(torch,raw[0])
    base.phase(report,"evaluate_holdout_without_refitting")
    with torch.no_grad(),tempfile.TemporaryDirectory() as d:
        qkv,out,core,norms,rope=cross.geometry(torch,args,report,ct,Path(d))
        ws,_,_=cross.layer_weights(torch,args.model_dir,args.config)
        graph=proj.project(torch,ws[-1:],torch.zeros(1,N,2048),("o",))
        packs,_,keyed=proj.quantized_weights(torch,graph,("o",),with_keys=True)
        reference=cache.packed.read_artifact(args.traced_cached,ct,executed=True,token_count=1)[12*7+3]
        fp.require(keyed["o"]==reference,"oracle_O_bytes_changed")
        matrix,_,scales=packs["o"]
        rec={}
        for label,a in zip(("p","q","r"),(*rows,rr[0]),strict=True):
            alt=control.render_input(torch,a,qkv,core,norms,rope)
            full,=out[N](a["pre_o"].contiguous())
            reconstructed,=out[N](alt.contiguous())
            fp.require(torch.equal(full,a["o"]),"actual_O_replay_changed")
            diff=(reconstructed-full)[0,-1]
            peak=float(diff.abs().max())
            if label!="r":
                fp.require(peak==prior_codes["comparisons"][label]["observed_last_row_peak"],"frozen_pq_jump_changed")
            q0,q1=(proj.qd8_model(torch,z) for z in (a["pre_o"],alt))
            pred0,_=proj.grouped_oracle(torch,q0,matrix,scales)
            pred1,_=proj.grouped_oracle(torch,q1,matrix,scales)
            err=cross.metric(torch,(pred1-pred0)[0,-1],diff)
            rec[label]={"standalone_O_mismatch":peak,
                        "modeled_last_row_code_changes":int((q1[0]-q0[0])[0,-1].count_nonzero()),
                        "code_oracle_max_error":err["max_abs"]}
        full_gap=cross.metric(torch,cached[24][:,-1:],rr[0]["residual"][:,-1:])
        input_gap=cross.metric(torch,cached[23],rr[0]["incoming"])
        r=rec["r"]
        outcome=("below_floor_no_transfer_claim" if min(r["standalone_O_mismatch"],full_gap["max_abs"]) < SIGNAL
                 else "high_signal_consistent" if r["code_oracle_max_error"]<=CODE_TOL
                       and r["modeled_last_row_code_changes"]>0 else "high_signal_failed")
        cf=torch.frombuffer(bytearray(c[:prior.CROPS]),dtype=torch.float32)
        uf=torch.frombuffer(bytearray(u[:prior.CROPS]),dtype=torch.float32)
        report.update(status="observed",phase="complete",controls=rec,r_full_residual_gap=full_gap,
                      r_incoming_gap=input_gap,r_logit_gap=cross.metric(torch,cf,uf),
                      original_logits_bitwise=True,r_replay_bitwise=True,frozen_result=outcome,
                      repeat_reconstruction_gate=REPLAY_TOL)


def main():
    if len(sys.argv)>1 and sys.argv[1]=="--worker":
        try: sys.stdout.buffer.write(worker(Path(sys.argv[2]),json.load(sys.stdin)))
        except Exception as e:
            print(type(e).__name__,file=sys.stderr)
            return 1
        return 0
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("model-dir","params","uncached-reference","cached-reference","traced-uncached","traced-cached","receipt"):
        p.add_argument("--"+name,required=True,type=Path)
    a=p.parse_args()
    report={"run_id":RUN,"status":"failed","synthetic_R":R,"diagnostic_max_abs":SIGNAL,
            "diagnostic_code_error":CODE_TOL,"android_exercised":False}
    with a.receipt.open("x",encoding="utf-8") as file:
        try: measure(a,report)
        except Exception as e:
            report.update(reason=e.args[0] if type(e) is base.host.ProbeError else type(e).__name__,
                          location=[f.lineno for f in traceback.extract_tb(e.__traceback__)
                                    if Path(f.filename).name==Path(__file__).name])
        json.dump(report,file,indent=2,sort_keys=True)
        file.write("\n")
    return int(report["status"]!="observed")


if __name__=="__main__":
    raise SystemExit(main())
