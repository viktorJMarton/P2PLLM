# Frozen SIB-200 dev-only semantic continuation diagnostic

Fixed recipe declared before model scoring. WORK-0006; no adaptation
or training, no data splits other than the two locked 99-row dev files.
The original Qwen3-0.6B CPU runtime, tokenizer, 512-token cap, disabled
thinking wrapper, and original A–G comparator stay unchanged. Acceptance
gates are not altered.

Semantic labels use the seven exact localized menu labels already in
the original pilot. Drop the codes in the menu and request exactly one
listed topic. Use the same rendered chat boundary; append the exact
label with no terminator or added separator. Jointly tokenize, require
the canonical prefix to be unchanged, and require nonempty distinct
candidate tails. Do not repair a boundary disagreement after scoring.
For each candidate, collect its teacher-forced continuation token
log-probabilities in FP32, not the prompt or right-padding positions.

Report three predetermined distinct objectives, not a post-hoc winner:
sum log probability, mean log probability per token, and sum log
probability minus the corresponding sum under the same template with
the fixed neutral text `—` replacing the input. Report token lengths
and histograms. Preserve original code order as a deterministic
tie-break. Reproduce the exact archived original codes by digest.
Compare each arm against that comparator on paired FLORES groups; use
the existing 2,000 resamples preserving both languages in each group.
Saved evidence is aggregate and digests only; no payload text, group
predictions, tokens, logits or model outputs.

To reduce repeated prefix work, reuse the exact same prefill in a
batched teacher-forced suffix. Check its scores against independent
full no-cache continuations on the first pinned group and neutral
text in each language (absolute score difference at most 0.0003),
and check a reversed candidate computation order on those fixtures
with the same numeric bound. Differences in score objectives are not
evidence of model learning or selection of a better product prompt.
If comparisons fail, the diagnostic has no valid full outcome.
