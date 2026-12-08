# Public Qwen two-step synchronization and delayed merge

WORK-0006, G121, run `goal-qwen-two-step-20261208`, source parent
`6f7ae90f8ba30795c4817fa7f9aa3c83982151cf`. An authorized physical
Android/Linux pair is not available in this run.

The [frozen method](qwen-two-step-control.md) follows the G120 Math
handoff and extends the [prior one-step measurement](qwen-padded-one-step-20261208.md).
All arms use two steps of plain SGD from the same frozen A and initial B,
on two fixed disjoint public SIB-200 train shards with 4 and 6 supervised
targets. Twenty target evaluations per arm are the same exposure budget,
not equal wall time, operation count or independent data. The learning
rate is fixed to 1/8 for this numerical diagnostic and is not a
recommendation for model training.

The synchronized workers combine their updated B after each step; the
delayed workers each take both steps from their own intermediate B before
one weighted merge. An unpadded pooled gradient oracle independently
recomputes each step on the union of examples. A distinct unpadded delayed
oracle recomputes both worker trajectories individually and combines the
two final B values in FP64 before converting to FP32. Every arm runs in
one process; none exercises real peer transfer.

## Reproduce

```sh
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 "$PINNED_PYTHON" -I -B \
  tools/qwen_freeze_a_two_step.py "$SIB_ROOT" "$MODEL_ROOT" "$NEW_RECEIPT"
```

This reports scalar errors and public artifact digests only. It does not
write adapter weights or evaluate held-out examples. Numerical separation
does not identify which final adapter, if any, is better on unseen
Hungarian or English tasks. It is not proof of privacy, activation,
mobile training, network behavior, or a release.

## Observed: reference checks passed, separation inconclusive

Pinned Linux CPU runtime produced [the scalar receipt](qwen-two-step-20261208.json).
The command exited **3 (inconclusive)** by contract, not an execution
failure. Measurement and final fingerprinting took 65.331 s, excluding
checkpoint loading. Each of the four arms had 20 valid target evaluations.

| B comparison | Max absolute error | Relative L2 error |
| --- | ---: | ---: |
| Synchronized vs pooled, step 1 | 4.94e-8 | 2.69e-6 |
| Synchronized vs pooled, step 2 | 9.69e-8 | 2.76e-6 |
| Delayed vs delayed oracle, final | 8.57e-8 | 2.47e-6 |
| Delayed vs synchronized, final | 1.29e-5 | 2.45e-4 |

The first three rows satisfy both reference bounds. The last row crosses
the 1e-5 absolute separation floor but misses the predeclared 1e-3
relative floor. That does not show the two procedures are equivalent,
nor that they separated by the combined criterion. The base and A
fingerprints were unchanged; the temporary B was reset and detached.
We did not adjust the recipe or repeat it with a new rate after the
result. A new discriminatory fixture needs its own preregistered
rationale rather than lowering the floor on these same data.
