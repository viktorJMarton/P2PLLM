# WORK-0006: Localize uncached R block-9 compact replay error

Run `goal-qwen-r-attention-row0-20261206`, parent
`5721b30e4829f1066eec31351787110d696795e2`. Pinned Linux CPU
ExecuTorch/XNNPACK, forced synthetic R, arm A, uncached route only.
The [prior probe](qwen-r-attention-seed-20261206.md) stopped on the common
row-0 compact replay error and did not exchange row 2. This diagnostic
does not relax that gate or infer the cached route from the common maximum.

Re-export the uncached program with output taps for the actual block-9
attention operands, pre-O, O, residual input and residual output. Reject
the result unless the archived all-196 executed packed pairs and both
PTDs are unchanged, the two identical contexts and a fresh reopen are
bitwise stable, the original logit digest and both archived residuals
match, and the actual mask is lower triangular. Reuse the exact compact
attention and projection programs from the prior experiment and require
the uncached residual error metrics to repeat.

## Observed

The tapped program passed the execution, provenance, causal-mask and
bitwise binding checks. The compact replay's original residual discrepancy
repeated exactly. Substituting **actual SDPA operands** reproduces native
pre-O bitwise on all five rows. Feeding actual pre-O into the exact compact
packed O reproduces native O bitwise, and direct addition of native O to
the incoming residual reproduces the tapped output bitwise.

| Zero-based row 0 comparison | Maximum absolute error |
| --- | ---: |
| Compact Q / K, each vs native | 3.814697266e-6 |
| Compact V vs native | 5.125999451e-6 |
| Compact pre-O vs native | 5.125999451e-6 |
| Compact O vs native | 1.764297485e-5 |
| Compact residual vs native | 6.103515625e-5 |
| Replay of each stage from its actual native inputs | 0 |

This identifies the upstream operand reconstruction as the first measured
mismatch in this uncached diagnostic, not a standalone SDPA, O or residual
add error on identical inputs. It does not isolate whether the first
difference originates in RMSNorm, Q/K/V projection or another earlier
part of the operand path. The row-0 mask permits only its own value,
making the V path the most direct next comparison. This result cannot be
extrapolated to the cached route or the later row-3/4 native discrepancy.
Next bind the cached route's actual block-9 operands and use true native
operand or full-graph intervention only after both natural no-op controls
pass. No row-2 exchange or cache changes were executed here.

Reproduce with unchanged pinned export environment and archived artifacts:

```sh
MALLOC_ARENA_MAX=2 MALLOC_TRIM_THRESHOLD_=65536 python -I -B \
  tools/qwen_r_attention_row0.py --model-dir MODEL --params PARAMS \
  --uncached-reference ORIGINAL_UNCACHED --traced-uncached FULL_BOUNDARIES \
  --traced-cached CACHE_BOUNDARIES --receipt NEW.json
```

[Aggregate receipt](qwen-r-attention-row0-20261206.json). No raw tensors
or model bytes are retained in the repository. No Android execution,
adapter quality, protected learning, or release claim.
