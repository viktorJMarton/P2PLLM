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


class FirstTokenObservation:
    """Observe the first appended token without asking generation to stop."""

    def __init__(self, prefix_length, clock=time.monotonic):
        self.prefix_length = prefix_length
        self.clock = clock
        self.first = None

    def __call__(self, input_ids, scores, **kwargs):
        if self.first is None:
            if input_ids.shape[-1] != self.prefix_length + 1:
                raise ref.CheckError("first_token_callback_not_at_single_append")
            self.first = self.clock()
        return False

    def summary(self, started, finished, generated_tokens):
        if self.first is None or not started <= self.first <= finished or generated_tokens < 1:
            raise ref.CheckError("missing_or_invalid_first_token_observation")
        first_seconds = self.first - started
        decode_seconds = finished - self.first
        return {
            "first_token_observed_seconds": round(first_seconds, 6),
            "seconds_after_first_token": round(decode_seconds, 6),
            "tokens_per_second_after_first": (
                round((generated_tokens - 1) / decode_seconds, 3)
                if generated_tokens > 1 and decode_seconds > 0 else None
            ),
        }


def measure(directory, seed, scope, threads, deterministic_algorithms, receipt, measure_ttft=False):
    import resource

    cases = reference_cases(scope)
    receipt.update(case_scope=scope, corpus_sha256=pilot.CORPUS_SHA256,
                   max_new_tokens=ref.MAX_NEW_TOKENS, eos_token_ids=[ref.EOS_ID])
    torch, model = load_pinned_cpu(directory, seed, threads, deterministic_algorithms, receipt)
    from transformers import AutoTokenizer, GenerationConfig, StoppingCriteriaList

    receipt["phase"] = "tokenizer"
    tokenizer = AutoTokenizer.from_pretrained(str(directory), local_files_only=True,
                                              trust_remote_code=False, use_fast=True)
    receipt["phase"] = "generation_settings"
    kwargs = ref.greedy_generation(model, GenerationConfig, receipt)
    receipt["phase"] = "generate"
    if measure_ttft:
        receipt["first_token_observation"] = "host_monotonic_after_first_token_append"
    for case in cases:
        prompt = pilot.render_case(case)
        ids = tokenizer.encode(prompt, add_special_tokens=False)
        inputs = torch.tensor([ids], dtype=torch.long, device="cpu")
        mask = torch.ones_like(inputs)
        observer = FirstTokenObservation(len(ids)) if measure_ttft else None
        call_kwargs = (dict(kwargs, stopping_criteria=StoppingCriteriaList([observer]))
                       if observer is not None else kwargs)
        with torch.inference_mode():
            started = time.monotonic()
            output = model.generate(input_ids=inputs, attention_mask=mask, **call_kwargs)
            finished = time.monotonic()
        elapsed = finished - started
        tokens = output[0, len(ids):].tolist()
        if not 0 < len(tokens) <= ref.MAX_NEW_TOKENS:
            raise ref.CheckError("invalid_reference_generation_length")
        timing = observer.summary(started, finished, len(tokens)) if observer is not None else {}
        decoded = tokenizer.decode(tokens, skip_special_tokens=False, clean_up_tokenization_spaces=False)
        answer = re.split(r"<\|(?:im_end|endoftext)\|>", decoded, maxsplit=1)[0]
        receipt["cases"].append({"id": case["id"], "fixture_sha256": ref.text_digest(prompt),
                                 "input_token_ids_sha256": ref.token_digest(ids),
                                 "generation_seconds": round(elapsed, 3),
                                 "deterministic_match": pilot.deterministic_check(case, answer),
                                 **timing, **ref.summarize_answer(decoded, tokens)})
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
    parser.add_argument("--measure-ttft", action="store_true",
                        help="record host-side first-token timing without printing output")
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
                    args.deterministic_algorithms, receipt, args.measure_ttft)
        except Exception as error:
            receipt["error_details"] = ref.guards.exception_details(error)
        finally:
            json.dump(receipt, destination, indent=2)
            destination.write("\n")
    return 0 if receipt["status"] == "observed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
