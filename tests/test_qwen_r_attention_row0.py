"""Archived output binding gates before comparing native attention stages."""

import unittest
from unittest.mock import MagicMock, patch

from tools import qwen_r_attention_row0 as probe


class NewTapBindingTests(unittest.TestCase):
    def setUp(self):
        self.report = {"pte": "p", "ptd": {"a": "a"}}
        self.recorded = {"hashes": {"uncached": {"logits_sha256": probe.prior.digest(b"logits")}}}
        self.actual = {"incoming": "x", "residual": "y", "mask": "triangular"}
        self.torch = MagicMock()
        self.torch.ones.return_value.tril.return_value = "triangular"
        self.torch.equal.side_effect = lambda a, b: a == b
        for module, name, value in (
            (probe.holdout, "invoke", MagicMock(return_value=b"wirewire")),
            (probe.holdout, "unpack", MagicMock(return_value=(b"logitslogits", (self.actual, {})))),
            (probe.prior, "CROPS", len(b"logits")),
        ):
            handle = patch.object(module, name, value)
            handle.start()
            self.addCleanup(handle.stop)

    def verify(self):
        return probe.verify_new_taps(self.torch, None, self.report, self.recorded, ("x", "y"))

    def test_exact_native_outputs_and_mask_set_verified(self):
        self.assertIs(self.verify(), self.actual)
        self.assertTrue(self.report["native_boundaries_and_logits_bitwise"])

    def test_changed_fresh_reopen_fails_before_unpack(self):
        probe.holdout.invoke.side_effect = [b"wirewire", b"new!new!"]
        with self.assertRaisesRegex(probe.base.host.ProbeError, "new_tap_reopen_or_duplicate_changed"):
            self.verify()
        probe.holdout.unpack.assert_not_called()

    def test_same_logits_with_changed_boundary_fails(self):
        self.actual["residual"] = "y_changed"
        with self.assertRaisesRegex(probe.base.host.ProbeError, "new_taps_changed_archived_boundaries"):
            self.verify()

    def test_wrong_causal_mask_fails(self):
        self.actual["mask"] = "full"
        with self.assertRaisesRegex(probe.base.host.ProbeError, "new_taps_mask_changed"):
            self.verify()
