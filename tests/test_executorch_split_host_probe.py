from pathlib import Path
import tempfile
import unittest

from tools import executorch_split_host_probe as probe


class SplitHostArtifactTests(unittest.TestCase):
    def test_artifact_guard_rejects_missing_changed_or_other_valid_bytes(self):
        trusted_a = b"synthetic A"
        other_b = b"synthetic B"
        with tempfile.TemporaryDirectory() as root:
            file = Path(root) / "adapter.ptd"
            expected_a = probe.fingerprint(trusted_a)
            with self.assertRaisesRegex(probe.ProbeError, "missing_artifact"):
                probe.checked_bytes(file, expected_a)
            file.write_bytes(trusted_a)
            self.assertEqual(probe.checked_bytes(file, expected_a), trusted_a)
            file.write_bytes(other_b)
            with self.assertRaisesRegex(probe.ProbeError, "artifact_digest_mismatch"):
                probe.checked_bytes(file, expected_a)
            self.assertEqual(probe.checked_bytes(file, probe.fingerprint(other_b)), other_b)
            file.write_bytes(trusted_a[:-1] + b"\0")
            with self.assertRaisesRegex(probe.ProbeError, "artifact_digest_mismatch"):
                probe.checked_bytes(file, expected_a)

    def test_known_answers_are_exact_and_different(self):
        for key, adapter in probe.ADAPTERS.items():
            produced = tuple((2 * a + adapter[0], 8 * b + adapter[1]) for a, b in probe.INPUTS)
            self.assertEqual(produced, probe.EXPECTED[key])
        self.assertNotEqual(probe.EXPECTED["a"], probe.EXPECTED["b"])
