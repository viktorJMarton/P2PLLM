"""Run one frozen public pilot case with the exact archived Android model on Linux."""

import argparse
from collections import Counter
from contextlib import contextmanager
import ctypes
import hashlib
from importlib import metadata
import json
import os
from pathlib import Path
import platform
import re
import resource
import stat
import sys
import time
from threading import Thread
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import quality_pilot as pilot
from tools.quality_reference import rendered_greeting, text_digest
from tools.recover_archived_android_assets import ARCHIVED_INPUTS, digest_sized

WHEEL = (19027339, "04897dffff8d96e8af32f554c758d0a7d4f50af5c3530c90dc8d5319bb44c878")
BUDGET = 128
PROMPT_HASH = "9c66202adeabb9f681c819d21ae1d0aec575090b40961daeaf6efd38495dca9d"
QUANTIZED_MEMBER = "executorch/lib/libexecutorch_kernels_quantized.so"
QUANTIZED_PIN = (306520, "f4e2b0e331c34a8dca523739c5a285d53ff0767c7c424888d42608df290573b2")
CUSTOM_MEMBER = "executorch/extension/llm/custom_ops/libcustom_ops_aot_lib.so"
CUSTOM_PIN = (869560, "cc77e070c57389af30d64bc0869ac896ad660818922a42ed4cac5be9d48fda45")
MISSING_OPERATOR = re.compile(rb"\[method\.cpp:[0-9]+\] Missing operator: \[\d+\] "
                              rb"(llama::custom_sdpa\.out|llama::update_cache\.out|"
                              rb"quantized_decomposed::embedding_byte\.dtype_out)$")
MARKER = re.compile(r"<\|(?:im_end|endoftext)\|>")


class CheckError(ValueError):
    """Fixed diagnostic codes only."""


def checked_file(path, pin):
    size, expected = pin
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_size != size:
        raise CheckError("size_or_file_kind")
    with path.open("rb") as stream:
        if digest_sized(stream, size) != expected:
            raise CheckError("digest_mismatch")
    return expected


def verified_runtime(wheel):
    if (platform.system(), platform.machine(), sys.version_info[:2]) != ("Linux", "x86_64", (3, 12)):
        raise CheckError("requires_linux_x86_64_cpython312")
    if not sys.flags.isolated or sys.prefix == sys.base_prefix:
        raise CheckError("requires_isolated_venv")
    checked_file(wheel, WHEEL)
    et = metadata.distribution("executorch")
    if et.version != "1.5.1" or metadata.version("torch") != "2.14.0+cpu":
        raise CheckError("runtime_version_mismatch")
    prefix = ("executorch/extension/llm/runner/", "executorch/lib/", "executorch/extension/pybindings/",
              "executorch/extension/llm/custom_ops/")
    members = {str(path) for path in et.files or () if str(path).startswith(prefix)
               and (str(path).endswith(".so") or str(path).endswith(".py"))}
    required = "executorch/extension/llm/runner/_llm_runner.cpython-312-x86_64-linux-gnu.so"
    if required not in members:
        raise CheckError("native_binding_missing")
    with zipfile.ZipFile(wheel) as archive:
        wheel_members = {name for name in archive.namelist() if name.startswith(prefix)
                         and name.endswith((".so", ".py"))}
        if wheel_members != members:
            raise CheckError("runtime_inventory_mismatch")
        for name in sorted(members):
            size = archive.getinfo(name).file_size
            expected = hashlib.sha256(archive.read(name)).hexdigest()
            checked_file(et.locate_file(name), (size, expected))
        return archive.getinfo(required).file_size, hashlib.sha256(archive.read(required)).hexdigest(), len(members)


def reduce_native_logs(stream, missing):
    # At most 512 bytes from any line survive read-through; diagnostics retain
    # only three preregistered operator names, never the prompt or a raw line.
    while line := stream.readline(512):
        if not line.endswith(b"\n"):
            while line and not line.endswith(b"\n"):
                line = stream.readline(512)
            continue
        if match := MISSING_OPERATOR.search(line.rstrip(b"\r\n")):
            missing.add(match[1].decode("ascii"))


@contextmanager
def quiet_native(missing):
    saved = [os.dup(1), os.dup(2)]
    reader, writer = os.pipe()
    # Read concurrently so native diagnostics cannot fill the pipe.
    with os.fdopen(reader, "rb") as stream, open(os.devnull, "wb") as sink:
        thread = Thread(target=reduce_native_logs, args=(stream, missing))
        thread.start()
        try:
            os.dup2(sink.fileno(), 1)
            os.dup2(writer, 2)
            yield
        finally:
            sys.stdout.flush()
            sys.stderr.flush()
            ctypes.CDLL(None).fflush(None)
            for fd, original in enumerate(saved, 1):
                os.dup2(original, fd)
                os.close(original)
            os.close(writer)
            thread.join()


def summarize(pieces, case=None):
    decoded = "".join(pieces)
    marker = MARKER.search(decoded)
    text = (decoded[:marker.start()] if marker else decoded).strip()
    if not text and (case is None or case["id"] == "G01"):
        raise CheckError("empty_decoded_answer")
    words = re.findall(r"\w+", text.casefold())
    counts = Counter(zip(words, words[1:], words[2:]))
    maximum = max(counts.values(), default=0)
    return {
        "trimmed_answer_bytes": len(text.encode("utf-8")),
        "trimmed_answer_sha256": text_digest(text),
        "max_repeated_word_trigram": maximum,
        "pathological_repetition_flag": maximum >= 3,
        "directive_or_protocol_fragment": bool(re.search(r"/no(?:_think)?\b|<\||\|>|</?think>", text, re.I)),
        "decoded_marker_seen": marker is not None,
        "coherence": "not_rated",
        **({"deterministic_match": pilot.deterministic_check(case, text)} if case is not None else {}),
    }


def observe(model_dir, wheel, result, profile, missing, case_id="G01"):
    if model_dir.is_symlink() or not model_dir.is_dir():
        raise CheckError("expected_pinned_model_directory")
    result["phase"] = "validate_assets"
    result["input_sha256"] = {name: checked_file(model_dir / name, pin) for name, pin in ARCHIVED_INPUTS.items()}
    cases = {case["id"]: case for case in pilot.load_cases(ROOT)}
    if case_id not in cases:
        raise CheckError("unknown_fixture")
    case = cases[case_id]
    prompt = pilot.render_case(case)
    fixture_hash = text_digest(prompt)
    if case_id == "G01" and (fixture_hash != PROMPT_HASH or prompt != rendered_greeting(ROOT)):
        raise CheckError("fixture_digest_mismatch")
    result.update(phase="validate_runtime", fixture_id=case_id, fixture_sha256=fixture_hash)
    size, digest, member_count = verified_runtime(wheel)
    result.update(wheel_sha256=WHEEL[1], native_binding_sha256=digest, native_binding_bytes=size,
                  verified_wheel_members=member_count, python=platform.python_version(),
                  executorch="1.5.1", torch="2.14.0+cpu", max_new_tokens=BUDGET, temperature=0)
    # Restrict the allowed host CPUs without pretending to have observed the
    # C++ pool size (the Python binding does not expose it).
    allowed = sorted(os.sched_getaffinity(0))
    if len(allowed) < 4:
        raise CheckError("four_host_cpus_unavailable")
    os.sched_setaffinity(0, allowed[:4])
    result["allowed_cpu_count"] = len(os.sched_getaffinity(0))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))

    pieces = []
    emitted = 0
    stats = []

    def collect(piece):
        nonlocal emitted
        emitted += len(piece.encode("utf-8"))
        if emitted > 16400 or len(pieces) >= BUDGET:
            raise CheckError("callback_limit")
        pieces.append(piece)

    def collect_stats(value):
        if stats or not (1 <= value.num_prompt_tokens <= 1024 and 0 <= value.num_generated_tokens <= BUDGET):
            raise CheckError("missing_or_invalid_stats")
        stats.extend((value.num_prompt_tokens, value.num_generated_tokens))

    with quiet_native(missing):
        result["phase"] = "import_runner"
        from executorch.extension.llm.runner import GenerationConfig, TextLLMRunner
        if profile != "stock_wheel":
            result["phase"] = "enable_wheel_quantized"
            library = metadata.distribution("executorch").locate_file(QUANTIZED_MEMBER)
            result["wheel_quantized_sha256"] = checked_file(library, QUANTIZED_PIN)
            ctypes.CDLL(str(library))
        if profile == "wheel_with_quantized_and_custom_registration":
            result["phase"] = "enable_wheel_custom"
            library = metadata.distribution("executorch").locate_file(CUSTOM_MEMBER)
            result["wheel_custom_sha256"] = checked_file(library, CUSTOM_PIN)
            ctypes.CDLL(str(library))
        result["phase"] = "construct_runner"
        runner = TextLLMRunner(str(model_dir / "model.pte"), str(model_dir / "tokenizer.json"))
        result["phase"] = "generate"
        config = GenerationConfig(echo=False, max_new_tokens=BUDGET, warming=True, temperature=0, num_bos=0, num_eos=0)
        start = time.monotonic()
        runner.generate(prompt, config, collect, collect_stats)
        elapsed = time.monotonic() - start
    if len(stats) != 2 or not pieces:
        raise CheckError("missing_or_invalid_stats")
    result.update(summarize(pieces, case))
    result.update(phase="complete", status="observed", elapsed_seconds=round(elapsed, 6),
                  runner_prompt_tokens=stats[0], runner_generated_stat=stats[1], callback_chunks=len(pieces))
    # Neither a marker nor this runner's counters establish Android's stop
    # reason. Do not normalize the upstream after-prefill counter into a claim.


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", required=True, type=Path)
    parser.add_argument("--wheel", required=True, type=Path)
    parser.add_argument("--case-id", default="G01", choices=pilot.CASE_IDS)
    parser.add_argument("--profile", default="stock_wheel", choices=(
        "stock_wheel", "wheel_with_quantized_registration", "wheel_with_quantized_and_custom_registration"))
    args = parser.parse_args()
    missing = set()
    result = {"schema_version": 1, "scope": "linux_x86_64_wheel_runner_not_android_or_quality_acceptance",
              "status": "failed", "phase": "preflight", "raw_answer_saved": False,
              "profile": args.profile, "fixture_id": args.case_id}
    try:
        observe(args.model_dir, args.wheel, result, args.profile, missing, args.case_id)
    except CheckError as error:
        result["error"] = str(error)
    except UnicodeError:
        result["error"] = "python_callback_encoding"
    except Exception as error:
        # Never render an exception that could contain a path or text.
        result["error"] = "runner_error" if isinstance(error, RuntimeError) else "environment_or_input_error"
    result["observed_missing_operators"] = sorted(missing)
    print(json.dumps(result, sort_keys=True))
    return 0 if result["status"] == "observed" else 3


if __name__ == "__main__":
    raise SystemExit(main())
