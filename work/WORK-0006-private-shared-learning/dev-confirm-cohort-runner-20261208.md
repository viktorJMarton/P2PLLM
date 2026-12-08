# Paired runner joins unchanged Qwen, frozen routing, and train-only NB

WORK-0006 iteration 87, run `goal-dev-confirm-cohort-runner-20261208`.
Parent `a7d457a1eaeeef3148e39f79d883afd1212708c9`. This joins the
[frozen whole-block route](dev-confirm-prompt-candidate-20261207.md),
[contamination screen](dev-confirm-isolation-20261207.md) and
[paired scorer](dev-confirm-paired-gate-20261207.md).
The MASCOT two-party test and the physical Android peer gate stay separate.

- Validate candidate bytes, schema, class support, and overlap before
  loading the model. The two reference splits used by the screen
  are train and dev only; the fixed NB comparators fit the 701
  pinned original train groups, separately by language.
- Check the pinned Linux CPU runtime and unchanged Qwen model state.
  Require the frozen candidate's three score/winner parity checks on
  each paired input and equality by reusing the English prediction.
  Fail the whole run on an exception; do not score partial output.
- After verifying model state at the end, return aggregate metrics
  only; no row-level text, prediction lists or identities are emitted
  by the measurement function. Dry plumbing tests use synthetic rows
  and fake scoring; the opt-in smoke uses one invented pair, not a
  cohort eligible for the paired gate.

No source or license selected. The runner is a Python integration
component, not a ready-to-run external benchmark. Require separate
source rights/provenance and translation/label review, frozen cohort
digest, and whole recipe revision before any new outcome access.
No independent cohort, original held-out test, model training,
adapter promotion, Android quality or privacy result follows.

```sh
python3 -m unittest discover -s tests -p test_run_dev_confirm_cohort.py -v
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 "$PINNED_PYTHON" -I -B \
  tests/dev_confirm_train_only_integration_smoke.py "$PINNED_SIB200" "$PINNED_QWEN"
```

## Observed

The three focused checks passed on Linux: 84 fabricated groups exercised
the complete aggregation plumbing; incomplete support and repeated
source groups stopped before either classifier was loaded; a simulated
changed model state prevented any aggregate from being returned.
In the pinned CPU integration smoke, actual Qwen and actual
character NBs fitted on the separate pinned 701-group train split
ran on one invented bilingual input. The three scoring paths passed
numeric and winner parity, EN was shared, the after-state matched
the original fingerprint, and the paired scorer correctly reported
insufficient support. The smoke returned no row predictions or
model-quality numbers; it was not a benchmark.
