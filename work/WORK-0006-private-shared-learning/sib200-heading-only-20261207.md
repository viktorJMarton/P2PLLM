# One heading change on the frozen Hungarian development set

Run `goal-sib200-heading-only-20261207` on parent
`55ca26f9110a053d8ce0a7308c7a904e4af2c5e8`. The [plan](sib200-heading-only-plan-20261207.md)
was frozen before inference. No held-out rows were opened. The prior
2×2 experiment changed an entire prompt block. This one replaces
only the heading and uses the same original HU neutral prior and
candidate token sequences across the two arms. Prefix tokens can
differ as a consequence of the textual heading change.

```sh
"$PINNED_PYTHON" -I -B tools/sib200_heading_only.py \
  "$PINNED_SIB200_DIR" "$PINNED_QWEN_DIR" /tmp/new-heading-control.json
python -m unittest discover -s tests -p test_sib200_heading_only.py -v
```

[Aggregate receipt](sib200-heading-only-20261207.json). Exit 0 on Linux
CPU; unchanged model fingerprint and exact archived matching metrics.
The three cached/no-cache and reversal anchors passed, maximum absolute
difference 3.71932983e-05 (bound 0.0003). Measured scoring and aggregation
took 326.865s (excludes model load). Three focused tests passed.

| Heading | Macro-F1 | Accuracy |
| --- | ---: | ---: |
| Hungarian original | 0.1759 | 0.1919 |
| English heading only | 0.1349 | 0.1616 |

Paired macro-F1 delta -0.0410
[-0.086811, -0.000018] on the 99 dev groups. The winner changed in
24/99 groups. The earlier bundled switch
showed +0.2002 macro-F1 on the same Hungarian cohort. These diagnostics
are not a decomposition; the current contrast fixes candidates and the
scoring prior, and the previous one changed them together. Neither
establishes an interaction, a promoted prompt, a quality improvement
on new data, or model learning. Exact-revision review remains open.
