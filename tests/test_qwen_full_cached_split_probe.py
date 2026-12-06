from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

from tools import qwen_full_cached_split_probe as probe


class FullCacheProbeTests(unittest.TestCase):
    def test_prefixes_hold_only_suffix_constant(self):
        p, q = probe.PREFIXES
        self.assertEqual(len(p), len(q))
        self.assertEqual(len(p[2:]), 3)
        self.assertNotEqual(p[0], q[0])
        self.assertNotEqual(p[1], q[1])
        self.assertEqual(p[2:], q[2:])

    def test_failed_worker_with_valid_length_is_not_evidence(self):
        args = dict(arm="a", kind="cached")
        result = subprocess.CompletedProcess("worker", 1, bytes(probe.VOCAB * 4))
        with patch.object(probe.subprocess, "run", return_value=result):
            with self.assertRaisesRegex(probe.base.host.ProbeError, "worker_failed_cached"):
                probe.launch(Path("test"), args, 1)

    def test_successful_worker_with_truncated_output_is_not_evidence(self):
        args = dict(arm="a", kind="cached")
        result = subprocess.CompletedProcess("worker", 0, bytes(probe.VOCAB * 4 - 1))
        with patch.object(probe.subprocess, "run", return_value=result):
            with self.assertRaisesRegex(probe.base.host.ProbeError, "worker_logits_size"):
                probe.launch(Path("test"), args, 1)


if __name__ == "__main__":
    unittest.main()
