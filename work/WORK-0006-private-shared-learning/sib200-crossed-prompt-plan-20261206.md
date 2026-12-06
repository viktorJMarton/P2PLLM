# Frozen bilingual public development prompt-language control

Follow G54-Q4 after the label-blind text-substitution diagnostic. Use the
same exact public SIB-200 dev bytes, 99 paired groups, unchanged pinned
Qwen CPU model, localized candidate semantics, tokenizer and
neutral-adjusted objective. For each English or Hungarian text, use
both the existing English and Hungarian instruction-plus-menu blocks.
The block includes its heading, candidate language and associated neutral
prior. Decode the seven candidates to the same topic identities. Neither
input is translated, augmented or removed. Score each 2x2 cell once.

Require exact matching-language macro-F1 and accuracy agreement with
the earlier cold repeat, frozen model state, and the same cache/oracle
and reversal error bound on both neutral prompts and on the first input
in each cell. Never open the held-out split. Report per-cell metrics and
the switched-minus-matching macro-F1 per input language. Use the existing
paired group bootstrap seed and 2,000 common anchor resamples for
descriptive per-language intervals. Keep code, matrix and aggregate
statistics, not raw text, predictions or scores.

Screen a **future** fixed English instruction/menu for further inquiry
only if HU improves by at least 0.03 macro-F1 with lower interval above
zero; English remains on its original path and exact English matching
control is required. This is diagnostic, not model improvement or recipe
selection. A change to the whole block cannot identify which of the
instruction, heading, label tokenization or neutral prior caused it.
No training, flag changes to the pilot, product acceptance or deployment.
