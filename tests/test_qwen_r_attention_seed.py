"""Exact archived witness selection for the isolated block-9 experiment."""

import unittest
from unittest.mock import MagicMock, patch

from tools import qwen_r_attention_seed as probe


class TraceBindingTests(unittest.TestCase):
    def setUp(self):
        prior = probe.r.prior
        self.pin = {"pte": "p", "ptd": {"a": "a"}}
        self.recorded = {
            "artifact_pins": {"tapped_uncached": self.pin},
            "hashes": {"uncached": {"logits_sha256": prior.digest(b"xy"),
                                    "trace_sha256": prior.digest(b"abc")}},
        }
        for module, name, value in (
            (probe.r.holdout, "invoke", MagicMock()),
            (prior, "CROPS", 2),
            (prior, "split", MagicMock(return_value=(b"xyxy", (b"abc", b"abc")))),
            (prior, "trace_tensor", MagicMock()),
            (probe.cache.packed, "read_artifact", MagicMock(return_value=tuple(range(196)))),
        ):
            handle = patch.object(module, name, value)
            handle.start()
            self.addCleanup(handle.stop)

    def test_selects_attention_boundary_and_executed_qkvo(self):
        _, _, pairs, pin = probe.read_native(None, None, self.recorded, "uncached")
        taps = probe.r.prior.trace_tensor.return_value
        self.assertEqual([c.args[0] for c in taps.__getitem__.call_args_list], [17, 18])
        self.assertEqual(pairs, (63, 64, 65, 66))
        self.assertEqual(pin, self.pin)
        probe.cache.packed.read_artifact.assert_called_once_with(
            None, self.pin, executed=True, token_count=5)

    def test_unpinned_repeat_fails_before_weight_reads(self):
        probe.r.prior.split.return_value = b"xyxy", (b"changed", b"changed")
        with self.assertRaisesRegex(probe.base.host.ProbeError, "R_trace_changed"):
            probe.read_native(None, None, self.recorded, "uncached")
        probe.cache.packed.read_artifact.assert_not_called()

    def test_partial_executed_weight_list_is_rejected(self):
        probe.cache.packed.read_artifact.return_value = tuple(range(67))
        with self.assertRaisesRegex(probe.base.host.ProbeError, "unexpected_archived_weight_count"):
            probe.read_native(None, None, self.recorded, "uncached")
