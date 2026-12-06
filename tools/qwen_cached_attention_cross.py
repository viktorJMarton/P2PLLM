"""Cross exact layer-12 residuals with one-row/batch attention geometry on Linux."""

import argparse
import hashlib
import json
from pathlib import Path
import sys
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import qwen_cached_boundary_control as trace
from tools import qwen_first_projection_control as proj

fp, base, cache = trace.fp, trace.base, trace.cache
LAYER, STEP, CAPACITY = 12, 4, 16
A_TAP = 2 * LAYER
IN_TAP = A_TAP - 1
RUN = "goal-qwen-cache-attention-cross-20261206"
LOCK = trace.EVIDENCE / "qwen-cached-boundaries-20261206.json"
FLOOR = 0.0001
MATCH = 0.00005


def read_trace(torch, args, expected):
    traced_uncached = json.loads(trace.FULL_RECEIPT.read_text())
    cached = json.loads(trace.CACHE_RECEIPT.read_text())
    a, act = trace.traced_replay(args.traced_cached, expected, "a", True)
    b, ref = trace.traced_replay(args.traced_uncached, traced_uncached, "a", False)
    fp.require(trace.digest(a) == cached["cached_outputs_sha256"]["a"]
               and [trace.digest(t) for t in act] == expected["trace_sha256"]["cached"]["a"]
               and [trace.digest(t) for t in ref] == expected["trace_sha256"]["uncached"]["a"],
               "upstream_trace_bytes_changed")
    return {"cached": [trace.trace_tensor(torch, t) for t in act],
            "uncached": [trace.trace_tensor(torch, t) for t in ref]}


def layer_weights(torch, model_dir, config, *, layer=LAYER):
    from safetensors import safe_open
    from executorch.examples.models.llama.model_args import ModelArgs
    from executorch.examples.models.llama.norm import RMSNorm
    from executorch.examples.models.llama.rope import Rope

    args = ModelArgs(**config, max_seq_len=CAPACITY, max_context_len=CAPACITY,
                     max_batch_size=1, use_kv_cache=False, enable_dynamic_shape=False)
    fp.require(args.use_hf_rope and args.use_qk_norm and args.qk_norm_before_rope
               and not args.rms_norm_add_unit_offset and args.scale_query_by == 1
               and not args.use_attn_o_gate and not args.use_attn_o_norm and not args.use_q_gate,
               "unsupported_layer_attention_config")
    with safe_open(model_dir / "model.safetensors", framework="pt", device="cpu") as src:
        p = f"model.layers.{layer}."
        weights = [src.get_tensor(p + f"self_attn.{name}_proj.weight")
                   for name in ("q", "k", "v", "o")]
        normvecs = [src.get_tensor(p + "input_layernorm.weight"),
                    *[src.get_tensor(p + f"self_attn.{n}_norm.weight") for n in ("q", "k")]]
    fp.require([tuple(w.shape) for w in weights] == [(2048,1024),(1024,1024),(1024,1024),(1024,2048)]
               and [tuple(w.shape) for w in normvecs] == [(1024,), (128,), (128,)]
               and all(t.dtype == torch.bfloat16 and torch.isfinite(t).all().item()
                       for t in (*weights, *normvecs)), "unexpected_layer_weight_layout")
    norms = []
    for weight in normvecs:
        norm = RMSNorm(weight.numel(), eps=args.norm_eps, add_unit_offset=False)
        norm.load_state_dict({"weight": weight.float()}, strict=True)
        norms.append(norm.requires_grad_(False).eval())
    return weights, norms, Rope(args).eval()


def geometry(torch, args, report, expected, root, *, layer=LAYER):
    from executorch.exir import to_edge
    from executorch.runtime import Runtime

    normal = cache.packed.read_artifact(args.traced_cached, expected, executed=True, token_count=1)
    expected_projs = normal[layer*7:layer*7+4]
    fp.require(len(normal) == 196 and tuple((n,k) for n,k,_,_ in expected_projs)
               == ((2048,1024),(1024,1024),(1024,1024),(1024,2048)), "unexpected_layer_projection_sequence")

    def runtime(path):
        program = Runtime.get().load_program(path)
        method = program.load_method("forward")
        def run(*tensors):
            # Keep program lifetime tied to the method and copy reused output memory.
            if program is None: raise RuntimeError("unloaded_program")
            return tuple(t.clone() for t in method.execute(list(tensors)))
        return run

    def make(weight, names, n, key, pins):
        d = root/key
        d.mkdir()
        x = torch.zeros(1, n, weight[0].shape[1], dtype=torch.float32)
        graph = proj.project(torch, weight, x, names)
        _, _, keyed = proj.quantized_weights(torch, graph, names, with_keys=True)
        fp.require(tuple(keyed[name] for name in names) == pins, "replay_weights_do_not_match_layer")
        proj.emit(graph, d, names)
        pte = d/base.GRAPH
        item = base.artifact_digest(pte)
        emitted = cache.packed.read_artifact(d, {"pte":item}, executed=True, token_count=n,
                                             delegate_count=len(names))
        fp.require(emitted == pins, "emitted_replay_weight_bytes_do_not_match_layer")
        return runtime(pte), item

    w, norms, rope = layer_weights(torch, args.model_dir, args.config, layer=layer)
    qkv = {}; output = {}; cores = {}; artifact = {}
    for n in (1, cache.ROWS):
        qkv[n], artifact[f"qkv{n}"] = make(w[:3], ("q","k","v"), n, f"qkv{n}", expected_projs[:3])
        output[n], artifact[f"out{n}"] = make(w[3:], ("o",), n, f"out{n}", expected_projs[3:])

    class Core(torch.nn.Module):
        def forward(self,q,k,v,mask):
            return torch.nn.functional.scaled_dot_product_attention(q,k,v,attn_mask=mask,dropout_p=0.0)

    for name,qrows,keys in (("batch5",5,5),("row5",1,5),("row16",1,16)):
        cash=lambda n:torch.zeros(1,16,n,128)
        exp=torch.export.export(Core().eval(),(cash(qrows),cash(keys),cash(keys),
                                             torch.ones(qrows,keys,dtype=torch.bool)),strict=True)
        program=to_edge(exp).to_executorch()
        plan,=program._emitter_output.program.execution_plan
        fp.require(not plan.delegates, "unexpected_sdpa_backend")
        path=root/f"{name}.pte"
        with path.open("xb") as f: program.write_to_file(f)
        cores[name]=runtime(path)
        artifact[name]=base.artifact_digest(path)
    report[f"exact_cached_l{layer}_weight_pairs"] = 4
    report["replay_artifacts"]=artifact
    return qkv,output,cores,norms,rope


def metric(torch,a,b):
    e=(a.double()-b.double()).contiguous()
    return {"max_abs":float(e.abs().max()),"rms":float(e.square().mean().sqrt())}


def replay(torch,g,data,report):
    qkvmod, out, core, norms, rope = g
    from executorch.examples.models.llama.attention import KVCache

    report["isolated_static_indexed_cache_rows_equal_manual"] = True
    n=cache.ROWS
    f=rope.get_freqs(None,n)
    mask=torch.ones(n,n,dtype=torch.bool).tril()
    pad=lambda t,z:torch.nn.functional.pad(t,(0,0,0,z))
    for p,label in enumerate(("p","q")):
        variants={}
        context={arm:value[p][IN_TAP] for arm,value in data.items()}
        observed={arm:value[p][A_TAP][:,STEP:STEP+1] for arm,value in data.items()}
        rec={"observed_final_row_gap":metric(torch,observed["cached"],observed["uncached"]),
             "upstream_all_rows_gap":metric(torch,context["cached"],context["uncached"])}
        for src,arr in context.items():
            nrm=norms[0](arr)
            projected={}
            for project_rule in ("batch","row"):
                if project_rule=="batch":
                    qkv=qkvmod[n](nrm)
                else:
                    rows=[qkvmod[1](nrm[:,i:i+1].contiguous()) for i in range(n)]
                    qkv=tuple(torch.cat(t,dim=1) for t in zip(*rows,strict=True))
                projected[project_rule]=qkv
                q,k,v=(x.reshape(1,n,-1,128) for x in qkv)
                q,k=rope(norms[1](q),norms[2](k),*f)
                q,k,v=(t.transpose(1,2).contiguous() for t in (q,k,v))
                kv=KVCache(1,CAPACITY,8,128,False)
                for i in range(n):
                    ks,vs=kv.update(torch.tensor([i]),k[:,:,i:i+1],v[:,:,i:i+1])
                fp.require(torch.equal(ks,pad(k,CAPACITY-n)) and torch.equal(vs,pad(v,CAPACITY-n)),
                           "synthetic_indexed_cache_mismatch")
                k=k.repeat_interleave(2,dim=1).contiguous()
                v=v.repeat_interleave(2,dim=1).contiguous()
                qc=q[:,:,STEP:STEP+1].contiguous()
                # Five causal rows and eleven masked nonzero rows used to rule out an ignored mask.
                bad_k=pad(k,CAPACITY-n)
                bad_v=pad(v,CAPACITY-n)
                bad_k[:,:,n:]=11
                bad_v[:,:,n:]=13
                m=torch.nn.functional.pad(mask[STEP:STEP+1],(0,CAPACITY-n),value=False)
                batch,=core["batch5"](q,k,v,mask)
                row5,=core["row5"](qc,k,v,mask[STEP:STEP+1].contiguous())
                row16,=core["row16"](qc,pad(k,CAPACITY-n),pad(v,CAPACITY-n),m)
                noisy,=core["row16"](qc,bad_k,bad_v,m)
                bad_k[:,:,n:]=-17
                bad_v[:,:,n:]=19
                noisy2,=core["row16"](qc,bad_k,bad_v,m)
                def exact():
                    raw=qc.double()@k.double().transpose(-2,-1)/(128**.5)
                    return raw.softmax(dim=-1)@v.double()
                final=lambda t:t.transpose(1,2).reshape(1,-1,2048).contiguous()
                y0,y1,y2=[final(t) for t in (batch,row5,row16)]
                rec[f"{src}/{project_rule}"]={"batch_vs_row5_attention":metric(torch,y0[:,STEP:STEP+1],y1),
                        "row16_vs_row5_attention":metric(torch,y2,y1),
                        "perturbed_masked_tail":[metric(torch,row16,noisy),metric(torch,row16,noisy2)],
                        "row5_vs_fp64":metric(torch,row5,exact())}
                # Cross the O projection independently of attention geometry.
                for name,acts in (("batch5",y0),("row5",y1),("row16",y2)):
                    group=[]
                    for mode in ("batch","row"):
                        if mode=="row": result,=out[1](acts[:,-1:].contiguous())
                        elif name=="batch5": result,=out[n](acts)
                        else:
                            # O treats each row independently. Other four rows use
                            # the matching source's batch attention as nuisance rows.
                            paired=torch.cat((y0[:,:STEP],acts),dim=1)
                            result,=out[n](paired)
                        h=arr[:,STEP:STEP+1]+result[:,-1:]
                        key=(src,project_rule,name,mode)
                        variants[key]=h
                        rec["/".join(key)]={m:metric(torch,h,t) for m,t in observed.items()}
                fp.require(all(torch.isfinite(s).all().item() for s in (row5,row16,noisy,batch)), "nonfinite_attention")
            rec[f"{src}/identical_input_qkv_route_delta"]={
                name:metric(torch,u,v) for name,u,v in zip(("q","k","v"),
                    projected["batch"],projected["row"],strict=True)}
        pairs={}
        for src,proj_rule,geom,o in variants:
            orig=(src,proj_rule,geom,o)
            flips=((1,"row" if proj_rule=="batch" else "batch","projection_batch_geometry"),
                   (2,"row5","padded_mask_geometry") if geom=="row16" else (2,"row16","padded_mask_geometry"),
                   (2,"row5","query_batch_geometry") if geom=="batch5" else (2,"batch5","query_batch_geometry"),
                   (3,"row" if o=="batch" else "batch","out_batch_geometry"))
            for idx,value,label2 in flips:
                new=list(orig); new[idx]=value; new=tuple(new)
                if label2=="padded_mask_geometry" and geom=="batch5": continue
                if label2=="query_batch_geometry" and geom=="row16": continue
                if new in variants:
                    key="|".join(sorted(("/".join(orig),"/".join(new))))
                    pairs[(label2,key)]=metric(torch,variants[orig],variants[new])
            new=("uncached" if src=="cached" else "cached",proj_rule,geom,o)
            key="|".join(sorted(("/".join(orig),"/".join(new))))
            pairs[("upstream_residual",key)]=metric(torch,variants[orig],variants[new])
        rec["cross_family_peak"]={label2:max(v["max_abs"] for (label3,_),v in pairs.items() if label3==label2)
                                    for label2 in sorted({label3 for label3,_ in pairs})}
        u=("uncached","batch","batch5","batch")
        c=("cached","row","row16","row")
        rec["standard_modes_delta"]=metric(torch,variants[u],variants[c])
        uc=("cached","batch","batch5","batch")
        cu=("uncached","row","row16","row")
        impl_given_uncached=variants[cu]-variants[u]
        impl_given_cached=variants[c]-variants[uc]
        rec["intersection_of_standard_mode_and_source"]=metric(torch,impl_given_cached,impl_given_uncached)
        rec["same_input_standard_geometry_delta"]={
            "uncached_source":metric(torch,variants[cu],variants[u]),
            "cached_source":metric(torch,variants[c],variants[uc])}
        rec["same_geometry_upstream_step"]={
            "uncached_geometry":metric(torch,variants[uc],variants[u]),
            "cached_geometry":metric(torch,variants[c],variants[cu])}
        rec["standard_mode_matches_reference"]={"cached":rec["/".join(c)]["cached"]["max_abs"]<=MATCH,
                                                 "uncached":rec["/".join(u)]["uncached"]["max_abs"]<=MATCH}
        report[label]=rec
    fp.require(report["p"]["observed_final_row_gap"]["max_abs"]>=FLOOR, "original_gap_control_lost")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ("model-dir","params","traced-cached","traced-uncached","artifact-dir","receipt"):
        parser.add_argument("--"+key,type=Path,required=True)
    args=parser.parse_args()
    report={"run_id":RUN,"status":"failed","phase":"validation","layer_zero_based":LAYER,
            "token_zero_based":STEP,"synthetic_inputs_only":True,"android_exercised":False,
            "matching_only_diagnostic_abs":MATCH}
    with args.receipt.open("x",encoding="utf-8") as file:
        try:
            expected=json.loads(LOCK.read_text())
            args.config=fp.preflight(args.model_dir,args.params,report)
            args.artifact_dir.mkdir(mode=0o700)
            base.phase(report,"read_original_taps")
            torch=base.guarded()
            with torch.no_grad():
                d=read_trace(torch,args,expected)
                base.phase(report,"export_verified_local_geometry")
                g=geometry(torch,args,report,expected,args.artifact_dir)
                base.phase(report,"cross_local_geometry")
                replay(torch,g,d,report)
            report.update(status="observed",phase="complete")
        except Exception as error:
            report["reason"]=error.args[0] if type(error) is base.host.ProbeError else type(error).__name__
            report["probe_location"]=[f"{Path(f.filename).name}:{f.lineno}"
                    for f in traceback.extract_tb(error.__traceback__)[-5:]]
        json.dump(report,file,indent=2,sort_keys=True)
        file.write("\n")
    return int(report["status"]!="observed")
if __name__=="__main__":
    raise SystemExit(main())
