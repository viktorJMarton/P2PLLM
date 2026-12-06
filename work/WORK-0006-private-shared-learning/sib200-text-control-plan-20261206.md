# Frozen public dev text-substitution diagnostic

Follows G54-Q2. Test whether semantic continuation scores on the existing
99 bilingual development groups depend on the input text, rather than only
on the localized menu. This does not train, select or approve a rubric.

Use the same pinned CPU model/runtime and semantic candidate tokenizer,
instructions and neutral priors as the cold repeat, only with the previously
reported neutral-adjusted scoring objective. Compare matched text with the
same-language text from a different group, still scoring the original
anchor's true class. Build one bilingual assignment shared across languages:
sort group IDs by SHA-256 of ASCII `sib200-text-control-v1:20261206:<id>`
(with ID breaking ties), and map each member to its successor, wrapping
once. Ignore labels for assignment and allow same-topic substitutions. Pin
the resulting compact JSON digest of pairs sorted by anchor ID before
inference. Every text is used once per arm, so there is no need to evaluate
the same input twice. Do not select among permutations or filter rows.

Per language report macro-F1 and accuracy for both arms, winner flips,
and the mean anchor true-class margin (its neutral-adjusted score minus
the highest competing class score). Report descriptive 95% resampling
intervals for each mean margin delta using 2,000 common anchor resamples
and the existing frozen bootstrap seed, plus the same interval for the
EN minus HU difference in those deltas. A single assignment and shared
donor/anchor texts mean these are conditional descriptive intervals, not
independent-population confidence or a p-value. Report group counts and
same-topic substitution count; store no text, row score or row prediction.

Require the standard neutral and first-real-text cache/oracle/reversal
tolerance in each language, exact matching-arm aggregate agreement with
the archived cold repeat, and an unchanged model-state fingerprint.
Fail closed if any gate differs. Do not open the final test and do not
infer a quality fix, language-independent behavior, device acceptance,
adapter improvement or privacy from this diagnostic.

Frozen assignment: `d9cbbbe4818edd76b7344c678b08646fe6901bb8f2f26a59c711b36574b5f5c6`. Cold repeat receipt: `65e100548e5650f581be713e9599e4c490338fdee1f5f2e882d4c76b5367fddc`.
