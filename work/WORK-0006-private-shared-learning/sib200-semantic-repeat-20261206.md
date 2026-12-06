# Cold-process repeat of frozen Qwen semantic diagnostic

WORK-0006, `goal-sib200-semantic-repeat-20261206`. Do not choose a score
objective from the dev results. The model revision, data, replay recipe,
cached-versus-uncached guard and original letter comparator are unchanged.

Run `tools/sib200_semantic_continuations.py` from the exact pinned offline
Linux CPython 3.12 environment, using the existing two dev files and local
model snapshot, in a fresh process. Then compare its new receipt:

    python tools/check_sib200_semantic_repeat.py NEW_RUN.json COMPARISON.json

The comparator verifies the exact committed reference digest and the
candidate's scope, runtime/model/tokenizer/cohort identity and all four
two-part parity checks. Then it compares the aggregate score tables,
paired resampling summaries, candidate lengths and label histograms
exactly. Wall time and exact magnitudes below the unchanged numeric
guard are intentionally not equality inputs. New evidence is aggregate
and hashes only. Receipt agreement is not a proof of independent
authorship or identical per-group outputs, and cannot validate the final
test split or establish model improvement.

The separate first iteration-51 parity failure remains recorded. A new
match would not erase it or settle its cause. Both languages continue
to be assessed against independent baselines.

## Observed

The [fresh CPU process](sib200-semantic-repeat-run-20261206.json)
finished in 347.528 seconds and exited 0.
The [comparator](sib200-semantic-repeat-comparison-20261206.json)
exited 0 with equal all three aggregate tables. The maximum absolute
oracle discrepancy was 0.0000371933 under the unchanged 0.0003 bound;
candidate-order reversals differed by zero on the four checked anchors.
The neutral adjustment again reached 0.5577 English and 0.1759 Hungarian
macro-F1, still below the train-only character comparator in both.
This supports aggregate stability under the pinned Linux setup, not
general usefulness, a new product prompt, phone behavior, or learning.
The first failure remains unresolved; prioritize a different
predeclared hypothesis or real device work rather than repeating this
scoring variant without new controls.
