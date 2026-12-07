# WORK-0006 evidence

No implementation, model benchmark or security evidence yet. Add reproducible commands/results when executed.

## Frozen-factor aggregation and synthetic learning probe, 2026-12-05

Run `goal-freeze-a-round-20261205`, baseline `dee710355ece094a17f8c794e0624e37dc645baf`.
Linux x86_64, Python 3.12.16; no third-party packages, model artifacts, user
records or network. `python tools/check_freeze_a_round.py` exited 0.
`python -m unittest discover -s tests -p test_freeze_a_round.py` passed 4 tests.

1. With the exact same base, starting B, fixed A and scale s, normalized
   accepted-cohort weights satisfy `s * (sum(p_i * B_i)) * A = sum(p_i * s * B_i * A)`.
   It also holds for increments relative to a shared starting B. Tested with
   signed rectangular matrices and unequal weights against the dense oracle.
   Separate averaging of two moving factors produces cross terms, including
   the tested sign-flip case (individual deltas both 2; naive aggregate 0).
2. A deliberately small linear fixture uses two non-overlapping feature
   partitions, frozen A, and one gradient step per participant. On two
   untrained magnitudes, mean squared error is 16 unchanged, 8 per local
   adapter, 4 combined; the factor and full-delta aggregates agree exactly.
   The combined fixture sees both partitions; it is not an equal-total-data
   comparison or evidence of improved Qwen, model generalization, or privacy.

Research and Math separately investigated the method and cross-checked the
aggregation property and restrictions before this probe. They used
[Freeze-A LoRA (ICLR 2024)](https://proceedings.iclr.cc/paper_files/paper/2024/hash/4e243e95c913b367775d71d7182b99d9-Abstract-Conference.html)
and [FLoRA (NeurIPS 2024)](https://proceedings.neurips.cc/paper_files/paper/2024/hash/28312c9491d60ed0c77f7fff4ad86dd1-Abstract-Conference.html):
stacking two moving factors can be exact but grows rank. Freeze-A instead
limits the trainable subspace, a quality tradeoff to measure. This research
exchange did not independently review the code or approve a privacy profile.

Next: pin model/tokenizer, adapter layout, base/starting adapter, frozen-A
bytes, scale and disjoint public corpus manifests. Before an actual Qwen run,
freeze HU/EN holdouts and regression metrics. Compare unchanged, local-only
with the same training budget, and combined, with a pooled public-data
control where feasible. Report paired quality and resource observations.
Stage a passing candidate on Android, verify it offline after restart,
and restore the previous immutable composition under a failure/rejection
test. Do not equate transport, arithmetic or signatures with privacy: in
a two-contributor round a recipient knowing its own contribution and the
aggregate can recover the other. Retain the block on personal-derived
updates pending a qualified profile, cohort/collusion analysis and review.

## Bilingual holdout split audit, 2026-12-05

Run `goal-sib200-split-20261205`, baseline `f9282c3fb98bcd21f49f5a3e086558c257be1766`.
The [pinned SIB-200 dataset](https://huggingface.co/datasets/Davlan/sib200/tree/38977a667f6fc264d5c26ec57a01e16db040b358)
is CC BY-SA 4.0 per its upstream card and is an isolated local evaluation
candidate, not a bundled dataset or commercial data-policy decision.
The [associated paper](https://aclanthology.org/2024.eacl-long.14/) describes
the multilingual topic-classification task.

The six original TSV files were read locally at that revision. The audit
checks each file SHA-256, rejects invalid/duplicate IDs, requires identical
FLORES group-to-label mappings in Hungarian and English, verifies that no ID
crosses the upstream splits, and deterministically stratifies training groups
between two disjoint clients. Both translations of an ID stay together.
Only counts and digests are recorded; no source text or model updates are
included in this commit.

| Group | Unique bilingual FLORES IDs | Sorted-ID SHA-256 |
| --- | ---: | --- |
| Train | 701 | `b6a8e73a0703a3157aa65131bbf9d66b9d10f720c8e4ce76b183f7317f819e78` |
| Dev | 99 | `d8f5a307e84262994ff53e52f2feb8f7faca1de8645b89a89a104410134c7387` |
| Test | 204 | `3796d2d1f86d1472b537232868d0d9e3917880dcbfbb68d4280740a80d21580c` |
| Train client 1 | 351 | `545ef9881a10228bb25cf3bf6562a06f18ee4092e3a0fcfae8996fde81af08de` |
| Train client 2 | 350 | `573484bc69031546c58bfe58ba5a39f773164824b9d8eea0019224adc6bf819f` |

On Linux/Python 3.12.16, `python tools/audit_sib200_split.py <data-root>`
exited 0 with the above results (data root contains the two language subdirs).
`python -m unittest discover -s tests -p test_audit_sib200_split.py` passed
4 tests, including disagreement, cross-split leakage, and ordering controls.

Future runs may use dev for experiment decisions, not test. Report per-language
macro-F1 and exact label accuracy, compare paired held-out decisions with
clustered uncertainty by FLORES ID (not as 408 independent groups), and retain
G01 as a separate regression. Record unchanged, matched local-only, pooled
matched-data/steps-budget and federated arms; tie fit/activation decisions to
pre-registered thresholds. Prior base-model exposure is unknown. This audit
did not train or run a model and does not establish quality, a privacy
profile, or acceptable use of any personally derived update.

## Exact pooled SGD control, 2026-12-06

Run `goal-freeze-a-pooled-control-20261206`, baseline `5c9937200d4dd066ac02fe820515518cde31ff9f`.
This is a fixed public synthetic linear-regression fixture, not a model or
network experiment. The same rank-one basis A, same starting B, unit adapter
scale and exact rational SGD step (1/10) apply to all three shards (1, 2, 4
examples). The loss is the sum of squared residuals divided by twice the
sample count. Test inputs are disjoint from training. The pooled reference
derives the gradient directly from the union's first and second moments; it
does not call local gradient or aggregation code.

The sample-weighted local gradient matches the pooled gradient exactly;
equal weighting of peers does not. One synchronized step, and two
successive synchronized steps, each match the corresponding pooled updates
exactly. Merging after two local steps on each shard, instead of synchronizing
every step, gives a different result even at the same example exposure.
[Portable scalar evidence](freeze-a-pooled-control-20261206.json):

| Arm | Example-gradient evaluations | Aggregation rounds | Held-out half-squared loss |
| --- | ---: | ---: | ---: |
| Unchanged | 0 | 0 | 42 |
| Pooled on public data | 14 | 0 | 261/40 |
| Synchronized every step | 14 | 2 | 261/40 |
| Two local steps before one merge | 14 | 1 | 262597/31360 |

The last arm's squared parameter distance from pooled is 1697/78400.
This is a counterexample to assuming that equal compute/exposure makes
multi-local-step averaging equivalent to pooled SGD, not a verdict on
which approach is best for real tasks. No encryption, model upgrade,
personal data, or end-to-end privacy was tested. The Math handoff supplied
the chosen unequal-shard oracle; exact-revision review remains open.

Linux/Python 3.12.16: `python tools/check_freeze_a_pooled.py` and
`python -m unittest discover -s tests -p test_freeze_a_pooled.py -v`
both exited 0; four tests cover exact arithmetic, unequal weighting, changed
participant order, equal-budget drift, and empty-shard/pool rejection.

For the next public Qwen control: freeze base, A, B0, scale, tokenizer,
shifted label masks and shard/group hashes. Normalize the accumulated
cross-entropy gradient by actual supervised non-ignored target tokens,
not total sequence length, example count or peer count. Use plain SGD
without dropout, clipping or optimizer momentum for the equivalence check;
test that non-B tensors are unchanged. Fix numeric tolerances and held-out
scoring before fitting. Compare unchanged, local-only compute matched
(with less unique data explicitly), pooled matched union, and federated,
and count communication separately. Private-profile, Android-activation,
held-out quality and independent review requirements remain unchanged.

## Bilingual public pilot preregistration, 2026-12-06

Run `goal-sib200-pilot-v1-20261206`, baseline `46ca146d883ba69d064b54d7bf5a7d5ffd4a60b7`.
The [frozen probe specification](sib200-public-pilot.md) sets the class
scoring, one-token causal-loss mask, grouped bilingual confidence procedure,
and engineering/utility thresholds before any model scoring or training.
G01, device activation, and privacy remain separate.

The exact pinned tokenizer preflight ran offline in Linux/Python 3.12.16 on
1,600 public train/dev rows across both languages. All seven candidate
targets remained one distinct non-special token at every prompt boundary.
The largest sequence including its one supervised token was 248 tokens;
no text truncation or filtering was needed. No model was loaded or trained
and no test group was evaluated. See the [scalar receipt](sib200-tokenizer-preflight-20261206.json).
Five targeted tests verify masking, token-boundary rejection, logit tie
rules, paired/reproducible metrics, and missing-group denial.

## Unchanged Qwen dev comparator

Run `goal-sib200-dev-baseline-20261206`, baseline `a672537188601c9fc7a9bbf15abdd093b5c292bb`.
This runner opens and validates only the two pinned dev TSVs, requires the
same 99 FLORES groups and labels in both languages, then scores the exact
frozen protocol one row at a time. Each evaluation chooses the largest
finite final-prefix logit from the seven label IDs only; it does not call
text generation or use probabilities from sampled answers. The weights,
tokenizer, 38-wheel Linux pin, CPU FP32 settings and four inference threads
come from WORK-0002. The model fingerprint is required unchanged before
and after scoring. It loads no adapter. Only aggregate metrics, code-array
digests, counts and timing/memory are written; no per-row predictions.

Example from the repository root, using the existing isolated CPython 3.12
venv, pinned staging directories and a new private report filename:

```sh
timeout 300 "$VENV/bin/python" -I tools/qwen_sib200_dev_baseline.py \
  "$SIB200_ROOT" "$MODEL_DIR" ./new-dev-baseline.json
```

These dev numbers are for selecting and testing future engineering
controls. They are not a held-out final outcome, an Android benchmark or
evidence that network learning is useful or secure.

The unchanged baseline is weak on this specific frozen topic classifier:
Hungarian 12/99 (12.12%; macro-F1 0.05048) and English 11/99
(11.11%; macro-F1 0.02857). These results describe the exact seven-label
prompt and scoring rule, not general Hungarian or English competence.
Do not optimize the prompt on test or compare a future tuned procedure
against a separately changed metric. Next is the numerical one-step
equivalence check on public training groups, with all non-B weights frozen.

Two fresh-process dev runs exited 0 with identical aggregate figures and
classification digests for both languages. The repeat took 91.855 seconds
for the 198 forward scores at about 4.52 GiB process peak RSS on the host.
[Portable Qwen receipt](sib200-qwen-dev-baseline-20261206.json). A separate
G01 run through the shared loader exited 0 and matched the corrected
historical input, generated tokens, answer and model fingerprint.
Repository docs/workflow and two targeted tests were run. Exact-revision
independent review is still open; the SIB-200 test split remains untouched.

## Public Qwen one-step control

Run `goal-qwen-freeze-a-one-step-20261206`, baseline `c2fa436bf416aee6dc7977e9f0a4155d23c18715`.
The [precomputed recipe](qwen-one-step-control.md) fixes a single rank-2
frozen-A adapter at layer 27's output projection, exact A/B0 bytes, public
train-only groups, a full-vocabulary next-token loss and plain SGD. Zero B
was checked against the unmodified model before gradient calculation.
The pooled arm computes loss and autograd independently over the union;
the two client arms start at the same B0 and compute means on their own
shards. Four and six supervised label tokens determine the weights;
equal client weighting is recorded separately as a negative control.
The run performs the checked B update only in memory.

Use the existing pinned isolated venv and staged data/model roots, with a
fresh report filename and no competing model process:

```sh
timeout 300 "$VENV/bin/python" -I tools/qwen_freeze_a_one_step.py \
  "$SIB200_ROOT" "$MODEL_DIR" ./new-public-one-step.json
```

Four targeted tests cover recipe/basis identity, train-only pin rejection,
bilingual grouping, target counts and invalid numeric receipts.

Observed for the weighted gradient: max absolute difference 5.22e-8,
relative L2 difference 3.68e-7. The weighted SGD update agreed with the
pooled update to 5.24e-10 maximum absolute and 3.68e-7 relative L2
difference, within both preregistered limits. Equal client weighting
instead gave a relative gradient difference of 0.09664 (about 9.66%).
The exact A and all original parameters/buffers remained unchanged;
the nonzero B was applied only in host process memory.

One-step agreement does not establish a quality improvement on
development or held-out data or equivalence after multiple local steps.
Next freeze a small matched-budget multi-step dev comparison; compare to the
unchanged Qwen and pooled/local-only alternatives. No adapter export,
network transport, selected privacy mechanism or phone-side work was run.

Both fresh CPU processes exited 0 with the same model/adapter checksums
and gradient metrics. The final-source run took 17.237 s for the
numerical control at approximately 4.53 GiB process peak RSS; this is
single-host timing, not a phone or network budget. The [portable scalar
receipt](qwen-one-step-20261206.json) records both run hashes. Docs and
workflow passed. Independent exact-revision review remains open.

## Public Qwen multi-step development control

Run `goal-qwen-multistep-dev-20261206`, baseline `9f59d8b96a888954e7d02d89bd6ee0621b061369`.
The [frozen design](qwen-multistep-dev-control.md) uses the same rank-2
frozen basis and Qwen weights as the one-step experiment. Each fixed
training shard contributes 14 bilingual rows from seven disjoint groups
(one group per class per client); 56 supervised label-token exposures
per trained arm. The two local-only arms see less unique data (14 versus
28 rows) and repeat it for exposure matching. The federated arm uses two
client steps per trajectory (four client steps in aggregate) and one
simulated merge; pooled and local-only each use two steps. The comparisons
therefore match target exposure, not FLOPs, wall time or optimizer
trajectory. No actual network was used.

Every arm is scored on the same 99 paired dev groups in both languages,
using the frozen seven-label logit rule and grouped paired bootstrap.
The experiment fails closed on dev drift of the unchanged checkpoint,
invalid counts/scalar values, or any mutation of the basis or base weights.
No raw data, gradients, weights or per-group predictions are written.

```sh
timeout 1050 "$VENV/bin/python" -I tools/qwen_freeze_a_multistep.py \
  "$SIB200_ROOT" "$MODEL_DIR" ./new-public-multistep-dev.json
```

One complete CPU run exited 0; unchanged dev classification digests matched
the prior standalone reference. The [sanitized receipt](qwen-multistep-dev-20261206.json)
records every train arm, its checksums and paired uncertainty.

| Arm | English accuracy | Hungarian accuracy | English macro-F1 | Hungarian macro-F1 |
| --- | ---: | ---: | ---: | ---: |
| Unchanged | 11/99 | 12/99 | 0.02857 | 0.05048 |
| Pooled | 11/99 | 13/99 | 0.02857 | 0.05495 |
| Federated | 11/99 | 13/99 | 0.02857 | 0.05495 |
| Local only, client 1 | 11/99 | 13/99 | 0.02857 | 0.05496 |
| Local only, client 2 | 11/99 | 13/99 | 0.02857 | 0.05496 |

The federated-vs-unchanged mean language macro-F1 delta was 0.00223
(about +0.22 points on a 0–100 scale); its paired 95% interval was
[-0.00464, 0.00997]. No arm crossed the frozen exploratory threshold,
and the two local-only arms reach the same counts, so the result
does not show a gain attributable to federation. Matching aggregate
scores does not establish that the predictions or weights are equal.
Do not score test or activate any adapter from this result.

The experiment took 703.587 s at about 4.53 GiB process peak RSS on
the host. These are diagnostic timings, not production/device estimates.
The shared adapter layer was checked by an independent fresh-process
rerun of the prior one-step command. Four new tests and the repository
docs/workflow profiles passed; exact-revision independent review is open.

Next: if raising the dev budget, first compare two synchronized one-step
rounds against the pooled and delayed-merge trajectories at matched target
exposure, instrument target loss, margins and paired flips, and compare
a stronger pooled control before blaming federation for low task scores.
Separately, Research identified a guarded synthetic static-PTE feasibility
route that preserves the immutable base checkpoint. It cannot replace the
planned genuine split-artifact activation and rollback test.


## Public Qwen pooled budget diagnostic

The [pre-execution recipe](qwen-pooled-dose-dev.md) changes the optimization
budget only; both fits see the same 28 public rows, with fixed order, rank,
layer, basis and token mask. Short is two steps at 0.2 (56 target exposures).
Strong continues six steps at 0.8 (224 total target exposures), so this is not
a learning-rate-only ablation. The short B digest and dev summary match the
previous pooled arm exactly, and unchanged dev digests match the standalone
reference. The frozen basis and full base-model fingerprint are unchanged.

```sh
"$VENV/bin/python" -I tools/qwen_pooled_dose_dev.py   "$SIB200_ROOT" "$MODEL_DIR" ./new-public-pooled-dose-dev.json
```

One pinned Linux CPU run exited 0 in 436.865 s,
4.53 GiB peak RSS; see the [scalar receipt](qwen-pooled-dose-dev-20261206.json).

| Checkpoint | HU correct | EN correct | HU dev target CE | EN dev target CE | HU target margin | EN target margin |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| unchanged | 12/99 | 11/99 | 2.3195 | 3.6297 | -1.3231 | -3.1008 |
| short | 13/99 | 11/99 | 2.3027 | 3.5935 | -1.2920 | -3.0541 |
| strong | 22/99 | 10/99 | 2.1537 | 3.2384 | -1.0407 | -2.5723 |

Same-row train target CE: 3.2655 before the
first update, 3.2378 at the short
checkpoint, 2.9711 at strong. B norm was
0.105384 at short and 1.243331 at strong.
Strong vs unchanged flipped HU 17 corrected, 7 regressed, 37 wrong-to-other-wrong; EN 0 corrected, 1 regressed, 1 wrong-to-other-wrong.
Mean-language macro-F1 delta +0.00011, paired 95% interval [-0.01537, +0.01390];
the strong checkpoint did not cross the frozen dev signal gate. Full-vocabulary CE, the seven-way margin,
and actual classification utility measure distinct effects. Do not equate
more probability assigned to label tokens with better choice among labels.

This is exploratory development data, not held-out test performance,
general answer quality, federation, privacy, Android or activation evidence.
The run does not write rows, predictions, tensors, updates or weights.

Next, Math and Research independently favored isolating coverage from
capacity. Compare the rank-2 dose above to a run with four fixed, disjoint,
class/client-balanced blocks of 28 rows, each visited twice, starting with
the same first block. It preserves 224 exposures and the rate schedule but
increases unique groups from 14 to 56. Report input-token work separately.
Add seven-label conditional CE: full target CE equals conditional label CE
plus the penalty for probability outside the eligible set. Do not change
rank, layer or exposure in this experiment, infer generality from one
fixed coverage procedure, or score final test.


## Public Qwen coverage control

The [frozen recipe](qwen-pooled-coverage-dev.md) prescribed the same
eight SGD steps, rank, rate schedule and 224 supervised exposures/arm.
Narrow revisited 14 paired groups; broad rotated through 56, including
the identical first 14 groups. The held-fixed first update matches the
previous digest, all eight narrow B fingerprints match, and the previous
narrow dev summary (not row-level predictions) reproduces. Unchanged
classification digests independently match the old baseline. The base
model fingerprint and frozen A did not change.

```sh
timeout 1150 "$VENV/bin/python" -I tools/qwen_pooled_coverage_dev.py   "$SIB200_ROOT" "$MODEL_DIR" ./new-public-pooled-coverage-dev.json
```

One pinned Linux CPU run exited 0 in 567.037 s
(4.53 GiB peak RSS).
See the [scalar receipt](qwen-pooled-coverage-dev-20261206.json). Input work differed:
25,096 narrow vs
24,824 broad prefix-token exposures.

| Arm / language | Correct | Macro-F1 | Full target CE | Seven-label CE | Outside penalty | Target margin |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| unchanged / HU | 12/99 | 0.05048 | 2.3195 | 2.3191 | 0.0005 | -1.3231 |
| unchanged / EN | 11/99 | 0.02857 | 3.6297 | 3.6297 | 0.0000 | -3.1008 |
| narrow / HU | 22/99 | 0.05282 | 2.1537 | 2.1530 | 0.0006 | -1.0407 |
| narrow / EN | 10/99 | 0.02646 | 3.2384 | 3.2384 | 0.0000 | -2.5723 |
| broad / HU | 23/99 | 0.05476 | 2.1525 | 2.1519 | 0.0006 | -1.0421 |
| broad / EN | 10/99 | 0.02670 | 3.2254 | 3.2254 | 0.0000 | -2.5498 |

Broad vs narrow: +0.00109 mean macro-F1 delta with paired 95% interval
[+0.00000, +0.00353]. It did not pass the frozen signal threshold
against narrow and did not pass against unchanged. Flips versus
narrow: HU 1 corrected, 0 regressed, 0 wrong-to-other-wrong; EN 0 corrected, 0 regressed, 1 wrong-to-other-wrong.
The conditional loss separates discrimination among the allowed labels
from the full-vocab penalty for assigning probability elsewhere. This
varies a fixed presentation mix and repetition policy, not arbitrary
sample count or FLOPs. No test split, G01, true federation, device,
privacy or adapter activation executed.

The next quality diagnostic can be readout-only: add per-class counts
and train-derived majority or lexical baselines under a frozen dev rule,
before spending more CPU on another optimizer sweep. A stronger layer
or rank is a separate hypothesis and should not be combined with coverage.

The mobile path advances independently. In the
[Linux split artifact preflight](linux-split-export-preflight-20261206.md),
we checked the exact official matching wheel and selected pinned source
files without installing the wheel. The project still needs a separate
Linux export closure and a tiny same-PTE/two-sidecar runtime test.

## Synthetic Linux split artifact host control

The [Linux host receipt and commands](linux-split-host-control-20261206.md)
bind a separate 70-wheel closure; the old Windows and Linux reference pins
remain unchanged. The same 1,416-byte PTE used two different 264-byte PTD
sidecars; A, B and reopening A passed six exact comparisons in fresh
processes. Three invalid selections failed before being passed to the
runtime. This is a fixed synthetic CPU graph, not Qwen, device rollback,
a qualified privacy control or releasable activation.

## Synthetic delegated 8da4w split artifact

The [packed XNNPACK control](xnnpack-8da4w-split-control-20261206.md)
observed runtime dynamic int8 activations with a 512-byte packed int4
fixed weight and a separately replaceable FP32 PTD on one PTE. A→B→A
was verified in fresh Linux processes. The delegated-vs-TorchAO
diagnostic maximum was 0.03009, beyond the fixed 0.005 absolute gate.
When only the reference scales were rounded to the delegate's exact BF16
bytes, residual was below 9.54e-7 on this fixture. This does not establish
numerical parity for real Qwen, Android or privacy.

## Real pinned Qwen projection split artifact

The [projection control](qwen-projection-8da4w-split-results.md) used the
actual last attention output projection, not the full model. On Linux, one
packed PTE retained the frozen base and A, while two separately verifiable
PTDs held synthetic rank-2 B versions. Fresh A→B→A confirmed exact
reopening and both independent rank directions, but the exact-zero
foundation control failed: the same nonzero residual was present with
both adapters and the zero-input adapter delta was zero. A separate
fixed-branch-only control reproduced the residual without an adapter.
The ordinary numerical diagnostic passed; the BF16-scale-aligned
diagnostic passed. Full-model/Android/private
capabilities remain unverified.

## Full pinned Qwen FP32 graph preflight

[Setup and result](qwen-full-graph-preflight-20261206.md) and
[aggregate receipt](qwen-full-graph-preflight-20261206.json). In a two-thread
Linux CPU run, all 28 real layers executed. The full HF comparison (two
prefixes) stayed within 0.000014; cached stepwise vs full-prefix computation
stayed within 0.000023. After synthetic B changed the result, restore to A was
bit-identical. The strict 2,770-node uncached graph kept A and B as distinct
buffers, and ran the same in-process substitution control. Changed params
failed closed. This does not demonstrate a full quantized executable,
runtime-time external data, real device lifecycle, model utility, or privacy.

## Full-model Linux block-quantized artifact split

[Setup and result](qwen-full-block-split-20261206.md) and
[aggregate receipt](qwen-full-block-split-20261206.json). A single Linux PTE
with 196 8da4w XNNPACK block linears ran two FP32 B sidecars and restored A
bit-for-bit in a fresh process. The fixed prefix and FP32 tied embedding/head
make this distinct from a compact cached Android runtime. No utility, private
learning or verified product rollout is claimed.

## Full-block packed-code and BF16 scale control

[Setup and result](qwen-full-block-scale-control-20261206.md) and
[aggregate receipt](qwen-full-block-scale-control-20261206.json). Read
all 196 packed filter/scale pairs directly from the prior digest-bound PTE;
their fingerprints matched the independently rebuilt TorchAO multiset. The
five-token runtime output hashes reproduced. Substituting matched BF16
scales reduced A/B RMS about 33%/30%, but did not reduce the paired adapter
error. Pure scale rounding does not explain the full gap. No deployment,
mobile cache, privacy or utility gate has closed.

## First-layer real Q/K/V and causal-attention control

[Setup and result](qwen-first-projection-20261206.md) and
[aggregate receipt](qwen-first-projection-20261206.json). Passing the same
five real post-norm input rows and aligned scale bytes into the projections
removed the large first-layer Q/K/V differences on this fixture. Portable
causal attention on common Q/K/V also stayed within about 1.4e-6 of eager.
A separate exact-zero V control failed. The large intact-model residual
still needs localization at actual block boundaries; no Android or learning
acceptance changed.

## Intact-graph Qwen residual-boundary localization

[Setup and result](qwen-full-boundaries-20261206.md) and
[aggregate receipt](qwen-full-boundaries-20261206.json). A tapped Linux PTE
exposed 56 existing residual values without changing either original final
logit output, the ordered 196 delegate weight/scale pairs, or adapter files.
The first prominent discrepancy appears at token 3 after block 0 MLP and
grows at tokens 3/4 after block 1 attention, before the final-layer synthetic
adapter. This localizes where to run identical-input tests, not the cause.

## First Qwen MLP rounding boundary on real captured inputs

[Setup and result](qwen-first-mlp-20261206.md) and
[aggregate receipt](qwen-first-mlp-20261206.json). Both compact block-0
MLPs exactly reproduced their full-model residuals. Identical product
inputs kept the down paths within 4.92e-7; switching real products on
either implementation reproduced the token-3 0.000692 jump. An independent
one-channel threshold perturbation reproduced the predicted vector, and
its channel matched the only modeled code change in the real product pair.
This explains the early discrepancy on this fixture, not the remaining
full-model mismatch or a product-quality gain.

## Whole-model causal suppression from one early Qwen residual

[Setup and result](qwen-full-seed-intervention-20261206.md) and
[aggregate receipt](qwen-full-seed-intervention-20261206.json). In a
full Linux PTE with pinned no-patch logits and all 196 packed pairs
unchanged, replacing only the early token-3 residual suppressed over
99.96% of the next-block attention RMS discrepancy at tokens 3/4.
Final discrepancy fell only partly: most-affected final-token RMS down
4.2% (A) / 30.3% (B), paired adapter effect down 15.6%. This is a
reference-based intervention, not an available runtime remedy.

## Self-contained one-projection FP32 Qwen alternate path

[Setup and result](qwen-full-first-down-fp32-20261206.md) and
[aggregate receipt](qwen-full-first-down-fp32-20261206.json). One portable
FP32 down projection emitted from verified original int4/BF16 weights
ran without reference inputs, preserving 195 executed packed pairs and
both adapter sidecars. It removed the local discrepancy relative to the
matched variant, but increased whole-output logit RMS versus the fixed
original comparator while decreasing paired adapter-effect error. The
10.45 MiB-larger candidate was not selected as default.

## Synthetic native Android-target split-loader probe

[Setup and result](android-split-native-smoke-20261206.md) and
[aggregate receipt](android-split-native-smoke-20261206.json). Linked
a separate Android arm64/Bionic executable from pinned ExecuTorch.
The C++ fixture passed host A/B/A plus five pre-load rejections and
the isolated static target repeated the same cases in QEMU user mode.
No Android OS or device was exercised, and the live JNI was not changed.


## R block-9 compact replay stops before row exchange

[Report](qwen-r-attention-seed-20261206.md) and
[aggregate receipt](qwen-r-attention-seed-20261206.json). Four executed packed
pairs and natural trace digests matched, but a common row-0 maximum replay
error of 6.103515625e-5 exceeded the predeclared 5e-5 limit. No substitution
or causal conclusion. Keep the archived baseline and localize the common
row-0 replay error separately from the native row-3/4 gap.


## R block-9 uncached row-0 replay localized upstream

[Report](qwen-r-attention-row0-20261206.md) and
[aggregate receipt](qwen-r-attention-row0-20261206.json). Actual SDPA
operands, pre-O, and O replay each downstream stage bitwise. Reconstructed
operands already differ on row 0; this is uncached-only, not an explanation
of the native row-3/4 gap and not evidence for the cached route. Live
diagnostic exit 0. Workflow: 202 tests, four skipped. Independent review open.


## R block-9 actual cached operand stage replay

[Report](qwen-r-cached-attention-row0-20261206.md) and
[aggregate receipt](qwen-r-cached-attention-row0-20261206.json).
Native cached stage replay matches all five positions exactly from
actual operands. Compact reconstruction still exceeds the old gate;
the donor intervention and physical Android remain open.


## R block-9 actual K/V propagation at rows 3 and 4

[Report](qwen-r-attention-kv-exchange-20261206.md) and
[aggregate receipt](qwen-r-attention-kv-exchange-20261206.json). In both
donor directions, the paired native K/V slot-2 swap reproduced the signed
later residual gap within 9.54e-7 max; K-only and V-only did not. Sham,
two filler and earlier-row controls passed. This local result does not
establish source, generality, full-model effect, or a cache fix.


## Train-derived public development comparators

[Fixed recipe](sib200-train-baselines-dev-20261206.md) and
[aggregate receipt](sib200-train-baselines-dev-20261206.json).
The character NB comparator trained separately per language using all
701 immutable training groups; neither test data nor row-level scores
were read into the receipt. The unchanged Qwen outputs re-matched both
archived digest/score pairs on the same 99 bilingual dev groups.

| Arm | Hungarian macro-F1 / correct | English macro-F1 / correct |
| --- | ---: | ---: |
| Unchanged Qwen | 0.0505 / 12 | 0.0286 / 11 |
| Train-majority | 0.0576 / 25 | 0.0576 / 25 |
| Train character NB | 0.5939 / 67 | 0.5800 / 66 |

Qwen predicted health for all 99 English groups, and only health
(64) or science/technology (35) for Hungarian. This identifies collapse
under the frozen next-letter rule, not poor general Qwen performance.
NB made predictions in all seven classes but often assigned the first
two. Macro-F1 gain vs unchanged averaged +0.5474, paired group 95%
bootstrap [+0.4377, +0.6333]; the majority mean-F1 contrast was +0.0181
[−0.0067, +0.0398]. NB consumes train labels; unchanged Qwen is a
zero-fit comparator. This is a practical task baseline and a warning
against using a weak unchanged model as the only bar for federated
utility, not equal training exposure, an adapter/Android result or
evidence of differential privacy. Test remains unopened. Next separate
letter/prompt effects from actual topic modeling on dev; keep the
frozen v1 study and untouched test separate.

Live diagnostic exited 0 in the pinned Linux CPU environment.
Workflow profile ran 214 tests, four skipped, exit 0.


## Frozen development menu-remapping diagnostic

[Plan](sib200-letter-order-dev-20261206.md) and
[aggregate receipt](sib200-letter-order-dev-20261206.json). Pinned Qwen
reproduced the exact original scores/digests; none of the four arms fitted
or read train/test. Composition of the same seven displayed options
strongly changed which topic the model emitted.

| Arm | English dominant decoded topic | Hungarian dominant decoded topic | EN/HU exact topic agreement vs original |
| --- | --- | --- | ---: |
| Original | Health 99/99 | Health 64/99 | 99 / 99 |
| Remap only | Science/technology 99/99 | Geography 99/99 | 0 / 0 |
| Reorder only | Travel 96/99 | Science/technology 98/99 | 0 / 35 |
| Both | Geography 99/99 | Geography 99/99 | 0 / 0 |

Neither a fixed-letter, fixed-rank nor fixed-topic rule explains all
four arms. For example EN rank stability is 0/99 for reorder alone but
99/99 for both; neither reaction generalizes to other layouts. All three
paired mean macro-F1 intervals against original include zero, and this did
not produce a useful corrected rubric. Treat layout sensitivity as a
diagnostic on these prompts, not general Qwen weakness or a cause proven
by these four variants. Do not select a new rubric for final test from
these runs. If pursuing utility on this task, freeze a distinct semantic
objective control before scoring; do not extend the same dose ladder
just to improve a letter rubric. Keep the train-only character comparator
and unchanged Qwen as distinct references and prioritize independent
Android evidence. Exit 0; workflow ran 218 tests (four skipped).


## Portable Android synthetic bundle preflight (host only)

The [explicit host verification mode](android-split-device-runner-20261206.md#check-the-exact-bundle-without-a-connected-device)
rechecked the actual five-file staged fixture against the prior trust pins
with no ADB lookup or execution. A same-size one-bit change was refused
without a receipt. The [sanitized receipt](android-split-host-staging-20261206.json)
is not device evidence and cannot waive target-side hashes and rejections.


## Process-exit reference for a synthetic split composition

[Design and observed results](android-split-activation-host-20261206.md).
Four process exits on Linux before/after artifact and SQLite boundaries
reopened A/A/A/B respectively; explicit rollback then reopened A. The
existing pinned synthetic graph/sidecars were checked, not loaded.
Android app integration and power-loss/security evidence remain open.


## Synthetic JNI boundary prepared for an Android runtime test

[Build evidence and remaining runtime gate](android-split-jni-lab-20261206.md).
Opt-in JNI is isolated and does not change the app; the copied fixture
contract and native CLI checks are shared. Android execution,
app-private restart, rollback and independent review remain open.


## Separate Android instrumentation source compiles

[Compile and scope](../../native/executorch-split-smoke/android-instrumentation/README.md).
The test-only package has no permissions and is separate from the app.
Both Java classes compile with the pinned Android platform jar. The
manifest, eight-case sequence and four fixture pins were checked; the
suite was not executed under Android ART. No handset or rollback evidence.


## Frozen semantic continuation diagnostic: parity stop

[Predeclared recipe](sib200-semantic-dev-20261206.md). The first complete-run
attempt exited 1 in the forward-stage cache/uncached parity guard
([sanitized failure receipt](sib200-semantic-failed-20261206.json)).
Neither a new task score nor an unchanged-baseline fingerprint was obtained
from that aborted run. The separate `--parity-only` run on the frozen neutral
and first dev group in English and Hungarian passed the numeric bound:
the maximum cached-versus-uncached difference across its four checks was
0.0000371933, and reversing scoring order changed none of those scores.
The [preflight receipt](sib200-semantic-parity-20261206.json) does not
override the failed broader run. No threshold or scoring objective was
changed, and no training or final test was run.


A second complete attempt (351.12 seconds, Linux CPU) kept the same
score arithmetic, cohorts and tolerance, adding only parity-failure
reporting. Its four embedded oracle checks and archived A–G comparator
digest passed. The [aggregate receipt](sib200-semantic-rerun-20261206.json)
shows continued mode collapse without neutral subtraction. Average
bilingual macro-F1 deltas vs the archived comparator: sum +0.0015
(95% paired interval −0.0206 to +0.0208), mean +0.0268 (−0.0003 to
+0.0533), neutral-adjusted +0.3273 (+0.2562 to +0.3811).
The last arm scored 0.5577 English and 0.1759 Hungarian (60/99 Hungarian
predictions were health); the train-only character comparator remains
ahead in both languages. These are dev-only observations from one
completed, not independently repeated run. The unmatched first parity
failure stays open. Do not select or deploy a recipe from this; next
independently repeat and isolate the failed guard, or freeze a fresh
comparison on a development cohort without touching the final split.


## Cold-process repeat of the semantic diagnostic

[Fresh Linux repeat and comparator](sib200-semantic-repeat-20261206.md).
The aggregate tables from the two completed runs matched exactly. The
first parity failure is still recorded, and neither per-group equality
nor generalization was tested. No model or recipe promotion.


## Synthetic Android target and instrumentation APKs built

[Build evidence](android-split-apk-pair-20261206.md). The independently
packaged test-only files passed local APK signature, manifest and payload
checks. There is still no observed handset installation, ART test,
app rollback or cloud test result.

## Public bilingual dev text-substitution control

[sib200-text-control-20261206](sib200-text-control-20261206.md) tests matching versus a previously frozen,
same-language derangement under one fixed semantic scoring rule.
The held-out set, Android, adaptation and privacy are out of scope.

## Named instrumentation result for the Android fixture

[Host wrapper and pinned DEX check](android-split-instrumentation-report-20261206.md)
require a single named completion, distinct from the final Activity
result, only after all eight assertions and cleanup. No Android execution
or hosted parser behavior was measured.

## Public bilingual dev crossed-prompt control

[Crossed prompt evidence](sib200-crossed-prompt-20261206.md) compares both fixed prompt blocks
on the same paired public dev input. Matching cells reproduced archived
metrics. No trained adapter, held-out result or model promotion.

## Named Android fixture raw output gate

[Raw output and refreshed build evidence](android-split-named-pair-20261207.md)
tie the one named case to the eight-test final report and reject partial
or repeated results. No physical or hosted Android run.

## Hungarian-only fixed heading control

[sib200-heading-only-20261207](sib200-heading-only-20261207.md) tests one heading factor while keeping the localized
menu and neutral prior fixed, after the bundled 2×2 dev contrast. No model
training, held-out rows or device validation.
