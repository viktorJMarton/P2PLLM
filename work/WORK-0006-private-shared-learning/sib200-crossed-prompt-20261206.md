# Public Qwen development 2x2 prompt-language diagnostic

Run `goal-sib200-crossed-prompt-20261206` on parent
`90f4b5a729dbffc000d4640ede712be138fd887f`. The [frozen plan](sib200-crossed-prompt-plan-20261206.md)
was written before running the probe. It follows G54-Q4 and is
distinct from substituting text within each language.

```sh
"$PINNED_PYTHON" -I -B tools/sib200_crossed_prompt.py \
  "$PINNED_SIB200_DIR" "$PINNED_QWEN_DIR" /tmp/new-crossed-prompt.json
python -m unittest discover -s tests -p test_sib200_crossed_prompt.py -v
```

[Aggregate receipt](sib200-crossed-prompt-20261206.json). No raw texts,
row scores or predictions were retained. No training, held-out rows,
device execution or private computation.

Exit 0. Six Linux CPU parity anchors passed (max error 3.71932983e-05,
bound 0.0003). Both matching-language metric pairs agreed exactly with
the earlier cold repeat, and the model state was unchanged. Scoring
and aggregation took 472.338s (excludes model load).

| Input | Prompt block | Macro-F1 | Accuracy |
| --- | --- | ---: | ---: |
| eng | eng | 0.5577 | 0.6061 |
| eng | hun | 0.1830 | 0.2323 |
| hun | eng | 0.3761 | 0.3838 |
| hun | hun | 0.1759 | 0.1919 |

English input, switched minus matching macro-F1: -0.3747 [-0.4643, -0.2699].

Hungarian input, switched minus matching macro-F1: +0.2002 [+0.1073, +0.2947].

The English block on Hungarian input met the frozen dev-only
follow-up screen. The result changes input handling evidence, not
the frozen production baseline. Do not select a rubric or claim
bilingual quality, generalization, training or privacy. The crossed
factor changes the entire instruction/menu block and its prior.

Three focused unit tests passed. Exact-revision review is pending.
