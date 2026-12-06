# Linux split-adapter host control — 2026-12-06

This is a synthetic standalone Linux experiment, not the Windows export
environment, a Qwen export, a qualified privacy backend, or an Android
runtime test. Keep the existing Windows and inference-only Linux locks
unchanged.

## Export environment

[Linux CPython 3.12 lock](../../config/qwen-linux-export.requirements) binds
the artifact bytes for a separate XNNPACK-capable export candidate. The
wheel for ExecuTorch 1.5.1 matches the pinned source revision
`3b60683923245cf472b7323426920e15623ba361`; Torch is the independently
pinned Linux CPU 2.14.0 wheel and TorchAO is 0.18.0. Shared package
versions were constrained by the existing Windows export closure, but
Linux-only dependencies were resolved separately. Offline install uses
`--only-binary=:all: --require-hashes` and no index.

One exception to upstream wheels is the pure Python
[ANTLR 4.9.3 sdist](https://pypi.org/project/antlr4-python3-runtime/4.9.3/#files),
SHA-256 `f224469b4168294902bb1efa80a8bf7855f24c99aef99cbefc1bcd3cce77881b`.
It is the exact version Hydra requires; PyPI has no corresponding wheel.
The source archive member types and paths were checked and its setup
declaration read before building. Two independent wheel builds with
CPython 3.12.16 and the existing hashed setuptools 84.2.1, the same
source, and the same epoch yielded identical bytes. The local wheel is
part of the Linux hash lock, not asserted to be an upstream upload.

```sh
SOURCE_DATE_EPOCH=1636156800 "$BUILD_VENV/bin/python" -I -m pip --isolated wheel \
  --no-build-isolation --no-index --no-deps --wheel-dir "$WHEELS" "$ANTLR_SDIST"
"$EXPORT_VENV/bin/python" -I -m pip --isolated install --no-index --only-binary=:all: \
  --find-links "$WHEELS" --require-hashes -r config/qwen-linux-export.requirements
"$EXPORT_VENV/bin/python" -I -m pip check
"$EXPORT_VENV/bin/python" -I -B tools/executorch_split_host_probe.py ./new-split-receipt.json
```

## Oracle and interpretation

The exact fixed graph is `[2,8] * input + adapter` in float32. Inspect
the pinned emitter's constant map: only `adapter` is external; the
fixed multiplier is embedded. The signed integer values are exactly
representable, so equality is exact, with shape and dtype checked.

| Data for the same PTE | Input (1,2) | Input (3,-1) |
| --- | ---: | ---: |
| PTD A = (1,-4) | (3,12) | (7,-12) |
| PTD B = (-3,2) | (-1,18) | (3,-6) |

Use the same canonical PTE bytes for A → B → A, each in a fresh runtime
process. PTE receives the verified bytes directly. Because upstream PTD
takes a path, the probe copies already-verified bytes into a fresh private
directory before loading. Missing PTD, changed same-length PTD, and
valid B presented against A's expected hash must reject at the guard,
not enter the parser. Hashes compare to the selected manifest; they do
not establish trusted provenance, crash-safe pointer swaps, rollback
authorization or a same-UID filesystem sandbox. This does not execute
unverified corrupt data or generalize the toy graph to quantized Qwen.

## Observed result

The 70-wheel lock installed in a fresh venv from the verified wheel
directory with no index. `pip check` and the repository's exact
active dependency-closure verifier reported no missing or unexpected
dependency. The smoke import reported the intended CPU Torch and
ExecuTorch source revision. TorchAO warned that optional GPU shared
objects did not load on this CPU host; the synthetic runtime did not
exercise those operators or an XNNPACK delegate.

The [probe receipt](linux-split-host-control-20261206.json) records a
1,416-byte fixed PTE and two different 264-byte PTDs. Six float32
outputs matched on three fresh child processes, including reopening A.
Three artifact mismatches rejected before runtime load. The driver
produces no trained model or application artifacts and discards the
temporary synthetic files.

Next: test a deterministic quantized graph for the exact external tensor
contract before changing Android JNI. For Qwen, compare named data
and fixed-prefix logits at the pin after export; neither static merging
nor this non-delegated synthetic test shows sidecar preservation by
XNNPACK. The durable Android activation and crash-recovery checks remain
independent.
