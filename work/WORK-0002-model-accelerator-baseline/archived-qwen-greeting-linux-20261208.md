# The archived Android Qwen repeats the public greeting on Linux

WORK-0002, G127. The unmodified 468,633,472-byte 8da4w PTE and 11,422,654-byte
tokenizer are the pins packaged in the December product test APK. The probe
recovered only those bytes from the verified older archive, not its native
libraries. The earlier phone answers remain historical. This test never ran
the Android APK, JNI, or a phone.

## Controlled comparison

On Linux x86-64, CPython 3.12.16 and Torch 2.14.0+cpu, the probe hashes the
exact ExecuTorch 1.5.1 wheel and 35 installed wheel members before importing
the runner. It uses the unchanged G01 frame, temperature zero, no echo or
injected BOS/EOS, and a 128-new-token budget. It restricts affinity to four
logical CPUs, but does not measure the native thread pool size. Nothing about
the model or tokenizer is changed between these profiles:

| Profile | Measured result |
| --- | --- |
| Unmodified wheel import | Method load fails. Three operator names were observed missing: quantized embedding, cache update, and custom SDPA. |
| Also load the wheel's own verified quantized library | No longer reports the missing embedding. Cache update and custom SDPA are still reported missing; no answer. |
| Also load the same wheel's verified custom-ops library | Inference completes; 20 prompt tokens, 128 callback chunks, 267 trimmed UTF-8 bytes. Most repeated word trigram occurs 11 times (failure threshold: 3). No decoded stop marker or directive/protocol fragment was observed. |

The historical A72 CLI and app gave a different answer: 258 bytes and maximum
trigram frequency 38. The pinned HF FLOAT diagnostic did not repeat. The
Linux result shows the **same kind of failure on the exact packaged model
outside Android**, not matching answer bytes, not a causal isolation of
quantization from cached attention/runtime, and not an observation of the
new APK. The native runner's raw generated-count stat is 127; the prompt
prefill emits a first callback separately in this runner. The receipt
records both numbers instead of inferring the Android stop reason or EOS ID.
Human coherence and general quality were not rated. Two fresh processes
in the fully registered profile gave the same response digest and bounded
observations (except elapsed time: 6.093 and 6.265 seconds, both including
the runner's lazy load). This is not a mobile or general-purpose benchmark.

## Reproduce

Run in the existing isolated Linux CPython 3.12 ExecuTorch export venv:

```bash
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 timeout 180 "$PYTHON" -I -B \
  tools/check_archived_qwen_greeting_linux.py --model-dir "$EXACT_ARCHIVED_ASSETS" \
  --wheel "$EXECUTORCH_WHEEL" --profile wheel_with_quantized_and_custom_registration
```

The other two profiles preserve the negative controls. Six focused host
tests check fixed inputs, absent/raw output, boundary markers and native
log filtering. Only bounded digests, counts, flags and allowlisted
missing-operator diagnostics are retained in the [receipt](archived-qwen-greeting-linux-20261208.json).
No raw answer, owner data or device logs were saved. The run did not change
project dependencies, the model pin, the APK, or the physical acceptance gates.

This new host path can be reused for a preregistered candidate comparison
on actual generated output, in addition to the distinct held-out and
physical device gates. Do not equate suppression of repetition on one
prompt with quality; retain unchanged G01 and unchanged float controls.
