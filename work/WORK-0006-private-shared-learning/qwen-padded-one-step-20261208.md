# Public Qwen padded-worker one-step evidence

WORK-0006, G119, run `goal-qwen-padded-one-step-20261208`, source parent
`7cc02f3daaf4ccb37aeba6d5f151ae92ed2324d2`. This is a local CPU check;
an authorized physical Android/Linux pair was unavailable.

The existing [unpadded Qwen control](qwen-one-step-control.md) already used
unequal counts. G119 keeps the same model, examples, initial adapter and
tolerances, but exercises actual **batched** Qwen forward/backward paths
with right padding and then with seven additional masked columns per
row. The independent pooled oracle still forwards individual unpadded
prefixes. Local reference gradients are checked separately so errors in
two padded workers cannot cancel and pass the pooled check. The shared
local reducer merges both gradients and one-step B tensors in both
orders; equal-worker weighting is a deliberate negative control.

## Reproduce

Use the repository-pinned Linux CPU inference environment and complete local
checkpoint, with the two verified bilingual train files at `SIB_ROOT`.
The measurement records scalar error norms and hashes, not examples,
logits, updates or model files.

```sh
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 "$PINNED_PYTHON" -I -B \
  tools/qwen_freeze_a_padded_one_step.py "$SIB_ROOT" "$MODEL_ROOT" "$NEW_RECEIPT"
```

See the [frozen recipe](qwen-padded-one-step-control.md) for precise
acceptance criteria. No dev/test evaluation, participant networking,
Android execution, privacy validation or activation is part of this test.

## Observed result

The pinned Linux CPU invocation exited 0 (36.21 s for the measured
comparison and final state check; checkpoint loading excluded). Both arms
counted 4 and 6 valid targets. Masked padding counts were 214 / 499 and
242 / 541. The worst local gradient difference was 3.58e-7 absolute
or 3.70e-6 relative L2. Both worker orders and both padding widths gave
3.95e-7 absolute / 2.69e-6 relative L2 for the weighted pooled gradient,
and 3.96e-9 absolute / 2.70e-6 relative L2 for B. All passed the predeclared
1e-5 absolute and 1e-4 relative limits. Equal-worker weighting missed the
pooled gradient by 7.93e-3 absolute / 9.66e-2 relative L2, failing both
limits. The initial adapter and frozen model fingerprint were unchanged.
This is one public-train-only SGD step, not multi-step equivalence.

[Scalar and hash receipt](qwen-padded-one-step-20261208.json). This WIP
measurement has no independent release or security review.
