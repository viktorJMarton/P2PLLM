# Linux split-adapter artifact preflight — 2026-12-06

Status: static wheel/source checks observed; runtime and export **not executed**.
The Windows export lock was not changed. The Linux Qwen scoring environment
is not an export environment.

- A metadata-only check compared the active CPython 3.12.16 Linux x86_64
  tags with the export lock in `config/model-baselines.json`. Its
  `executorch-1.5.1-cp312-cp312-win_amd64.whl` is not compatible. ExecuTorch
  is not installed in the inference environment.
- The [official ExecuTorch 1.5.1 files](https://pypi.org/project/executorch/1.5.1/#files)
  list a matching Linux candidate:
  `executorch-1.5.1-cp312-cp312-manylinux_2_28_x86_64.whl`,
  19,027,339 bytes, SHA-256
  `04897dffff8d96e8af32f554c758d0a7d4f50af5c3530c90dc8d5319bb44c878`.
  Downloaded the exact candidate and checked the digest before reading
  any archive member. The archive was not installed or imported.
- Its `executorch/version.py` declares CPU build and the exact pinned
  source revision `3b60683923245cf472b7323426920e15623ba361`. The two
  exporter patch-target members match the source digests expected by
  `tools/export_qwen.py`; the wheel's Qwen XNNPACK 8da4w YAML and
  `extension/llm/export/export_llm.py` also match the bytes fetched from
  that upstream commit. The wheel contains `executorch/data/bin/flatc` and
  portable runtime bindings; their presence proves neither import nor linkage.
- The wheel's METADATA has 22 applicable direct requirements on this host,
  15 absent from the scoring environment. Notably TorchAO, Hydra,
  flatbuffers, coremltools and scikit-learn are missing. Platform markers
  and transitive dependencies therefore need a separate hash-complete Linux
  closure. The existence of this matching official wheel does not waive
  that gate or authorize replacing the Windows wheel.

## Smallest next executable gate

Once the separate Linux closure is resolved, hash-verified and verified
offline, use only a deterministic toy graph with two known finite
constants. Put a fixed foundation constant inside the PTE and use the
[external-constant selector](https://github.com/pytorch/executorch/blob/3b60683923245cf472b7323426920e15623ba361/exir/capture/_config.py)
to place only the changing named constant in a PTD. Use the pinned
[runtime data path](https://github.com/pytorch/executorch/blob/3b60683923245cf472b7323426920e15623ba361/runtime/__init__.py)
with an explicitly digest-verified sidecar. Require one PTE digest, two
distinct PTD digests and distinct precomputed outputs on the same input.
Reject an absent, unrecorded or corrupted sidecar before load, and recover
the exact original output when reopening the first sidecar. This would test
the host artifact/runtime path without loading Qwen or any pickle. It would
not prove standalone Qwen adapter storage or Android activation.

The project JNI presently passes an empty data-file vector to the llama
runner. A later real artifact probe must establish which Qwen weights stay
external after lowering/quantization and that the Android loader can select,
verify and reopen a compatible sidecar after restart. A static in-memory
adapter merge followed by two independent PTE exports can check whether
quantization preserves an effect, but cannot prove same-base split storage
or adapter rollback.
