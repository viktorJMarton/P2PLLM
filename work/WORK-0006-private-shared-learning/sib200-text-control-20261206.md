# Does Qwen use the text? One bilingual public dev control

Run `goal-sib200-text-control-20261206` on
`470be7b039a205a32e1bdad2c2d0672465cb0109`. Inputs, substitution
rule, metrics and limits were frozen in the [plan](sib200-text-control-plan-20261206.md)
before any new model inference. This follows the actual G54-Q2 Research
response. It is not the separate G54-Q4 Math proposal involving crossed
instruction and input languages.

```sh
"$PINNED_PYTHON" -I -B tools/sib200_text_control.py \
  "$PINNED_SIB200_DIR" "$PINNED_QWEN_DIR" /tmp/new-text-control.json
python -m unittest discover -s tests -p test_sib200_text_control.py -v
```

[Aggregate receipt](sib200-text-control-20261206.json). No row scores,
predictions, raw samples or prompts were retained. No adapter training or
activation, test data, Android run, private data flow, or independent review.

Exit 0. The four Linux CPU parity anchors passed (max error 3.71932983e-05,
bound 0.0003); both matching-arm metric pairs exactly matched the cold
repeat. The model fingerprint was unchanged. Measured scoring and
aggregation took 238.570s (excludes model load). The one
assignment substituted a text with the original topic in 11/99 groups.

| Language | Macro-F1 (matching / substituted) | Accuracy (matching / substituted) |
| --- | ---: | ---: |
| EN | 0.5577 / 0.1374 | 0.6061 / 0.1616 |
| HU | 0.1759 / 0.0884 | 0.1919 / 0.1313 |

Winner flips: EN 88/99 and HU 62/99.
Matching-minus-substituted mean margin contrast, EN: +1.963 [+1.577, +2.346].
Matching-minus-substituted mean margin contrast, HU: +0.252 [+0.081, +0.417].
Matching-minus-substituted mean margin contrast, EN minus HU: +1.711 [+1.315, +2.106].

The experiment isolates changing the supplied text within each language
under the same prompt and scoring rule. It cannot separate differences
in the English and Hungarian instructions from differences in their
text or tokenization. Same-topic substitutions were retained; the
intervals are conditional descriptions of this one dev assignment.
Treat the current scoring objective as diagnostic only. The G54-Q4
crossed-language proposal is a distinct follow-up, not a result here.

Four focused unit tests passed; the broader check results are separate.
Exact-revision independent review is pending. No promotion or release.
