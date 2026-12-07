# Freeze one bilingual Qwen routing candidate before new outcome access

WORK-0006, run `goal-dev-confirm-prompt-candidate-20261207`, parent
`0ca94ada5ee765c7dee0c1a78d08b8a4bdbbc056`.
Candidate ID `dev-confirm-whole-english-block-v1`. No sourced confirmation
cohort has been selected, accessed, or scored.

On existing development data the [crossed diagnostic](sib200-crossed-prompt-20261206.md)
found an exploratory +.2002 Hungarian macro-F1 with the full English block.
The subsequent [heading-only test](sib200-heading-only-20261207.md) did not
reproduce that direction. We freeze one **whole-block change**, not an
explanation of the gain. No edits to the unchanged model, data, default
prompt or production branch. Do not retry on the existing development
groups or open any locked test rows.

| Input | Unchanged Qwen | Candidate |
| --- | --- | --- |
| English | Existing English block and English neutral prior | Reuse the exact unchanged prediction |
| Hungarian | Existing Hungarian block and Hungarian neutral prior | Existing entire English block and English neutral prior; input text stays Hungarian |

The frozen candidate routes to the existing semantic continuation bytes,
label order, input encoding and token boundary rules. Scores are summed
continuation log probability minus summed log probability of that block's
same label on the same em-dash neutral input. Keep the existing deterministic
tie order and 512-token whole-sequence limit; do not truncate or drop rows.
The two neutral vectors and all three actually scored cells require the
existing maximum score error .0003 vs serial uncached and reversed-cache
orders. The neutral-adjusted winning class must also agree across all three
paths using each path's own neutral vector. Any invalid or unstable input
fails the complete cohort attempt, not just its row. No auto retry.

Bind the entire source tree of this recipe, including
`tools/sib200_semantic_continuations.py`, `tools/sib200_letter_order.py` and
the comparator and scoring sources, before running. Match the fixed
[cold reference](sib200-semantic-repeat-run-20261206.json) fields through
`tools/sib200_text_control.py`: Qwen revision
`c1899de289a04d12100db370d81485cdf75e47ca`, checkpoint/tokenizer/lock
digests and before/after model state; Linux x86-64, Python 3.12.16,
FP32 CPU, four threads, seed 0, Torch 2.14.0+cpu, Transformers
5.0.0rc1, eval mode. The third arm separately fits the existing
`sib200_train_baselines.fit` character 3/4-gram Laplace NB per language on
the pinned original 701 training groups only. No refit on the confirmation
cohort, no tuning threshold change, no extra candidate.

Follow the [source overlap precondition](dev-confirm-isolation-20261207.md)
and [frozen paired scorer](dev-confirm-paired-gate-20261207.md). Still to
freeze separately: an independently rights-checked source and immutable
cohort digest with native-level label/translation QA and origin grouping,
and a verified full-cohort runner enforcing the route, train-only
comparator, complete outcomes and exact EN equality. No public raw output.
With EN reuse, the equal-weight mean contrast is half the HU contrast on
every draw; mean gain ≥ .03 means HU gain ≥ .06. This is not a test of
English equivalence under a new block. A passing result would support a
prompt routing choice, not learned weights, federation, privacy or Android
quality. Report both absolute language scores and the non-Qwen comparator.

## Local verification

```sh
python3 -m unittest discover -s tests -p test_dev_confirm_prompt_candidate.py -v
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 "$PINNED_PYTHON" -I -B \
  tests/dev_confirm_prompt_candidate_smoke.py "$PINNED_QWEN_DIR"
```

Three unit tests passed (including near-equal logits whose changed winner
must be rejected). The pinned offline Linux FP32 CPU smoke exited 0 on one
invented bilingual input with stub NB. Exact loaded runtime and before/after
model-state fingerprint matched the cold reference. All three routing cells
passed numeric and winner parity; the English output was reused. No
observed cohort metrics, real trained NB execution, held-out rows, training
or Android evaluation.
