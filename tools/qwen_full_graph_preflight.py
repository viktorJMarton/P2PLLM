"""Measure a fixed-token full Qwen graph before ExecuTorch lowering."""

import argparse
from hashlib import sha256
from importlib import metadata
import json
import os
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import executorch_split_host_probe as host, export_qwen as guards
from tools import quality_reference as ref, qwen_projection_split_probe as projection
from tools import stage_qwen_reference_inputs as staging

LLAMA = "examples/models/llama/"
EXTRA_SOURCES = {
    LLAMA + "llama_transformer.py": "2ed974ac311d7ac4cec2990bc55ac0185e22f0b7f000d281fdbcfbe1a494a523",
    LLAMA + "attention.py": "3b1c7f4e4f4155bb40e2939cffabdd4026e5a81ac20873e5e23eaa1a7a38808c",
    LLAMA + "rope.py": "c7d59b0bfd689b2230bb1f348cfcd3aca520e53bbdbed5a98762c4f89eb74743",
}
CONFIG = "examples/models/qwen3/config/0_6b_config.json"
PREFIXES = ((17, 103, 1206, 32, 741), (81, 117, 849, 95, 671, 902, 23))
TARGET = "layers.27.attention.wo"
RUN = "goal-qwen-full-graph-preflight-20261206"
LOCK = ROOT / "config/qwen-linux-export.requirements"
LOCK_SHA = "e276bf5204ab4181d351b90b1e575f28147370dfc4cfdf7a61d4f1361df35707"
EAGER_ATOL = 0.0005
CACHE_ATOL = 0.0005
SIGNAL_FLOOR = 0.001


def require(condition, reason):
    if not condition:
        raise host.ProbeError(reason)


def preflight(model_dir, params, report):
    raw = LOCK.read_bytes()
    require(sys.flags.isolated and sys.prefix != sys.base_prefix and
            sha256(raw).hexdigest() == LOCK_SHA, "isolated_locked_env_required")
    expected = dict(re.findall(rb"^([a-z0-9._-]+)==([^\s]+) --hash=", raw, re.M))
    expected = {key.decode(): value.decode() for key, value in expected.items()}
    active = {guards.canonical_name(d.metadata["Name"]): d.version for d in metadata.distributions()}
    active.pop("pip", None)
    require(active == expected, "export_package_closure_mismatch")
    host.check_runtime()
    manifest = json.loads((ROOT / "config/model-baselines.json").read_text())
    require(model_dir.is_dir() and not model_dir.is_symlink(), "invalid_local_model_directory")
    model_inputs = {e["path"]: staging.stage(model_dir, e, False)
                    for e in staging.pinned_entries(manifest)}
    lock = manifest["runtime"]
    require(lock["revision"] == host.REVISION, "executorch_manifest_revision_mismatch")
    sources = {e["path"]: e for e in lock["sources"]}
    entry = sources[CONFIG]
    checks = {name: sources[name]["sha256"] for name in
              (LLAMA + "model_args.py", "examples/models/qwen3/convert_weights.py")}
    checks.update(EXTRA_SOURCES)
    import executorch

    installed_path, = executorch.__path__
    installed = Path(installed_path).resolve()
    require(all(guards.sha256(installed / name) == digest for name, digest in checks.items()),
            "key_installed_source_mismatch")
    require(not params.is_symlink(), "unexpected_config_symlink")
    config = json.loads(host.checked_bytes(params, {"size": entry["size_bytes"],
                                                   "sha256": entry["sha256"]}, max_bytes=2048))
    report.update(model_revision=staging.REVISION, source_revision=host.REVISION,
                  config_sha256=entry["sha256"], export_lock_sha256=LOCK_SHA,
                  key_source_files=checks,
                  checkpoint_sha256=model_inputs["model.safetensors"]["sha256"])
    return config


def build(torch, config, weights, cached):
    from executorch.examples.models.llama.llama_transformer import construct_transformer
    from executorch.examples.models.llama.model_args import ModelArgs

    args = ModelArgs(**config, max_seq_len=16, max_context_len=16, max_batch_size=1,
                     use_kv_cache=cached, use_sdpa_with_kv_cache_op=False,
                     generate_full_logits=True, enable_dynamic_shape=False)
    # The normal CPU constructor initializes nonpersistent RoPE/cache buffers.
    # Strict assignment discards temporary random parameter storage.
    model = construct_transformer(args)
    expected = model.state_dict()
    missing = expected.keys() - weights.keys()
    known_buffers = {name for name, _ in model.named_buffers()}
    require(missing <= known_buffers and set(weights) <= expected.keys(),
            "strict_qwen_state_keys_mismatch")
    require(all(t.shape == expected[k].shape and t.dtype == torch.float32 and t.device.type == "cpu"
                for k, t in weights.items()), "strict_qwen_state_layout_mismatch")
    expected.update(weights)
    model.load_state_dict(expected, strict=True, assign=True)
    require(not any(t.is_meta for t in (*model.parameters(), *model.buffers()))
            and model.tok_embeddings.weight is not None
            and model.output.weight.data_ptr() == model.tok_embeddings.weight.data_ptr(),
            "invalid_materialization_or_tied_head")
    require(len(model.layers) == 28 and tuple(model.layers[-1].attention.wo.weight.shape) == (1024, 2048),
            "unexpected_qwen_topology")
    return model.requires_grad_(False).eval()


def strict_model_weights(torch, model_dir, report):
    from safetensors.torch import load_file
    from executorch.examples.models.qwen3.convert_weights import qwen_3_tune_to_meta

    state = load_file(model_dir / "model.safetensors", device="cpu")
    require(len(state) == 311 and all(t.dtype == torch.bfloat16 for t in state.values()),
            "unexpected_source_checkpoint")
    require("lm_head.weight" in state and "model.embed_tokens.weight" in state
            and torch.equal(state["lm_head.weight"].view(torch.int16),
                            state["model.embed_tokens.weight"].view(torch.int16)),
            "pinned_duplicate_head_bytes_differ")
    report["duplicate_checkpoint_head_bitwise"] = True
    weights = qwen_3_tune_to_meta(state)
    require(weights["output.weight"] is state["lm_head.weight"]
            and weights["tok_embeddings.weight"] is state["model.embed_tokens.weight"],
            "unexpected_source_head_mapping")
    del state
    weights = {k: v.float() for k, v in weights.items() if k != "output.weight"}
    weights["output.weight"] = weights["tok_embeddings.weight"]
    return weights


def install_synthetic_adapter(torch, model, base_b):
    a = projection.frozen_a(torch)

    class Adapter(torch.nn.Module):
        def __init__(self, fixed):
            super().__init__()
            self.fixed = fixed
            self.register_buffer("adapter_a", a)
            self.register_buffer("adapter_b", base_b.clone())

        def forward(self, x):
            return self.fixed(x) + torch.nn.functional.linear(
                torch.nn.functional.linear(x, self.adapter_a), self.adapter_b)

    attn = model.layers[-1].attention
    attn.wo = Adapter(attn.wo)


def fixed_logits(torch, out, length):
    require(out.dtype == torch.float32 and out.shape == (1, length, 151936)
            and torch.isfinite(out).all().item(), "unexpected_full_logits")
    return out


def max_error(left, right):
    return float((left - right).abs().max())


def same_bits(left, right):
    import torch

    return torch.equal(left.contiguous().view(torch.int32), right.contiguous().view(torch.int32))


def run(model_dir, params, report):
    report["phase"] = "lock_and_input_validation"
    config = preflight(model_dir, params, report)
    guards.install_logging_guard()
    sys.addaudithook(guards.deny_export_event)
    for key in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "HF_HUB_DISABLE_TELEMETRY"):
        os.environ[key] = "1"
    import gc
    import torch
    from transformers.utils.logging import disable_progress_bar

    disable_progress_bar()
    torch.load = torch.save = guards.forbidden_serialization
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    torch.use_deterministic_algorithms(True)
    torch.manual_seed(0)
    report["phase"] = "hf_reference"
    inputs = [torch.tensor([item], dtype=torch.long) for item in PREFIXES]
    with torch.inference_mode():
        baseline = ref.verified_float_model(model_dir, report)
        hf = [fixed_logits(torch, baseline(ids, use_cache=False).logits, ids.size(1)) for ids in inputs]
    del baseline
    gc.collect()
    report["phase"] = "full_checkpoint_rekey"
    weights = strict_model_weights(torch, model_dir, report)
    report["phase"] = "full_eager_reference"
    uncached = build(torch, config, weights, False)
    cached = build(torch, config, weights, True)
    del weights
    sides = projection.b_values(torch)

    with torch.no_grad():
        fixed = [fixed_logits(torch, uncached(ids), ids.size(1)) for ids in inputs]
        report["hf_max_abs"] = [max_error(x, y) for x, y in zip(fixed, hf, strict=True)]
        require(all(x <= EAGER_ATOL for x in report["hf_max_abs"]), "eager_hf_reference_difference")
        install_synthetic_adapter(torch, cached, sides["a"])
        install_synthetic_adapter(torch, uncached, sides["a"])

        def cached_logits(model, ids):
            return fixed_logits(torch, torch.cat([model(ids[:, i:i+1],
                    {"input_pos": torch.tensor([i], dtype=torch.long)})
                    for i in range(ids.size(1))], dim=1), ids.size(1))

        def set_arm(arm):
            for m in (uncached, cached):
                m.layers[-1].attention.wo.adapter_b.copy_(sides[arm])
            for layer in cached.layers:
                layer.attention.kv_cache.k_cache.zero_()
                layer.attention.kv_cache.v_cache.zero_()

        report["phase"] = "eager_adapter_and_cache"
        out = {}
        cache_error = {}
        for arm, name in (("a", "initial"), ("b", "changed"), ("a", "restored")):
            set_arm(arm)
            # Alternate prefix lengths; zero the actual storage before each new context.
            out[name] = []
            cache_error[name] = []
            for ids in inputs:
                set_arm(arm)
                got = cached_logits(cached, ids)
                want = fixed_logits(torch, uncached(ids), ids.size(1))
                out[name].append(got)
                cache_error[name].append(max_error(got, want))
        report.update(cache_max_abs=cache_error,
                      base_zero_b_bitwise=all(same_bits(uncached(ids), want)
                                              for ids, want in zip(inputs, fixed, strict=True)),
                      synthetic_b_signal_max_abs=[max_error(x, y) for x, y in
                                                  zip(out["initial"], out["changed"], strict=True)],
                      cache_reset_a_bitwise=all(same_bits(x, y) for x, y in
                                                zip(out["initial"], out["restored"], strict=True)))
        require(report["base_zero_b_bitwise"] and report["cache_reset_a_bitwise"] and
                all(x <= CACHE_ATOL for errors in cache_error.values() for x in errors) and
                all(x >= SIGNAL_FLOOR for x in report["synthetic_b_signal_max_abs"]),
                "eager_adapter_or_cache_gate_failed")

    report["phase"] = "strict_full_uncached_capture"
    with torch.no_grad():
        graph = torch.export.export(uncached, (inputs[0],), strict=True)
        suffix_a, suffix_b = TARGET + ".adapter_a", TARGET + ".adapter_b"
        buffers = tuple(graph.graph_signature.buffers)
        require(buffers.count(suffix_a) == buffers.count(suffix_b) == 1 and
                TARGET + ".fixed.weight" in graph.graph_signature.parameters and
                all(f"layers.{i}.attention.wq.weight" in graph.graph_signature.parameters
                    for i in range(28)), "capture_dropped_adapter_or_layer")
        captured = graph.module()
        a_first = fixed_logits(torch, captured(inputs[0]), inputs[0].size(1))
        captured.get_buffer(suffix_b).copy_(sides["b"])
        b = fixed_logits(torch, captured(inputs[0]), inputs[0].size(1))
        captured.get_buffer(suffix_b).copy_(sides["a"])
        a_again = fixed_logits(torch, captured(inputs[0]), inputs[0].size(1))
        report.update(capture_nodes=len(list(graph.graph.nodes)),
                      capture_restore_bitwise=same_bits(a_first, a_again),
                      capture_adapter_max_abs=max_error(a_first, b),
                      capture_eager_max_abs=max_error(a_first, fixed[0]))
        require(report["capture_restore_bitwise"] and report["capture_adapter_max_abs"] >= SIGNAL_FLOOR
                and report["capture_eager_max_abs"] <= EAGER_ATOL, "strict_capture_result_difference")
    report.update(phase="complete", status="observed", layers=28, prefixes=[len(p) for p in PREFIXES],
                  context_limit=16, graph_format="in_memory_strict_torch_export_uncached")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", type=Path, required=True)
    parser.add_argument("--params", type=Path, required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    args = parser.parse_args()
    report = {"run_id": RUN, "status": "failed", "dtype": "float32", "threads": 2,
              "limits": {"eager_atol": EAGER_ATOL, "cache_atol": CACHE_ATOL,
                         "min_adapter_signal": SIGNAL_FLOOR}}
    try:
        run(args.model_dir, args.params, report)
    except Exception as error:
        # Keep raw exception text and model data out of output.
        report["reason"] = error.args[0] if type(error) is host.ProbeError else type(error).__name__
    args.receipt.write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    return int(report["status"] != "observed")


if __name__ == "__main__":
    raise SystemExit(main())
