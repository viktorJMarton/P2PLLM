# Public Qwen pooled budget diagnostic (v1)

Fixed before training: use the same pinned Qwen, dataset revision, balanced
28 training rows and their order, common frozen rank-2 A, zero B and sole
supervised target as the previous matched-exposure run. Measure the unchanged
model and one pooled trajectory: steps 1–2 at learning rate 0.2 (56 cumulative
exposures), then steps 3–8 at 0.8 (224 cumulative exposures). Each step is
plain SGD using the mean full-vocabulary target CE gradient across those
same 28 rows; no momentum, clipping, adaptive stopping or tuning during
the run. Checkpoint 2 must exactly match the previous pooled B digest and
all prior classification summaries; unchanged dev must match prior digests.
The stronger arm changes both steps and rate; it is not an isolated LR ablation.

Report mean train target CE and pooled gradient L2 for each pre-update step,
then mean target CE on train at the strong checkpoint. On the same frozen
99 paired dev groups per language, report mean full-vocabulary target CE and
mean target logit minus best other eligible logit (positive favors the target)
alongside classification, paired quality comparison and correct→wrong,
wrong→correct and wrong→different-wrong counts versus unchanged. Also record
B L2 and digest. Only aggregates and fingerprints are retained.

The development signal gate remains pre-existing: mean macro-F1 improvement
at least +0.03, no language drops more than 0.02 and paired bootstrap lower
bound above zero. Better train CE alone is not useful dev improvement. Better
dev CE/margins without passing classification only justify diagnosis, not a
claim or network comparison success. No test split, G01, physical network,
privacy, export, or activation. This does not change product acceptance.
