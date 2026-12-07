# Confirmation-cohort contamination screen

WORK-0006, run `goal-dev-confirm-isolation-20261207`, baseline
`fda2c0dfa92e3a7002002d159032acf5819ba232`. G60-Q5 recommended ending
tuning on the original 99 development groups. This offline screen is a
precondition for a new bilingual dev-confirm slice, not a selection of a
dataset, scoring recipe or release threshold. It never runs a model.

The candidate must be a separately pinned JSON array of 1–256 bilingual
groups. Each contains a unique `group`, a `source_cluster` (SHA-256 of a
canonical upstream original source-cluster locator, shared among translations
or extracts from the same origin), one known `label`, and `translations`
keyed by `eng_Latn` and `hun_Latn`. The inputs must be public and independently
license-checked before staging a real cohort; no candidate text, locator,
per-row output or predictions are written to the project. Reject or resolve
source grouping before scoring, not after reading the results.

Compare both languages across the four pinned SIB-200 train/dev files
(701+99 groups, 1,600 texts). Never open the reference test paths. Among
different candidate groups, reject repeated source fingerprints or duplicate
text. For references and inter-group text, compare Unicode normalized and
case-folded strings; punctuation and spacing are collapsed. Nonexact pairs
are flagged at character 5-gram set Jaccard ≥ .85, with at least ten unique
grams per side. Return only counts of affected groups by check; exit 0 means
no overlap was detected, 1 means overlap, 2 means invalid/unpinned input.
This heuristic will miss paraphrases, translations that have been regrouped
or parts copied into sufficiently long text. It can flag genuine similar
subjects. It does not verify how source fingerprints were created or compare
source metadata with an independently authenticated SIB source inventory.
Do not treat a zero count as proof of independence.

Before the first actual score, document upstream dataset, revision, licence,
construction dates, independently audited source spans/groups and
translation provenance, and provenance coverage gaps. Separately freeze
label mapping, inclusion rules, one recipe, unchanged Qwen and train-only
character NB comparators, per-language decision thresholds, and paired
uncertainty method before looking at outcomes. Report both languages and all
comparators once, without retrying on the same confirmation cohort. The
locked final test stays untouched. G01, physical-device, activation, privacy
and release gates are unchanged. No source was selected in this iteration.

## Observed checks

```sh
python3 -m unittest discover -s tests -p test_audit_dev_confirm_isolation.py -v
python3 tools/audit_dev_confirm_isolation.py SIB200_ROOT CANDIDATE.json --candidate-sha256 EXACT_SHA256
```

Five targeted tests passed on Linux Python 3.12.16. The CLI ran with the real
pinned train/dev reference bytes and three temporary single-group inputs:
a fabricated bilingual pair cleared the text screen (0); an intentional
copy of a train group was rejected with one train match (1); an intentional
copy of a dev group was rejected with one dev match (1). Fixtures were
discarded, no external cohort imported and no new scores, privacy or model
improvement claimed. Exact-revision review remains pending.
