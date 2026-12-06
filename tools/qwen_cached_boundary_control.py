"""Locate cached vs uncached Qwen differences with unchanged-output residual taps."""

import argparse
import gc
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import qwen_full_boundary_control as boundaries
from tools import qwen_full_cached_split_probe as cache

fp = cache.fp
base = cache.base
RUN = "goal-qwen-cached-boundaries-20261206"
EVIDENCE = ROOT / "work/WORK-0006-private-shared-learning"
CACHE_RECEIPT = EVIDENCE / "qwen-full-cached-split-20261206.json"
FULL_RECEIPT = EVIDENCE / "qwen-full-boundaries-20261206.json"
CROPS = cache.ROWS * cache.VOCAB * 4
TRACE_BYTES = boundaries.BOUNDARIES * cache.ROWS * boundaries.WIDTH * 4


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def worker(directory, spec):
    torch = base.guarded()
    from executorch.runtime import Runtime

    arm = spec["arm"]
    pte = directory / base.GRAPH
    ptd = (directory if arm == "a" else directory / "changed") / base.SIDE
    fp.require(base.artifact_digest(pte) == spec["pte"] and base.artifact_digest(ptd) == spec["ptd"][arm],
               "tapped_artifact_digest_mismatch")
    program = Runtime.get().load_program(pte, data_path=ptd)
    method = program.load_method("forward")
    output = []
    with torch.no_grad():
        for rows in cache.PREFIXES:
            if spec["cache"]:
                logits, taps = [], []
                for i, t in enumerate(rows):
                    x = torch.tensor([[t]], dtype=torch.long)
                    at = torch.tensor([i], dtype=torch.long)
                    y, z = boundaries.validate_outputs(torch, method.execute([x, at]), token_count=1)
                    logits.append(y.clone())
                    taps.append(z)
                scores = torch.cat(logits, dim=1)
                trace = torch.cat(taps, dim=2)
            else:
                x = torch.tensor([rows], dtype=torch.long)
                scores, trace = boundaries.validate_outputs(torch, method.execute([x]))
            output.extend([scores.contiguous().numpy().tobytes(), trace.contiguous().numpy().tobytes()])
    return b"".join(output)


def split(raw):
    fp.require(len(raw) == 2 * (CROPS + TRACE_BYTES), "invalid_trace_size")
    stride = CROPS + TRACE_BYTES
    return (raw[:CROPS] + raw[stride:stride+CROPS],
            (raw[CROPS:stride], raw[stride+CROPS:]))


def traced_replay(directory, pins, arm, cache_on):
    cmd = [sys.executable, "-I", "-B", str(Path(__file__).resolve()), "--worker", str(directory)]
    spec = {key: pins[key] for key in ("pte", "ptd")}
    spec.update(arm=arm, cache=cache_on)
    result = subprocess.run(cmd, input=json.dumps(spec).encode(), capture_output=True, timeout=100)
    fp.require(result.returncode == 0, "traced_runtime_worker_failed_" + ("cached" if cache_on else "uncached"))
    return split(result.stdout)


def trace_tensor(torch, raw):
    return torch.frombuffer(bytearray(raw), dtype=torch.float32).reshape(
        boundaries.BOUNDARIES, 1, cache.ROWS, boundaries.WIDTH)


def summary(torch, cached, uncached):
    rows = boundaries.metrics(torch, cached, uncached)
    only = ("max_abs", "rms", "scaled_rms")
    return {
        "first_crossings": boundaries.first_crossings(rows),
        "first_four_boundaries": [{"tap": row["tap"], **{k: row[k] for k in only}} for row in rows[:4]],
        "maximum_across_boundaries": {k: [max(r[k][i] for r in rows) for i in range(cache.ROWS)] for k in only},
        "position_one": [
            {"tap": row["tap"], **{k: row[k][1] for k in only}} for row in rows
        ],
    }


def compare(torch, args, report):
    cached = json.loads(CACHE_RECEIPT.read_text())
    traced_uncached = json.loads(FULL_RECEIPT.read_text())
    expected_ptds = cache.SIDE_ARTIFACTS["ptd"]
    fp.require(cached["ptd"] == traced_uncached["ptd"] == report["ptd"] == expected_ptds,
               "independently_replayed_ptds_changed")
    base.phase(report, "packed_bytes_check")
    weights = cache.packed.read_artifact(args.traced_uncached, traced_uncached, executed=True)
    actual = cache.packed.read_artifact(args.artifact_dir, report, executed=True, token_count=1)
    reference = cache.packed.read_artifact(args.uncached_reference, cache.SIDE_ARTIFACTS, executed=True)
    fp.require(len(actual) == 196 and actual == weights == reference, "tap_changed_executed_packed_weights")
    report["ordered_packed_weights_bitwise_equal"] = len(weights)
    base.phase(report, "fresh_taps_and_original_logits")
    results = {"cached": {}, "uncached": {}}
    trace_hashes = {"cached": {}, "uncached": {}}
    for arm in ("a", "b", "a"):
        base.phase(report, f"cache_tap_{arm}")
        log, trace = traced_replay(args.artifact_dir, report, arm, True)
        fp.require(digest(log) == cached["cached_outputs_sha256"][arm], "cached_taps_changed_logits")
        if arm in results["cached"]:
            fp.require(trace == results["cached"][arm], "cached_tap_did_not_reopen_bitwise")
        results["cached"][arm] = trace
        trace_hashes["cached"][arm] = [digest(r) for r in trace]
        if arm in results["uncached"]:
            continue
        base.phase(report, f"uncached_tap_{arm}")
        log, trace = traced_replay(args.traced_uncached, traced_uncached, arm, False)
        base.phase(report, f"uncached_original_{arm}")
        original = cache.launch(args.uncached_reference, dict(cache.SIDE_ARTIFACTS, arm=arm, kind="uncached"),
                                cache.ROWS*2)
        fp.require(log == original, "uncached_taps_changed_logits")
        results["uncached"][arm] = trace
        trace_hashes["uncached"][arm] = [digest(r) for r in trace]
    report["taps_preserved_original_logits_on_both_prefixes"] = True
    report["cached_trace_a_reopen_bitwise"] = True
    report["trace_sha256"] = trace_hashes
    base.phase(report, "compare_residuals")
    comparisons = {}
    for i, label in enumerate(("p", "q")):
        a, b = [trace_tensor(torch, results["cached"][arm][i]) for arm in ("a", "b")]
        x, y = [trace_tensor(torch, results["uncached"][arm][i]) for arm in ("a", "b")]
        comparisons[label] = {
            "a": summary(torch, a, x), "b": summary(torch, b, y),
            "B_minus_A": summary(torch, b-a, y-x),
        }
    report["comparisons"] = comparisons


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--worker":
        try:
            sys.stdout.buffer.write(worker(Path(sys.argv[2]), json.load(sys.stdin)))
        except Exception as error:
            print(type(error).__name__, file=sys.stderr)
            return 1
        return 0
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("model-dir", "params", "uncached-reference", "traced-uncached", "artifact-dir", "receipt"):
        parser.add_argument("--"+key, type=Path, required=True)
    args = parser.parse_args()
    report = {"run_id": RUN, "status": "failed", "phase": "validation", "android_exercised": False,
              "tap_count": boundaries.BOUNDARIES, "synthetic_adapters": True,
              "triage_threshold_not_acceptance": boundaries.ABSOLUTE_THRESHOLD}
    with args.receipt.open("x", encoding="utf-8") as file:
        try:
            config = fp.preflight(args.model_dir, args.params, report)
            torch = base.guarded()
            args.artifact_dir.mkdir(mode=0o700)
            with torch.no_grad():
                cache.emit(torch, args.model_dir, config, args.artifact_dir, report,
                           transform=lambda graph: boundaries.append_outputs(graph, token_count=1))
                gc.collect()
                compare(torch, args, report)
            report.update(phase="complete", status="observed")
        except Exception as error:
            report["reason"] = error.args[0] if type(error) is base.host.ProbeError else type(error).__name__
            report["probe_location"] = [f"line_{frame.lineno}" for frame in traceback.extract_tb(error.__traceback__)
                                        if Path(frame.filename).name == Path(__file__).name]
        json.dump(report, file, indent=2, sort_keys=True)
        file.write("\n")
    return int(report["status"] != "observed")


if __name__ == "__main__":
    raise SystemExit(main())
