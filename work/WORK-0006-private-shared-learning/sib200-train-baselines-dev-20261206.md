# WORK-0006: Train-only comparators on the fixed bilingual development cohort

This diagnostic was specified before scoring the new comparators, with
unchanged Qwen's prior aggregate development results already known. It does
not change the [frozen pilot](sib200-public-pilot.md) or inspect test data.

Compare Hungarian and English separately on the same 99 paired development
groups used for unchanged Qwen. Fit on all 701 audited paired training
groups, per language, with no tuning on development. The constant
comparator predicts the most common training class, first code on ties.
The text comparator is a fixed multinomial naive Bayes model: NFC+casefold,
runs of Unicode alphanumeric characters separated by single spaces,
space-padding, character trigrams and four-grams (including spaces),
add-one likelihood smoothing over that language's training vocabulary,
add-one document class priors, ignore out-of-vocabulary features, first code
on exact ties. No weights or row-level data in the receipt.

Re-run the unchanged restricted-logit Qwen comparator and require both
ordered label digest values to match the prior receipt. Report accuracy,
seven-class macro-F1 and per-class actual/prediction/correct counts with
precision/recall/F1. Use the existing paired FLORES-group bootstrap for the
two differences against unchanged Qwen. These are diagnostic train/dev
comparators, not an adapter gain, privacy guarantee or deployment result.

[Aggregate receipt](sib200-train-baselines-dev-20261206.json).
