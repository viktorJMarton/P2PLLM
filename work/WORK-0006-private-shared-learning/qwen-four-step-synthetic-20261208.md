# Four-step Qwen drift diagnostic on new synthetic shards

WORK-0006, G124, run `goal-qwen-four-step-synthetic-20261208`, source
parent `5de433283fabd3aa1bc652feb8a4ce815dbc0b99`. A separate Android
and Linux peer were not available.

Used the [predeclared method](qwen-four-step-synthetic-control.md) and
[new fixed original examples](qwen-four-step-synthetic-fixture.json).
This does not rerun or retune the public SIB-200 two-step case. It keeps
both separation floors, the model and rate, but changes the examples
and step budget together; comparison with G121 cannot isolate the
effect of either change. The two-step CLI was preserved against its
historical result when extracting the shared four-arm driver.

```sh
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 "$PINNED_PYTHON" -I -B \
  tools/qwen_freeze_a_four_step_synthetic.py "$MODEL_ROOT" "$NEW_RECEIPT"
```

This control checks numerical training trajectories in one process on
Linux. No held-out quality, personal data, weight export, networking,
privacy, mobile training or adapter activation is involved.

## Observed result

The pinned Linux invocation exited 0 in 94.907 s for the comparison and
final state fingerprint, excluding checkpoint loading. The four arms each
counted 40 valid target evaluations. Synchronized-versus-pooled B through
all four steps stayed at or below 1.01e-7 absolute / 3.73e-6 relative L2.
The delayed B matched its own oracle within 9.92e-8 absolute /
4.30e-6 relative L2. Delayed B versus synchronized B differed by
1.24e-4 maximum absolute / 1.47e-3 relative L2, clearing both frozen
separation floors for this fixture. A and the base remained unchanged;
temporary B was reset and detached.

This provides a measured counterexample to treating delayed merge and
per-step synchronization as interchangeable at this fixture's bounds.
It does not tell which adapter is more useful. The earlier G121 result
remains inconclusive on its original samples and budget.
[Scalar and hash receipt](qwen-four-step-synthetic-20261208.json).

The original two-step CLI was separately run with the pinned SIB-200 **train**
files using the extracted driver. It again exited 3; all scalar/error,
identity and outcome fields matched the committed G121 receipt exactly
after omitting only checkpoint-load and elapsed wall times. No SIB-200
rows are included here. Two focused host tests also passed: fixture shape
and digest, and a one-byte mutation rejected before loading Qwen.
