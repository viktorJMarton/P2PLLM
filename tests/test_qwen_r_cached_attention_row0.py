"""Fixed-position cached witness protocol checks without loading the model."""

import unittest
from unittest.mock import MagicMock, patch

from tools import qwen_r_cached_attention_row0 as probe


class CachedWitnessTests(unittest.TestCase):
    def test_exact_five_position_wire_layout(self):
        step = (probe.cache.VOCAB * 4 + sum(
            probe.prod(shape) * (1 if name == "mask" else 4)
            for name, shape in zip(probe.LABELS, probe.SHAPES, strict=True)))
        torch = MagicMock()
        logits, values = probe.unpack(torch, bytes(probe.cache.ROWS * step))
        self.assertEqual(len(values), 5)
        self.assertEqual(len(logits), probe.prior.CROPS)
        self.assertEqual(list(values[0]), list(probe.LABELS))
        self.assertEqual(torch.frombuffer.call_count, 40)
        self.assertEqual(torch.frombuffer.call_args_list[4].kwargs["dtype"], torch.bool)

    def test_truncated_wire_rejected_before_decode(self):
        torch = MagicMock()
        with self.assertRaisesRegex(probe.base.host.ProbeError, "bad_cached_tap_wire_size"):
            probe.unpack(torch, b"")
        torch.frombuffer.assert_not_called()

    def test_worker_failure_exposes_no_raw_stdout(self):
        with patch.object(probe.subprocess, "run",
                          return_value=MagicMock(returncode=1, stdout=b"raw")):
            with self.assertRaisesRegex(probe.base.host.ProbeError, "cached_operands_worker_failed"):
                probe.invoke("unused", {"pte": "p", "ptd": {"a": "a"}})
