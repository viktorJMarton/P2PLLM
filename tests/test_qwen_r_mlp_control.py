"""Archived witness binding for the block-8 crossed replay."""

import unittest
from unittest.mock import MagicMock, Mock, patch

from tools import qwen_r_mlp_control as probe


class TraceBindingTests(unittest.TestCase):
    def setUp(self):
        self.trace = b"abc"
        self.logits = b"xy"
        self.recorded = {
            "artifact_pins": {"tapped_cached": {"pte": "p", "ptd": {"a": "a"}}},
            "hashes": {"cached": {"logits_sha256": probe.prior.digest(self.logits),
                                  "trace_sha256": probe.prior.digest(self.trace)}},
        }
        for module, name, value in (
            (probe.holdout, "invoke", Mock(return_value=b"wire")),
            (probe.prior, "CROPS", len(self.logits)),
            (probe.prior, "split", Mock(return_value=(b"xyxy", (self.trace, self.trace)))),
            (probe.prior, "trace_tensor", MagicMock()),
        ):
            handle = patch.object(module, name, value)
            handle.start()
            self.addCleanup(handle.stop)

    def test_selects_both_before_and_after_block8_boundaries(self):
        probe.read_trace(None, None, self.recorded, "cached")
        probe.holdout.invoke.assert_called_once_with(
            "cached_trace", None, {"pte": "p", "ptd": {"a": "a"}, "arm": "a", "cache": True}, heldout=True)
        probe.prior.trace_tensor.return_value.__getitem__.assert_called_once_with(slice(16, 18))

    def test_equal_but_unpinned_trace_fails_before_tensor_conversion(self):
        probe.prior.split.return_value = b"xyxy", (b"new", b"new")
        with self.assertRaisesRegex(probe.base.host.ProbeError, "R_trace_changed"):
            probe.read_trace(None, None, self.recorded, "cached")
        probe.prior.trace_tensor.assert_not_called()

    def test_matching_archive_but_changed_duplicate_fails(self):
        probe.prior.split.return_value = b"xyxy", (self.trace, b"new")
        with self.assertRaisesRegex(probe.base.host.ProbeError, "R_trace_changed"):
            probe.read_trace(None, None, self.recorded, "cached")
        probe.prior.trace_tensor.assert_not_called()
