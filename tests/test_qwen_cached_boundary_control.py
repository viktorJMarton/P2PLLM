import unittest
from unittest.mock import patch

from tools import qwen_cached_boundary_control as probe


class TraceProtocolTest(unittest.TestCase):
    def test_wire_returns_prefix_grouped_logits_and_separate_residuals(self):
        with patch.object(probe, "CROPS", 2), patch.object(probe, "TRACE_BYTES", 3):
            logits, traces = probe.split(b"l0tr0l1tr1")
        self.assertEqual(logits, b"l0l1")
        self.assertEqual(traces, (b"tr0", b"tr1"))

    def test_wire_does_not_read_incomplete_or_extended_trace(self):
        with patch.object(probe, "CROPS", 2), patch.object(probe, "TRACE_BYTES", 3):
            for raw in (b"l0tr0l1tr", b"l0tr0l1tr1x"):
                with self.subTest(raw=raw):
                    with self.assertRaisesRegex(probe.base.host.ProbeError, "invalid_trace_size"):
                        probe.split(raw)


if __name__ == "__main__":
    unittest.main()
