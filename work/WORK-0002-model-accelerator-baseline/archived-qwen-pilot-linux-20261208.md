# Exact archived Qwen on the frozen 13-case Linux pilot

WORK-0002, G128. Direct follow-up to the [G127 Linux G01 reproduction](archived-qwen-greeting-linux-20261208.md).
Use the same unmodified PTE, tokenizer, Linux runtime wheel and explicit
quantized/custom registrations. Do not select or install a candidate model.

## Protocol fixed before results

Run the existing G01/HU01–HU12 public fixture, in its existing order, twice.
Each case runs in a fresh process, sequentially, to isolate prompt/cache
state. Use the same non-thinking framing, temperature zero, no prompt echo,
128-token budget, affinity of four allowed host CPUs and 180-second
per-process timeout. The wrapper keeps a failure in its original slot;
it does not retry, drop cases or shrink the denominator.

Use the existing exact predicates and strict JSON predicate for their
seven cases. The other six require human review, including the separate
G01 coherence gate; no human score will be inferred here. Report the
frozen repetition threshold of three and directive/protocol flags
separately. A deterministic match does not erase any independent failure.
Compare both runs' sanitized rows and report any differences, not just
matching totals. Compare reference baselines only descriptively because
the runner and representations differ.

Reproduce in the same pinned isolated ExecuTorch export venv:

```bash
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 "$PYTHON" -I -B \
  tools/run_archived_qwen_pilot_linux.py \
  --model-dir "$EXACT_ARCHIVED_ASSETS" --wheel "$EXECUTORCH_WHEEL"
```

The worker verifies the exact assets, wheel and installed runtime
components. The batch validates the fixture, runtime and asset identities
again against each worker's sanitized receipt and emits only the allowlisted
fields. A completed diagnostic means observations exist; it does not mean
the model answers are correct or an Android or product gate passed.

## Observed results

Both runs completed all 13 cases and produced byte-identical sanitized
JSON. All seven exact/JSON predicates failed in both runs. Six fixtures
triggered the pre-existing repetition flag (G01, HU02, HU03, HU04, HU05
and HU10); none showed a directive/protocol fragment. G01 matched G127's
trimmed answer digest exactly, with 267 bytes and maximum repeated word
trigram count 11. HU04 was the most repetitive of this sample, count 41.
This is evidence that the measured failure is not confined to the greeting.

The [previous pinned Linux FP32 reference](linux-greedy-pilot-20261205.json)
matched two of seven exact predicates (HU04 and HU11), while the exact
packaged export here matched neither. No trimmed answer digest matched
between the different Linux lanes. Their runner, representation and some
execution conditions differ, so this is not a quantization-only ablation
or attributable proof about the Android app. The older 0/7 A72 result is
historical and not a test of the current APK. No human rating, latency
claim, quality improvement, model switch or device run.

Four new focused tests cover predicate reuse, wrong fixture/runtime
rejection, fixed denominators, and sanitized worker timeouts. The
[portable receipt](archived-qwen-pilot-linux-20261208.json) retains both
complete run summaries and their per-case comparisons without raw answers.
Use this baseline to evaluate a separately pinned candidate on the same
host path without retuning the cases. A promotion still requires independent
held-out quality and real-device validation.
