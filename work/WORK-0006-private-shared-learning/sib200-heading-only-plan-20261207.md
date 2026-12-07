# Frozen Hungarian dev heading intervention

Follow G57-Q4. The 2×2 probe changed multiple pieces of the prompt.
Test exactly one narrower factor on the same 99 Hungarian dev texts:
replace the input heading `Szöveg:` with `Text:`. The Hungarian
instruction, localized list and order, underlying text, assistant
suffix, candidate continuation bytes, and exact original HU neutral
prior used for scoring all remain fixed. Do not recompute the neutral
prior for the changed heading. No English-input arm is run; this is a
narrow diagnostic conditioned on a Hungarian prompt block.

Require unchanged model/tokenizer identity, exact HU matching-arm
macro-F1 and accuracy versus the 2×2 receipt, the same native
model fingerprint after scoring, identical continuation token tails
in the two arms and the usual cache/oracle/reversal bound on the
original neutral plus both first-doc prefixes. If these fail, preserve
the failure and do not compare or select prompts. Record both arms,
the paired macro-F1 delta, descriptive interval (same seed and 2,000
group resamples), and count of changed winners. Report the full-block
observed HU delta separately only as historical context. It is not
a bound on the heading effect or evidence of interactions by itself.
No holdout access, training, prompt choice or device evaluation.
