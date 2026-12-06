"""Replay pinned Qwen boundary outputs for the predeclared synthetic R or S."""

import argparse
import json
from pathlib import Path
import sys
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import qwen_attention_r_holdout as holdout

prior, cache, fp, base = holdout.prior, holdout.cache, holdout.fp, holdout.base
boundary = prior.boundaries
RUN = "goal-qwen-r-boundary-localization-20261206"
RUN_S = "goal-qwen-s-boundary-holdout-20261206"


def pins(receipt):
    data = json.loads(receipt.read_bytes())
    return {key: data[key] for key in ("pte", "ptd")}


def check_pair(tapped, plain):
    scores, traces = prior.split(tapped)
    fp.require(len(plain) == 2 * prior.CROPS and scores == plain, "taps_changed_original_R_logits")
    fp.require(scores[:prior.CROPS] == scores[prior.CROPS:] and traces[0] == traces[1],
               "duplicate_R_not_bitwise")
    return scores[:prior.CROPS], traces[0]


def measure(args, report):
    fp.preflight(args.model_dir, args.params, report)
    torch = base.guarded()
    original_cached = pins(prior.CACHE_RECEIPT)
    original_uncached = {k: cache.SIDE_ARTIFACTS[k] for k in ("pte", "ptd")}
    from tools import qwen_cached_attention_cross as cross

    tapped_cached, tapped_uncached = pins(cross.LOCK), pins(prior.FULL_RECEIPT)
    fp.require(all(p["ptd"] == cache.SIDE_ARTIFACTS["ptd"]
                   for p in (original_cached, original_uncached, tapped_cached, tapped_uncached)),
               "sidecar_pins_differ")
    output = {}
    for mode, traced, original, traced_pin, original_pin in (
        ("cached", args.traced_cached, args.cached_reference, tapped_cached, original_cached),
        ("uncached", args.traced_uncached, args.uncached_reference, tapped_uncached, original_uncached),
    ):
        base.phase(report, "replay_" + mode)
        # Existing trace worker dispatches on spec["cache"]; no export or graph mutation.
        spec = dict(traced_pin, arm="a", cache=mode == "cached")
        first = holdout.invoke("cached_trace", traced, spec, heldout=True, prefix=args.prefix)
        second = holdout.invoke("cached_trace", traced, spec, heldout=True, prefix=args.prefix)
        fp.require(first == second, "fresh_tapped_R_reopen_changed_" + mode)
        plain = holdout.invoke("plain", original, dict(original_pin, arm="a", kind=mode), heldout=True, prefix=args.prefix)
        output[mode] = check_pair(first, plain)
    base.phase(report, "compare_residuals")
    c, u = (prior.trace_tensor(torch, output[k][1]) for k in ("cached", "uncached"))
    rows = boundary.metrics(torch, c, u)
    control = json.loads((prior.EVIDENCE / "qwen-attention-r-holdout-20261206.json").read_bytes())
    incoming = cross.metric(torch, c[23], u[23])
    layer12 = cross.metric(torch, c[24][:, -1:], u[24][:, -1:])
    logits = cross.metric(torch, *(torch.frombuffer(bytearray(output[k][0]), dtype=torch.float32)
                                    for k in ("cached", "uncached")))
    if args.prefix == "r":
        fp.require((incoming, layer12, logits) ==
                   tuple(control[k] for k in ("r_incoming_gap", "r_full_residual_gap", "r_logit_gap")),
                   "published_R_anchor_changed")
        report["prior_R_anchors_reproduced"] = True
    else:
        locked = json.loads((prior.EVIDENCE / "qwen-r-boundaries-20261206.json").read_bytes())
        crossing = boundary.first_crossings(rows)
        first = lambda metrics: {k: [row["first_above"] if row else None for row in v]
                                 for k, v in metrics.items()}
        original = first(locked["first_crossings"])
        actual = first(crossing)
        fp.require(locked["artifact_pins"] == dict(tapped_cached=tapped_cached,
                   tapped_uncached=tapped_uncached, original_cached=original_cached,
                   original_uncached=original_uncached), "heldout_artifacts_differ_from_R")
        report["comparison_to_R"] = {
            "R_first_above_by_position": original,
            "same_first_above_by_position": {
                 key: [a == b for a, b in zip(original[key], actual[key], strict=True)]
                 for key in original},
            "same_complete_crossing_pattern": original == actual,
        }
    report.update(
        phase="complete", status="observed", fresh_tapped_reopen_bitwise=True,
        duplicate_R_bitwise=True, taps_preserve_original_logits_bitwise=True,
        artifact_pins=dict(tapped_cached=tapped_cached,
        tapped_uncached=tapped_uncached, original_cached=original_cached,
        original_uncached=original_uncached),
        hashes={k: {"logits_sha256": prior.digest(v[0]), "trace_sha256": prior.digest(v[1])}
                for k, v in output.items()},
        first_crossings=boundary.first_crossings(rows),
        early_boundaries=rows[:6],
        final_position_trajectory=[{"tap": r["tap"], **{k: r[k][-1] for k in ("max_abs", "rms", "scaled_rms")}}
                                   for r in rows],
        incoming_layer12_gap=incoming, post_attention_layer12_last_row_gap=layer12, logits_gap=logits,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("model-dir", "params", "uncached-reference", "cached-reference",
                 "traced-uncached", "traced-cached", "receipt"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--prefix", choices=tuple(holdout.PREDECLARED), default="r")
    args = parser.parse_args()
    report = {"run_id": RUN if args.prefix == "r" else RUN_S, "status": "failed", "phase": "validation", "arm": "a",
              "synthetic_R" if args.prefix == "r" else "synthetic_S": holdout.PREDECLARED[args.prefix], "tap_count": boundary.BOUNDARIES, "android_exercised": False,
              "triage_only": {"max_abs": boundary.ABSOLUTE_THRESHOLD,
                              "scaled_rms": boundary.SCALED_RMS_THRESHOLD}}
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
