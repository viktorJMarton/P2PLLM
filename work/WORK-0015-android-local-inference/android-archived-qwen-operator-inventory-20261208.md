# Static operator inventory for the exact archived Android Qwen model

WORK-0015, iteration 107, run `goal-android-archived-qwen-ops-20261208`.
Parent `5ed41865813502c2e8fbd955c70aca30140433b0`. This joins the
[verified archive inputs](archived-model-input-recovery-20261208.md) to
the [optimized native link evidence](android-optimized-jni-link-20261208.md).

## Observed model metadata

Six original Drive parts reassembled to the verified old APK. Only the
pinned PTE and tokenizer were extracted; the archived JNI code was neither
reused nor executed. The inventory reads the PTE metadata via Python bindings
generated from the upstream-pinned schemas. It does not import/run a model
or copy out weights, scales, named keys or tokenizer contents.

- `ET12` program: one forward method and nine metadata methods. Forward
  contains 709 kernel calls across 13 exact operator/overload names, and 340
  calls to `XnnpackBackend`. The receipt preserves operand type and dimension
  order, not tensor values. This counts serialized calls, not runtime samples.
- The 340 segment-backed `XH00/XN01` delegate graphs contain 1,379 nodes in
  eight node classes. All 197 fully connected nodes use dynamically quantized
  int8 activations, groupwise 4-bit weights (group 128) and FP32 output.
- All 197 sets of hinted BF16 scale and packed weight sizes matched the
  block geometry and the referenced entries in the PTE's named data.
  The check did not decode, validate or dump any numeric weight or scale.

## Reproduce

Use the verified model/tokenizer recovered by
`tools/recover_archived_android_assets.py`; reproduce the unstripped
native library with the earlier `check_p2p_inference_optimized_link`
target. Use the same pinned flatc from the export environment, pinned
ExecuTorch source and NDK r27 `llvm-nm`.

```sh
"$PINNED_EXPORT_PYTHON" -I tools/audit_archived_qwen_operator_coverage.py \
  "$ASSETS/model.pte" "$ASSETS/tokenizer.json" "$PINNED_EXECUTORCH" \
  "$PINNED_FLATC" "$NATIVE/libp2p_inference_optimized_link_check.so" "$NDK_LLVM_NM"
```

The check requires the recorded optimized JNI ELF digest. It compares exact
operator/overload strings and defined XNNPACK API symbols, using the pinned
compiler's node-to-API interpretation. Neither a name nor a symbol proves
initializer execution, per-dtype dispatch, delegate load, device selection or
numerical parity. This source is specific to the pinned archive, not a verifier
for arbitrary PTE/FlatBuffer inputs.

The next build gate is the Linux-host APK path (not renaming the lab
library). `tools/build_android.py` already chooses a Linux Android build,
but the inference preparation currently selects Windows CMake/Ninja and
NDK directories before that choice. Make this path use pinned Linux tools
and the real Android NDK toolchain, preserve the existing assets/notice and
APK guards, and keep physical execution and backend/quality evidence separate.

## Observed static comparison

The fresh source build reproduced the G106 optimized JNI library byte for
byte. All 13 operator/overload names are present as NUL-delimited strings in
that ARM64 ELF. The same build's generated registries account for six merged
ATen entries and one quantized entry; four primitive entries and two LLM
entries match the pinned native registration sources. The link map includes
initializers from each of those archives. The five XNNPACK API entry points
used by the eight node classes are defined. The
[static receipt](android-archived-qwen-operator-inventory-20261208.json)
includes 394/394 checked weight/scale references and reproduced byte for byte
on a second analyzer run. A wrong PTE and a same-size mutated JNI library
were rejected with exit 2 and no JSON output. No APK was built or executed.
