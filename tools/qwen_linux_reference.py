"""Run the pinned Linux CPU reference on the fixed public Hungarian pilot."""
import argparse
import hashlib
from importlib import metadata
import json
import os
from pathlib import Path
import platform
import re
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import quality_pilot as pilot, quality_reference as ref
from tools.stage_qwen_reference_inputs import pinned_entries, stage

LOCK = ROOT / "config/qwen-linux-cpu.requirements"
ROOT_PACKAGES = {"torch": "2.14.0+cpu", "transformers": "5.0.0rc1"}
LINE = re.compile(r"([a-z0-9]+(?:-[a-z0-9]+)*)==([A-Za-z0-9_.+!-]+) --hash=sha256:[a-f0-9]{64}")


def lock_versions(raw):
    versions = {}
    for line in raw.decode("ascii").splitlines():
        if line.startswith("#") or not line:
            continue
        match = LINE.fullmatch(line)
        if not match or match[1] in versions:
            raise ref.CheckError("malformed_linux_wheel_lock")
        versions[match[1]] = match[2]
    if any(versions.get(name) != version for name, version in ROOT_PACKAGES.items()):
        raise ref.CheckError("linux_wheel_root_pin_mismatch")
    return versions


def reference_cases(scope):
    cases = pilot.load_cases(ROOT)
    if scope == "greeting":
        return cases[:1]
    if scope == "drift-prefix":
        # Preserve both cases before HU02, the first divergent case in the
        # recorded full pilot. No fixture or order changes inside the prefix.
        return cases[:3]
    if scope == "pilot":
        return cases
    raise ref.CheckError("unsupported_linux_reference_scope")


def load_pinned_cpu(directory, seed, threads, deterministic_algorithms, receipt):
    """Load verified public safetensors under the pinned Linux CPU runtime."""
    # Python hooks and offline flags are defense in depth, not OS isolation.
    if (sys.platform != "linux" or platform.machine() != "x86_64" or
            sys.implementation.name != "cpython" or sys.version_info[:2] != (3, 12) or
            sys.prefix == sys.base_prefix or not sys.flags.isolated):
        raise ref.CheckError("isolated_linux_x86_64_cpython312_venv_required")
    raw_lock = LOCK.read_bytes()
    versions = lock_versions(raw_lock)
    installed = {ref.guards.canonical_name(d.metadata["Name"]): d.version for d in metadata.distributions()}
    installed.pop("pip", None)
    if installed != versions:
        raise ref.CheckError("linux_reference_environment_mismatch")
    ref.guards.verify_dependency_closure(versions, ROOT_PACKAGES)

    manifest = json.loads((ROOT / "config/model-baselines.json").read_text(encoding="utf-8"))
    if directory.is_symlink() or not directory.is_dir():
        raise ref.CheckError("expected_local_model_directory")
    entries = pinned_entries(manifest)
    input_receipt = {e["path"]: stage(directory, e, False) for e in entries}
    receipt.update(phase="torch_import", seed=seed, python=platform.python_version(),
                   platform="linux-x86_64", device="cpu", dtype="float32", cpu_threads=threads,
                   deterministic_algorithms=deterministic_algorithms,
                   model_revision=ref.MODEL_REVISION, packages=ROOT_PACKAGES,
                   lock_sha256=hashlib.sha256(raw_lock).hexdigest(),
                   checkpoint_sha256=input_receipt["model.safetensors"]["sha256"])

    for key in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "HF_HUB_DISABLE_TELEMETRY"):
        os.environ[key] = "1"
    os.environ["TOKENIZERS_PARALLELISM"] = "false"
    ref.guards.install_logging_guard()
    sys.addaudithook(ref.guards.deny_export_event)
    import torch

    if torch.version.cuda is not None or torch.version.hip is not None:
        raise ref.CheckError("cpu_only_reference_build_required")
    torch.load = torch.save = ref.guards.forbidden_serialization
    torch.set_num_threads(threads)
    torch.set_num_interop_threads(1)
    if deterministic_algorithms:
        torch.use_deterministic_algorithms(True, warn_only=False)
    if (torch.get_num_threads() != threads or torch.get_num_interop_threads() != 1
            or torch.are_deterministic_algorithms_enabled() != deterministic_algorithms):
        raise ref.CheckError("linux_reference_execution_controls_not_applied")
    torch.manual_seed(seed)
    receipt["phase"] = "checkpoint"
    started = time.monotonic()
    model = ref.verified_float_model(directory, receipt)
    if any(p.dtype != torch.float32 or p.device.type != "cpu" for p in model.parameters()):
        raise ref.CheckError("linux_reference_unexpected_dtype_or_device")
    receipt.update(phase="state_hash", load_seconds=round(time.monotonic() - started, 3))
    receipt["model_state"] = ref.model_state_fingerprint(model)
    return torch, model


def measure(directory, seed, scope, threads, deterministic_algorithms, receipt):
    import resource

    cases = reference_cases(scope)
    receipt.update(case_scope=scope, corpus_sha256=pilot.CORPUS_SHA256,
                   max_new_tokens=ref.MAX_NEW_TOKENS, eos_token_ids=[ref.EOS_ID])
    torch, model = load_pinned_cpu(directory, seed, threads, deterministic_algorithms, receipt)
    from transformers import AutoTokenizer, GenerationConfig

    receipt["phase"] = "tokenizer"
    tokenizer = AutoTokenizer.from_pretrained(str(directory), local_files_only=True,
                                              trust_remote_code=False, use_fast=True)
    receipt["phase"] = "generation_settings"
    kwargs = ref.greedy_generation(model, GenerationConfig, receipt)
    receipt["phase"] = "generate"
    for case in cases:
        prompt = pilot.render_case(case)
        ids = tokenizer.encode(prompt, add_special_tokens=False)
        inputs = torch.tensor([ids], dtype=torch.long, device="cpu")
        started = time.monotonic()
        with torch.inference_mode():
            output = model.generate(input_ids=inputs, attention_mask=torch.ones_like(inputs),
                                    **kwargs)
        elapsed = time.monotonic() - started
        tokens = output[0, len(ids):].tolist()
        if not 0 < len(tokens) <= ref.MAX_NEW_TOKENS:
            raise ref.CheckError("invalid_reference_generation_length")
        decoded = tokenizer.decode(tokens, skip_special_tokens=False, clean_up_tokenization_spaces=False)
        answer = re.split(r"<\|(?:im_end|endoftext)\|>", decoded, maxsplit=1)[0]
        receipt["cases"].append({"id": case["id"], "fixture_sha256": ref.text_digest(prompt),
                                 "input_token_ids_sha256": ref.token_digest(ids),
                                 "generation_seconds": round(elapsed, 3),
                                 "deterministic_match": pilot.deterministic_check(case, answer),
                                 **ref.summarize_answer(decoded, tokens)})
    receipt.update(phase="complete", status="observed",
                   process_peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model_directory", type=Path)
    parser.add_argument("receipt", type=Path, help="new local file for the scalar-only results")
    parser.add_argument("--seed", type=int, choices=(0, 1), required=True)
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--greeting-only", dest="scope", action="store_const", const="greeting")
    scope.add_argument("--drift-prefix", dest="scope", action="store_const", const="drift-prefix")
    parser.set_defaults(scope="pilot")
    parser.add_argument("--threads", type=int, choices=(1, 4), default=4)
    parser.add_argument("--deterministic-algorithms", action="store_true")
    args = parser.parse_args()
    receipt = {"schema_version": 1, "status": "failed", "phase": "preconditions",
               "run_kind": "pinned_linux_cpu_public_reference", "raw_answer_saved": False, "cases": []}
    with args.receipt.open("x", encoding="utf-8") as destination:
        with open(os.devnull, "w", encoding="utf-8") as null:
            # Suppress Python and native stdout/stderr in this dedicated process.
            os.dup2(null.fileno(), 1)
            os.dup2(null.fileno(), 2)
        try:
            measure(args.model_directory, args.seed, args.scope, args.threads,
                    args.deterministic_algorithms, receipt)
        except Exception as error:
            receipt["error_details"] = ref.guards.exception_details(error)
        finally:
            json.dump(receipt, destination, indent=2)
            destination.write("\n")
    return 0 if receipt["status"] == "observed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
