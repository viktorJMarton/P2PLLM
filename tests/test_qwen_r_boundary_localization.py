"""Contract checks for the R trace wire format; no model required."""

import unittest
from unittest.mock import patch

from tools import qwen_r_boundary_localization as localization


class TracePairTests(unittest.TestCase):
    def setUp(self):
        for name, value in (("CROPS", 2), ("TRACE_BYTES", 3)):
            handle = patch.object(localization.prior, name, value)
            handle.start()
            self.addCleanup(handle.stop)

    def test_extracts_only_one_of_two_identical_records(self):
        self.assertEqual(localization.check_pair(b"abxyzabxyz", b"abab"), (b"ab", b"xyz"))

    def test_rejects_different_original_logits(self):
        with self.assertRaisesRegex(localization.base.host.ProbeError, "taps_changed_original_R_logits"):
            localization.check_pair(b"abxyzabxyz", b"abcd")

    def test_rejects_different_duplicate_trace(self):
        with self.assertRaisesRegex(localization.base.host.ProbeError, "duplicate_R_not_bitwise"):
            localization.check_pair(b"abxyzabxyZ", b"abab")

    def test_rejects_truncated_worker_output(self):
        with self.assertRaisesRegex(localization.base.host.ProbeError, "invalid_trace_size"):
            localization.check_pair(b"abxyzabxy", b"abab")
