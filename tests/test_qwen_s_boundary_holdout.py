"""Only the predeclared synthetic fixture IDs may select the pinned replay."""

import unittest
from unittest.mock import patch

from tools import qwen_attention_r_holdout as holdout


class FixedPrefixTests(unittest.TestCase):
    def test_s_swaps_only_initial_pair_and_keeps_suffix(self):
        r, s = holdout.PREDECLARED["r"], holdout.PREDECLARED["s"]
        self.assertEqual(s[:2], r[:2][::-1])
        self.assertEqual(s[2:], r[2:])

    def test_worker_reuses_wire_shape_and_fixed_s_tokens(self):
        def read(directory, spec):
            return holdout.cache.PREFIXES, spec
        with patch.object(holdout.cache, "PREFIXES", ()), patch.object(holdout.prior, "worker", read):
            prefix, spec = holdout.worker(None, {"path_kind": "cached_trace", "heldout": True,
                                                 "prefix": "s", "cache": True})
        self.assertEqual(prefix, (holdout.S, holdout.S))
        self.assertEqual(spec, {"cache": True})

    def test_unknown_or_not_heldout_recipe_stops_before_subprocess(self):
        with patch.object(holdout.subprocess, "run") as worker:
            for preset, heldout in (("x", True), ("s", False)):
                with self.assertRaisesRegex(holdout.base.host.ProbeError, "invalid_prespecified_prefix"):
                    holdout.invoke("plain", None, {}, heldout=heldout, prefix=preset)
            worker.assert_not_called()
