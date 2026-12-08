# Blind bilingual review check before any new score

WORK-0006, iteration 96, run `goal-dev-confirm-blind-review-20261208`.
Parent `b8d03237f2d904704b5aadd0a57e1ed0099167ef`.
This is an offline metadata check for a proposed cohort. It neither supplies
reviewers nor replaces [source and overlap checks](dev-confirm-isolation-20261207.md).
No source, excerpt, license or reviewer was selected.

Before freezing a cohort, two independent bilingual reviewers should each
assign one of the seven frozen labels to HU and EN separately, then assess
whether both versions preserve the facts needed for classification. Blind
them to the proposed label, each other's votes and all model outputs.
Independently verify and group the origin. Do not copy model outputs into the
review packet. An adjudication procedure would require a separately agreed
frozen rubric; this first-pass checker does not adjudicate or relabel.

The local metadata JSON contains `schema_version: 1`, the exact
`candidate_sha256`, and one `groups` entry for each candidate group.
Each entry has `group`, `origin_review` (`verified` or `unresolved`),
and `votes` with `reviewer_1` and `reviewer_2`. A vote has `labels`
for both configured languages (one frozen label or `ambiguous`) and
`translation` (`equivalent`, `translation_mismatch` or `unresolved`).
Reviewer identity and independence are operator-verified; slot labels alone
are not proof. Only aggregate counts and input digests leave the checker.

```sh
python3 tools/check_dev_confirm_blind_review.py CANDIDATE.json REVIEW.json \
  --candidate-sha256 EXACT_CANDIDATE_SHA --review-sha256 EXACT_REVIEW_SHA
```

All four labels must agree with the proposed label, both translation votes
must be equivalent, and the origin must be separately marked verified.
Unresolved pairs do not count for either language. Keep 12 distinct eligible
origin pairs per label. If exclusions appear, the input cannot pass as the
final frozen cohort even with sufficient remaining support. Before any
model output, resolve or explicitly exclude whole pairs by the frozen
rules and re-freeze exact candidate and review bytes. If support is low,
report inconclusive; never refill or revise labels in response to results.
A consistency receipt is not review provenance, legal clearance, source
isolation, or scoring approval. Also run the existing overlap screen.

## Candidate leads from Research, not selected rows

G96-Q1 found the European Commission's
[post-cutoff Press Corner science example](https://ec.europa.eu/commission/presscorner/api/files/document/print/en/ip_26_2675/IP_26_2675_EN.pdf)
and a [Hungarian digital science lead](https://digital-strategy.ec.europa.eu/hu/library/study-eus-strategic-digital-technologies-next-eu-research-innovation-programme).
No matching Hungarian text was confirmed for the same science release, and
the Commission locale selector may return an English fallback on cultural
pages. Check actual languages, dates, source media and paragraph alignment,
topic specificity and the [Commission's notice](https://commission.europa.eu/legal-notice_en)
against each exact excerpt before choosing anything. No rights determination.

The [World Athletics competition result](https://worldathletics.org/competition/calendar-results/results/7212925?eventId=10229988&gender=X)
has a dated competition and event ID, not verified bilingual prose or an
excerpt grant. Treat it as a possible factual reference for independently
authored and cleared summaries, not a copied table or excerpt. Publisher
IDs are stable locators, not immutable source bytes. One championship is
not presumed to provide multiple independent origin clusters. Neither
lead demonstrates the frozen seven-label support.

## Observed

Five focused tests passed. The CLI classified 84 fabricated receipt rows
as structurally consistent (exit 0), a single ambiguous pair as
insufficient after dropping that label below 12 (exit 1), and an incorrect
review digest as invalid (exit 2). These tests were not a human review
and those texts intentionally do not represent an eligible scored corpus.
No model inference, real corpus import, locked test, device result, or
independent qualified review.
