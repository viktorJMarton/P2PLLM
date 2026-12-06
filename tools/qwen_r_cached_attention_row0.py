"""Carry actual cached R block-9 attention operands into a pinned stage replay."""

import argparse
import gc
import json
from math import prod
from pathlib import Path
import subprocess
import sys
import tempfile
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import qwen_r_attention_row0 as uncached

seed, r, cross = uncached.seed, uncached.r, uncached.cross
base, fp, cache, prior = uncached.base, uncached.fp, uncached.cache, uncached.prior
LAYER, CAP = seed.LAYER, cross.CAPACITY
LABELS = uncached.holdout.tap.LABELS
SHAPES = ((1, 1, 1024), (1, 16, 1, 128), (1, 16, CAP, 128), (1, 16, CAP, 128),
          (1, CAP), (1, 1, 2048), (1, 1, 1024), (1, 1, 1024))
RUN = "goal-qwen-r-cached-attention-row0-20261206"


def expected_mask(torch, position):
    return torch.arange(CAP).view(1, CAP) <= position


def worker(directory, spec):
    torch = base.guarded()
    from executorch.runtime import Runtime

    graph, side = directory / base.GRAPH, directory / base.SIDE
    fp.require(base.artifact_digest(graph) == spec["pte"] and base.artifact_digest(side) == spec["side"],
               "wrong_cached_tap_artifact_digest")
    program = Runtime.get().load_program(graph, data_path=side)
    method = program.load_method("forward")
    outputs = []
    with torch.no_grad():
        for i, t in enumerate(uncached.holdout.R):
            score, *taps = method.execute([torch.tensor([[t]]), torch.tensor([i])])
            score = fp.fixed_logits(torch, score, 1)
            fp.require(len(taps) == len(LABELS), "bad_cached_tap_count")
            for name, value, shape in zip(LABELS, taps, SHAPES, strict=True):
                fp.require(tuple(value.shape) == shape and torch.isfinite(value).all().item()
                           and value.dtype == (torch.bool if name == "mask" else torch.float32), "bad_cached_tap")
            fp.require(torch.equal(taps[LABELS.index("mask")], expected_mask(torch, i)), "bad_cached_prefix_mask")
            outputs.extend(t.contiguous().numpy().tobytes() for t in (score, *taps))
    return b"".join(outputs)


def invoke(directory, report):
    spec = {"pte": report["pte"], "side": report["ptd"]["a"]}
    args = [sys.executable, "-I", "-B", str(Path(__file__).resolve()), "--worker", str(directory)]
    result = subprocess.run(args, input=json.dumps(spec).encode(), capture_output=True, timeout=110)
    fp.require(result.returncode == 0, "cached_operands_worker_failed")
    return result.stdout


def unpack(torch, raw):
    row_bytes = cache.VOCAB * 4
    tap_bytes = tuple(prod(shape) * (1 if name == "mask" else 4)
                      for name, shape in zip(LABELS, SHAPES, strict=True))
    fp.require(len(raw) == cache.ROWS * (row_bytes + sum(tap_bytes)), "bad_cached_tap_wire_size")
    cursor, logits, contexts = 0, [], []
    for _ in range(cache.ROWS):
        logits.append(raw[cursor:cursor + row_bytes])
        cursor += row_bytes
        context = {}
        for name, shape, size in zip(LABELS, SHAPES, tap_bytes, strict=True):
            dt = torch.bool if name == "mask" else torch.float32
            context[name] = torch.frombuffer(bytearray(raw[cursor:cursor+size]), dtype=dt).reshape(shape)
            cursor += size
        contexts.append(context)
    return b"".join(logits), contexts


def replay(torch, g, contexts, report):
    _, out, core, _, _ = g

    def evaluate(a):
        y, = core["row16"](a["q"], a["k"], a["v"], a["mask"])
        return y.transpose(1, 2).reshape(1, 1, 2048).contiguous()

    errors = {name: [] for name in ("actual_operands_pre_o", "actual_pre_o_o", "actual_o_residual", "masked_tail")}
    for i, a in enumerate(contexts):
        y = evaluate(a)
        o, = out[1](a["pre_o"])
        h = a["incoming"] + a["o"]
        noisy = dict(a, k=a["k"].clone(), v=a["v"].clone())
        noisy["k"][:, :, i+1:] = 11
        noisy["v"][:, :, i+1:] = -13
        for key, x, target in (("actual_operands_pre_o", y, a["pre_o"]), ("actual_pre_o_o", o, a["o"]),
                               ("actual_o_residual", h, a["residual"]), ("masked_tail", evaluate(noisy), y)):
            errors[key].append(cross.metric(torch, x, target)["max_abs"])
    report["actual_stage_max_error_by_position"] = errors
    x = torch.cat([a["incoming"] for a in contexts], dim=1)
    y = torch.cat([a["residual"] for a in contexts], dim=1)
    compact = seed.evaluate(torch, g, x, "cached")
    return cross.proj.metric(torch, compact, y)


def measure(args, report):
    args.config = fp.preflight(args.model_dir, args.params, report)
    torch = base.guarded()
    locked = json.loads(r.PIN.read_bytes())
    frozen = json.loads(uncached.LOCK.read_bytes())
    pin = locked["artifact_pins"]["original_cached"]
    with torch.no_grad(), tempfile.TemporaryDirectory(prefix="qwen-r-cached-row0-") as tmp:
        root = Path(tmp)
        stage = root / "tapped"
        stage.mkdir(mode=0o700)
        base.phase(report, "export_block_9_cached_attention_taps")
        cache.emit(torch, args.model_dir, args.config, stage, report,
                   transform=lambda graph: uncached.holdout.tap.append(
                       graph, report, layer=LAYER, token_count=1, shapes=SHAPES))
        gc.collect()
        base.phase(report, "verify_cached_executed_packs")
        old = cache.packed.read_artifact(args.cached_reference, pin, executed=True, token_count=1)
        new = cache.packed.read_artifact(stage, report, executed=True, token_count=1)
        fp.require(len(new) == 196 and new == old and report["ptd"] == pin["ptd"],
                   "taps_changed_executed_weights_or_sidecars")
        del old, new
        report["all_executed_packs_unchanged"] = 196
        base.phase(report, "verify_cached_original_outputs")
        raw = invoke(stage, report)
        fp.require(raw == invoke(stage, report), "cached_taps_fresh_reopen_changed")
        logits, contexts = unpack(torch, raw)
        fp.require(prior.digest(logits) == locked["hashes"]["cached"]["logits_sha256"],
                   "cached_taps_changed_original_R_logits")
        x, y, _, cached_tap_pin = seed.read_native(torch, args.traced_cached, locked, "cached")
        fp.require(all(torch.equal(torch.cat([a[name] for a in contexts], dim=1), target)
                       for name, target in (("incoming", x), ("residual", y))),
                   "cached_taps_changed_archived_boundaries")
        report.update(native_cached_bindings_bitwise=True, tapped_wire_sha256=prior.digest(raw))
        base.phase(report, "compare_cached_stages")
        g = cross.geometry(torch, args, report, cached_tap_pin, root, layer=LAYER)
        fp.require(report["replay_artifacts"] == frozen["replay_artifacts"], "compact_artifacts_changed")
        error = replay(torch, g, contexts, report)
        fp.require(error == frozen["native_replay_error"]["cached"], "cached_compact_probe_anchor_changed")
        report["compact_native_residual"] = error
    report.update(status="observed", phase="complete")


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--worker":
        try:
            sys.stdout.buffer.write(worker(Path(sys.argv[2]), json.load(sys.stdin)))
        except Exception as error:
            print(type(error).__name__, file=sys.stderr)
            return 1
        return 0
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("model-dir", "params", "cached-reference", "traced-cached", "receipt"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    report = dict(run_id=RUN, status="failed", phase="validation", layer=LAYER,
                  arm="a", route="cached_only", android_exercised=False)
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
