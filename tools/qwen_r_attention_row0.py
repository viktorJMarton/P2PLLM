"""Diagnose compact replay row-0 error with actual uncached R block-9 taps."""

import argparse
import gc
import json
from pathlib import Path
import tempfile
import sys
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import qwen_r_attention_seed as seed

r, cross, base, fp, cache = seed.r, seed.cross, seed.base, seed.fp, seed.cache
holdout, prior = r.holdout, r.prior
LAYER = seed.LAYER
RUN = "goal-qwen-r-attention-row0-20261206"
LOCK = prior.EVIDENCE / "qwen-r-attention-seed-20261206.json"


def verify_new_taps(torch, directory, report, recorded, native):
    spec = {"arm": "a", "pte": report["pte"], "side": report["ptd"]["a"]}
    def invoke():
        return holdout.invoke("uncached_taps", directory, spec, heldout=True)
    raw = invoke()
    fp.require(raw == invoke() and raw[:len(raw)//2] == raw[len(raw)//2:],
               "new_tap_reopen_or_duplicate_changed")
    logits, (actual, _) = holdout.unpack(torch, raw)
    fp.require(prior.digest(logits[:prior.CROPS]) == recorded["hashes"]["uncached"]["logits_sha256"],
               "new_taps_changed_original_R_logits")
    incoming, residual = native
    fp.require(torch.equal(actual["incoming"], incoming) and torch.equal(actual["residual"], residual),
               "new_taps_changed_archived_boundaries")
    fp.require(torch.equal(actual["mask"], torch.ones(cache.ROWS, cache.ROWS, dtype=torch.bool).tril()),
               "new_taps_mask_changed")
    report.update(fresh_taps_and_duplicate_bitwise=True, native_boundaries_and_logits_bitwise=True,
                  tapped_wire_sha256=prior.digest(raw))
    return actual


def stages(torch, g, a, report):
    qkv, out, core, norms, rope = g
    n = cache.ROWS
    q, k, v = (s.reshape(1, n, -1, 128) for s in qkv[n](norms[0](a["incoming"])))
    q, k = rope(norms[1](q), norms[2](k), *rope.get_freqs(None, n))
    q, k, v = (x.transpose(1, 2).contiguous() for x in (q, k, v))
    k, v = (x.repeat_interleave(2, 1).contiguous() for x in (k, v))

    def pre_o(q, k, v):
        y, = core["batch5"](q, k, v, a["mask"])
        return y.transpose(1, 2).reshape(1, n, 2048).contiguous()

    compact = pre_o(q, k, v)
    native_sdpa = pre_o(a["q"], a["k"], a["v"])
    compact_projected, = out[n](compact)
    native_projected, = out[n](a["pre_o"])
    m = lambda x, y: cross.proj.metric(torch, x, y)
    report["projection_inputs"] = {
        mark: m(x.transpose(1, 2).reshape(1, n, -1), a[mark].transpose(1, 2).reshape(1, n, -1))
        for mark, x in zip(("q", "k", "v"), (q, k, v), strict=True)}
    report["stage_errors"] = {
        "compact_pre_o_vs_native": m(compact, a["pre_o"]),
        "native_sdpa_inputs_replayed_pre_o": m(native_sdpa, a["pre_o"]),
        "compact_o_vs_native": m(compact_projected, a["o"]),
        "native_pre_o_replayed_o": m(native_projected, a["o"]),
        "native_o_plus_residual_input": m(a["incoming"] + a["o"], a["residual"]),
        "compact_o_plus_residual_input": m(a["incoming"] + compact_projected, a["residual"]),
    }
    return report["stage_errors"]["compact_o_plus_residual_input"]


def measure(args, report):
    args.config = fp.preflight(args.model_dir, args.params, report)
    torch = base.guarded()
    recorded = json.loads(r.PIN.read_bytes())
    frozen = json.loads(LOCK.read_bytes())
    reference = recorded["artifact_pins"]["original_uncached"]
    with torch.no_grad(), tempfile.TemporaryDirectory(prefix="qwen-r-row0-") as tmp:
        root = Path(tmp)
        stage = root / "tapped"
        stage.mkdir(mode=0o700)
        base.phase(report, "export_block_9_uncached_attention_taps")
        graph, _, arms = cache.packed.capture(torch, args.config, args.model_dir, report)
        tapped = holdout.tap.append(graph, report, layer=LAYER)
        base.lower_packed(torch, tapped, stage, report, arms)
        del graph, tapped, arms
        gc.collect()
        base.phase(report, "check_executed_weights_and_sidecars")
        old_pairs = cache.packed.read_artifact(args.uncached_reference, reference,
                                               executed=True, token_count=cache.ROWS)
        new_pairs = cache.packed.read_artifact(stage, report, executed=True, token_count=cache.ROWS)
        fp.require(len(new_pairs) == 196 and new_pairs == old_pairs and report["ptd"] == reference["ptd"],
                   "new_taps_changed_executed_weights_or_sidecars")
        del old_pairs, new_pairs
        report["all_executed_packs_unchanged"] = 196
        base.phase(report, "verify_original_uncached_R_outputs")
        x, y, pairs, _ = seed.read_native(torch, args.traced_uncached, recorded, "uncached")
        actual = verify_new_taps(torch, stage, report, recorded, (x, y))
        base.phase(report, "compare_real_uncached_stages")
        packed = recorded["artifact_pins"]["tapped_cached"]
        g = cross.geometry(torch, args, report, packed, root, layer=LAYER)
        fp.require(report["replay_artifacts"] == frozen["replay_artifacts"],
                   "compact_replay_artifacts_changed")
        measured = stages(torch, g, actual, report)
        fp.require(measured == frozen["native_replay_error"]["uncached"]
                   and len(pairs) == 4, "uncached_compact_probe_anchor_changed")
    report.update(status="observed", phase="complete")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("model-dir", "params", "uncached-reference", "traced-uncached", "traced-cached", "receipt"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    report = dict(run_id=RUN, status="failed", phase="validation", layer=LAYER,
                  arm="a", route="uncached_only", android_exercised=False)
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
