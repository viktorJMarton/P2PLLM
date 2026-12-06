"""Reproduce the two pinned synthetic R block-9 operand artifacts, serially."""

import argparse
import gc
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import qwen_r_cached_attention_row0 as c
from tools import qwen_r_attention_row0 as u

base, fp, cache, prior = u.base, u.fp, u.cache, u.prior
RECEIPTS = {
    "cached": prior.EVIDENCE / "qwen-r-cached-attention-row0-20261206.json",
    "uncached": prior.EVIDENCE / "qwen-r-attention-row0-20261206.json",
}


def pinned(mode):
    p = json.loads(RECEIPTS[mode].read_bytes())
    fp.require(p["status"] == "observed" and p["arm"] == "a" and
               p["layer"] == u.LAYER and p["all_executed_packs_unchanged"] == 196 and
               p["route"] == mode + "_only", "unverified_operand_artifact")
    return p


def check_pins(expected, graph, sidecars):
    fp.require(graph == expected["pte"] and sidecars == expected["ptd"],
               "native_operand_artifact_commitments_changed")


def validate_emission(path, expected):
    sidecars = {"a": path / base.SIDE, "b": path / "changed" / base.SIDE}
    check_pins(expected, base.artifact_digest(path / base.GRAPH),
               {arm: base.artifact_digest(p) for arm, p in sidecars.items()})


def emit(args):
    report = {}
    config = fp.preflight(args.model_dir, args.params, report)
    torch = base.guarded()
    target = args.artifact_dir
    target.mkdir(mode=0o700)
    with torch.no_grad():
        if args.route == "cached":
            cache.emit(torch, args.model_dir, config, target, report,
                       transform=lambda graph: u.holdout.tap.append(
                           graph, report, layer=u.LAYER, token_count=1, shapes=c.SHAPES))
        else:
            graph, _, arms = cache.packed.capture(torch, config, args.model_dir, report)
            tapped = u.holdout.tap.append(graph, report, layer=u.LAYER)
            base.lower_packed(torch, tapped, target, report, arms)
            del graph, tapped, arms
        gc.collect()
        check_pins(pinned(args.route), report["pte"], report["ptd"])
    print("verified_" + args.route + "_operand_artifact")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--route", choices=tuple(RECEIPTS), required=True)
    for name in ("model-dir", "params", "artifact-dir"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    try:
        emit(args)
    except Exception as error:
        print(type(error).__name__, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
