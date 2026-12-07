# Paired scoring method for one new bilingual confirmation

WORK-0006, run `goal-dev-confirm-paired-gate-20261207`, baseline
`a0338e6466a8bc2b489c1e5307e8f28fe8c8599e`. Applies G66-Q5 and follows
the [overlap screen](dev-confirm-isolation-20261207.md). This freezes the
scoring method before any score on a new sourced cohort. It is not a
dataset choice, candidate recipe, security gate or release decision.

Input: one digest-pinned JSON file with `schema_version: 1` and `groups`.
Each group has a unique `group` and independently verified
`source_cluster` (canonical origin fingerprint under the cohort
procedure), one of the same seven topic labels and `predictions` maps
for `unchanged_qwen`, `candidate` and `train_only_nb`. Every arm must
contain exactly `eng_Latn` and `hun_Latn` for the same bilingual group.
Reject missing, duplicate, differently sourced or unsupported rows before
scoring; the tool checks structure/fingerprint uniqueness, not the
external source identity or rights. No stochastic retry or skipped error
may silently remove a paired row.

## Scoring and decision

- Use fixed seven-class unweighted macro-F1 per language/arm. Primary
  contrast is candidate minus unchanged Qwen, with equal language weights.
  Train-only character NB is a strength control: always publish its
  aggregate results and deltas, not an arm that changes the primary gate.
- The minimum is 12 distinct paired origin groups for each class (84 total
  before support above the minimum). This is an eligibility floor, not a
  power or sample-size guarantee. Additional power/support planning may
  require more. The scorer reports inadequate support as inconclusive.
- Draw 2,000 stratified bootstrap replicates, sampling whole source
  groups with replacement within true-topic strata at fixed observed
  counts and carrying both languages and all arms together. Sort groups
  by frozen ID; seed Python's RNG with 20261207. Report nearest-rank
  percentile bounds (ranks 50 and 1,950) for the mean and each language
  primary contrast. The point deltas are rational before decisions.
- The exploratory gate requires mean gain ≥ .03, neither language's
  point delta below -.02, and paired mean lower percentile above zero.
  A mean interval with width at most 1e-12 is inconclusive, not passing.
  These descriptive intervals do not prove simultaneous language
  non-inferiority or generalization. Neither the NB comparison nor
  this design alone justifies attribution to a federated update:
  add matched local-only/pooled/Fed controls for that claim.

Before first real evaluation, separately freeze immutable corpus provenance
and license review, source isolation, label mapping, candidate and prediction
generation recipes, pinned Qwen and NB controls, and handling of runtime
failure. Report both languages and all arms on one pass, without tuning on
the confirmation cohort. The locked test, device and privacy gates remain
untouched. This test harness accepts only already-produced label values
and does not run inference or emit individual predictions.

## Observed method checks

```sh
python3 -m unittest discover -s tests -p test_score_dev_confirm_paired.py -v
python3 tools/score_dev_confirm_paired.py PREDICTIONS.json --predictions-sha256 EXACT_SHA256
```

Four focused tests passed on Linux Python 3.12.16: stable order-independent
sampling, known synthetic improvements and NB separation, large overall gain
not hiding HU regression, insufficient and degenerate support, and invalid
cluster/pair rejection. A direct CLI run on 84 hand-assigned synthetic groups
exited 0 with +.25 mean delta, interval [.1571,.3502]. This is a check of the
scoring code, not a Qwen result. No new corpus was selected, no locked test or
model run and no independent exact-revision approval.
