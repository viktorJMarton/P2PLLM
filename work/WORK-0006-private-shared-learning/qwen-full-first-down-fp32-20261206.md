# Linux Qwen one-projection FP32 path

WORK-0006. Run goal-qwen-first-down-fp32-20261206. Parent
15c4aba9372c65cd87b5652234d4544072ac24ba. This is a fixed-prefix
self-contained arithmetic experiment, unlike the [reference-row causal
intervention](qwen-full-seed-intervention-20261206.md). The input remains
one token tensor. There are no exogenous reference activations, no cached
decode, no hardware or quality acceptance, and no default artifact change.

## Reproduction

Use the [locked Linux environment](linux-split-export-preflight-20261206.md)
and exact [original](qwen-full-block-split-20261206.md) and
[tapped](qwen-full-boundaries-20261206.md) artifacts. The output directory
must not exist when running this tool.

    MALLOC_ARENA_MAX=2 MALLOC_TRIM_THRESHOLD_=65536 \
      python -I -B tools/qwen_full_first_down_fp32.py \
      --model-dir <pinned-local-qwen-snapshot> --params <pinned-executorch-config> \
      --baseline-dir <prior-private-original-artifact> \
      --tapped-dir <prior-private-tapped-artifact> \
      --artifact-dir <new-private-probe-directory> --receipt <local-receipt.json>

Reconstruct the original activation/weight graph and independently match all
196 signed int4/BF16 pack fingerprints to executed position and supported
FQN. Replace just block0 MLP down with the original FP32 SiLU-gate product
and a dense FP32 constant expanded from that exact signed-int4 matrix
and its stored BF16 group scales (zero-symmetric group 128, no bias).
Do not use the unquantized checkpoint matrix at that projection. The new
path uses different execution and accumulation as well as bypassing dynamic
8-bit activation quantization. For a separate, controlled arithmetic
contrast, on the same captured product and dense matrix compare the same
FP32 linear with raw and modeled qd8-dequantized activation.

Require exactly the other 195 ordered packed pairs, exact original B-only
PTD digests and a single serialized token input. Verify the constant is
present in the emitted program, the layer-0 boundary before this projection
is unchanged, and the original and variant A/B/A reopen and warm repeat
outputs remain exact. The variant is compared to both the unchanged BF16-scale-aligned packed
TorchAO model and a separately matched-precision TorchAO variant. Report both raw logits and paired B−A effect. Top-1 or
numerical closeness on one public five-token fixture is not utility.

The warm timing scope is 1×5 uncached forward only, same two threads on the
same Linux host, interleaved by lane and adapter; both artifacts expose the
same 56 residual taps when timing. The process first rehashes its artifact,
so setup is not a cold disk benchmark. Process peak RSS includes the host
runner and diagnostic outputs, and is not an Android RAM budget or steady
generation throughput.

## Observed: self-contained, not a general improvement

The variant changed exactly executed linear call 6 (zero-based). The
canonical 1024×3072 weight fingerprint matched, its expanded 12 MiB
constant was verified in the emitted program, the other 195 delegates and
both original PTDs matched in execution order, and A restored bitwise in
fresh processes. The tapped original produced both pinned final logit
hashes. The new PTE used 861,448,832 bytes: +10,960,000 bytes (10.45 MiB)
compared with the otherwise-equivalent tapped original. The pre-down
attention residual was bitwise unchanged.

From the same captured product in a common FP32 kernel, raw versus
modeled qd8-dequantized activation changed the output by up to 0.02475
and affected **all five** positions. This is a broader computation
change than correcting a single activation code. Compared with its
**matching-precision** reference, the variant's max block-0 post-MLP
error is at most 4.30e-6 and next attention at most 4.53e-6. In
particular, the earlier 0.000692 fixture mismatch no longer appears
against that like-for-like reference. The full suffix still diverges.

| Comparison, all five positions | A max / RMS | B max / RMS | B−A max / RMS |
| --- | ---: | ---: | ---: |
| Original native vs fixed packed reference | 1.04312 / 0.14581 | 1.34239 / 0.15018 | 0.66129 / 0.10959 |
| FP32-path native vs same fixed reference | 1.41659 / 0.19274 | 1.20580 / 0.19009 | 0.54610 / 0.08802 |
| FP32-path native vs matched FP32-path reference | 1.02154 / 0.14748 | 0.87796 / 0.14308 | 0.45850 / 0.08210 |

Against the fixed original reference, paired adapter RMS fell 19.7%,
but A and B logit RMS rose 32.2% and 26.6% respectively. A went from
five to four matching top-1 positions (B stayed five); the variant and
its matching-precision reference agreed on all five. Differently shaped
errors and another reference do not establish greater accuracy or user
value. Do not select this variant as the default. It should not be used
to relax the existing known exact-zero failure or performance, quality,
cache, peer protection or physical Android requirements.

[Complete aggregate receipt](qwen-full-first-down-fp32-20261206.json).
