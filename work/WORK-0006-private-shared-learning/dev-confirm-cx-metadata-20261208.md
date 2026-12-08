# Check whether Wikimedia translation metadata can support a new HU/EN cohort

WORK-0006 iteration 88, run `goal-dev-confirm-cx-metadata-20261208`.
Parent `2b123e969de44eb5b1edc19cc7c7836f19c161e2`. This is a feasibility
screen for G87-Q1, not source selection, approval of terms, or a new score.

[Wikimedia Content Translation metadata](https://www.mediawiki.org/w/index.php?title=Content_translation/Published_translations&oldid=8284931)
exposes both page revisions, publication time and translation statistics.
The published date identifies the translation, not creation of the original
source. The service's manual-edit metric can include AI-assisted sections;
it cannot serve as proof of native translation quality. The
[Wikimedia reuse guidance](https://foundation.wikimedia.org/wiki/Legal:Wikimedia_Developer_App_Guidelines)
describes attribution and share-alike requirements and does not resolve
rights for any selected article excerpt. No text was downloaded; no
publisher or author was contacted. The [SIB-200 paper](https://aclanthology.org/2024.eacl-long.14/)
makes clear that its underlying parallel data is FLORES; reusing
Wikipedia-origin material therefore needs a stronger provenance check
than language alignment or a recent translated revision. The original
reference test stayed closed.

Other options have less tractable fit for this particular comparison:
[MLDoc publisher code](https://github.com/facebookresearch/LASER/blob/main/tasks/mldoc/README.md)
does not list Hungarian, [Hunglish LDC distributor metadata](https://catalog.ldc.upenn.edu/products/LDC2008T01)
covers broad domains but does not establish this seven-topic mapping or
this project's rights to a particular extract, and
[TED's official terms](https://www.ted.com/about/our-organization/our-policies-terms/ted-com-terms-of-use)
identify non-commercial/no-derivatives restrictions on relevant content.
None was added to the project.

## Measured bounded metadata search

Fetched only `list=cxpublishedtranslations`, using the publisher's
[documented from/to and offset parameters](https://en.wikipedia.org/w/api.php?action=help&modules=query%2Bcxpublishedtranslations)
at offsets 0 and 500, limit 500 per direction. Fixed inventory cutoff
2022 is exploratory, not a date of model or corpus independence.
Exclude a record from origin counts if either page revision is zero or
a title is empty. Duplicate translation IDs, inconsistent language
pairs or invalid calendar times fail the snapshot; comparing normalized
titles is only a rough overcount bound on unique origins.

| Direction | Rows observed on these pages | Missing required origin fields | Distinct recorded source titles | Distinct source titles with translation date ≥ 2022 |
| --- | ---: | ---: | ---: | ---: |
| English → Hungarian | 1000 | 190 | 810 | 2 |
| Hungarian → English | 454 | 0 | 449 | 301 |

The English-source pages were full and cannot establish the remaining
inventory. The second Hungarian-source response contained an empty
translation list. The four response digests in offset order, used only
to bind this observed result:

- English source: `31c2cef9ec11265edf3cfc127786a64038506dfcda7c77b2da32ee9ac570dd52`,
  `d52b0fffaecce08b949bd744639d553368a80c6d688e063da476e9eb109687a0`.
- Hungarian source: `4c570d50143e1812e00fa879bd865ba3f5dac91be1f6bb139bf5e60a01cce04f`,
  `bc69b5249c5a96c43ae022d61d8b5c9d81352bb7ee65c8ea830ae4eb99eba409`.

```sh
python3 tools/audit_dev_confirm_cx_metadata.py hu-en PAGE0.json PAGE500.json
python3 -m unittest discover -s tests -p test_audit_dev_confirm_cx_metadata.py -v
```

Aggregate outputs only. All three tests passed. No raw metadata, per-title
data, article text, or predictions committed.

**Next:** prioritize deeper *metadata-only* inspection of the
Hungarian-origin lead. Require separate article ancestry and rights
review, native-language alignment and blind seven-topic label QA, and
collapse variants by underlying source and event/entity before judging
support. Only the reviewed candidate can be tested for overlap and
pinned for the [paired runner](dev-confirm-cohort-runner-20261208.md).
301 titles do not imply 84 valid groups or coverage of any one class.
No scoring, Qwen independence, privacy or Android claim.
