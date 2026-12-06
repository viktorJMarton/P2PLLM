# Public HU/EN Qwen adapter pilot (frozen v1)

Status: registered before model scoring or fitting. This is a lab comparator,
not an activation, quality, legal, privacy or commercial release decision.

- **Inputs.** Qwen3-0.6B safetensors/tokenizer at the existing immutable
  WORK-0002 pin, and [SIB-200](https://huggingface.co/datasets/Davlan/sib200/tree/38977a667f6fc264d5c26ec57a01e16db040b358)
  at `38977a667f6fc264d5c26ec57a01e16db040b358`. Use the 701/99/204 audited
  train/dev/test FLORES groups and the two fixed client train shards.
  Keep both translations together. Use only train for gradient updates;
  dev for all tuning and feasibility; never use test for thresholds, model
  selection, stopping, or adapter tuning. Unknown base-model exposure remains
  a limitation. No raw text, predictions by group, or weights in Git.
- **Prompt/target.** Use `tools/sib200_pilot.py` exactly, including its
  language-specific instructions, seven letter-to-topic assignments, framing,
  512-token cap including the label, and no truncation. Same token ID for each
  label at every valid boundary. Reject an unencodable sample; do not silently
  drop it, alter eligibility, or accept a smaller evaluation cohort.
  Training: normal full-vocabulary next-token cross entropy. In the shifted
  causal loss, only the one final class token is supervised; ignore all
  prompt and padding positions and do not add a supervised EOS.
  Evaluation: one forward pass, select the largest finite next-token logit
  among the seven verified label IDs; first letter on an exact tie. Do not
  sample, use temperature, use free-text matching, or infer a missing label.
- **Engineering control first.** On a small public subset, freeze model,
  tokenizer, head/layer selection, basis A and B0 checksums, scale, batching,
  group order, masks and exact effective settings before running the
  one-step equivalence check. Same union of valid supervised target tokens
  and plain SGD from a common start; no dropout, clipping or optimizer state.
  Normalize unnormalized gradients by counted target tokens. Fail on zero
  valid supervision, nonfinite gradients, or changes in frozen weights.
  Compare independently pooled gradients: max absolute error <= 1e-5 and
  relative L2 error <= 1e-4 (denominator max(pooled L2, 1e-12)) in FP32.
  These limits govern the numeric smoke only and are not privacy claims.
- **Utility comparison.** Freeze a fitted procedure on dev before test, and
  record its seed/optimizer/budget/checksums. Compare unchanged, local-only
  with equal total supervised-token exposures across the predefined local-only
  fits (repetitions have less unique data, report this), pooled with the same
  union/exposure as federated, and federated at the same global exposure.
  Report each local-only arm; do not choose a test-set winner as comparator.
  Match labeled exposures and report train tokens/wall time and communication
  separately; equal gradient exposure is not equal FLOPs or wall time. Compare
  all arms on the same held-out groups and report failures, not just successes.
- **Metrics and signal.** Report macro-F1 over the seven classes and exact
  label accuracy separately for Hungarian and English. Primary effect: mean of
  the two per-language macro-F1 deltas. Use 2,000 paired, non-stratified
  bootstrap draws (fixed seed 20261206), resampling FLORES IDs so translation
  pairs and the two compared arms stay together. Absent-class F1 is zero;
  use the floor-index empirical 2.5/97.5 percentiles. Pilot improvement over
  unchanged requires >= 0.03 mean gain, no language losing more than 0.02,
  and lower confidence bound > 0. Report comparison to pooled and local-only
  separately; matching pooled does not mean federation adds intelligence.
  Group bootstrap reflects uncertainty on this corpus for fixed checkpoints,
  not uncertainty over training seeds or a guarantee of rollout utility.
- **Separate G01 gate.** G01 comes from the existing public greeting fixture,
  not SIB-200. Keep its known prompt unchanged. Require no pathological
  repetition or directive fragment and a separately recorded human quality
  judgment before claiming usable greeting behavior. Never use G01 as a
  training sample or hide its failure with topic-classification scores.
  Android split-artifact activation/restart/rollback and a qualified privacy
  profile remain independent gates.

The tokenizer-only check uses train/dev and emits only counts and hashes;
its implementation does not read test labels or prompts. The scoring
functions operate on topic code maps, not on raw texts.
