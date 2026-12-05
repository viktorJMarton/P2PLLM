import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import stage_qwen_reference_inputs as staging


class ReferenceInputTests(unittest.TestCase):
    def entry(self):
        return {
            "path": "model.safetensors",
            "url": "https://example.invalid/fixture",
            "sha256": hashlib.sha256(b"safe").hexdigest(),
            "size_bytes": 4,
        }

    def test_inventory_is_pinned_and_rejects_another_host(self):
        manifest = json.loads((staging.ROOT / "config/model-baselines.json").read_text())
        self.assertEqual(len(staging.pinned_entries(manifest)), 8)
        manifest["models"][0]["weight_artifacts"][0]["url"] = "https://example.invalid/model.safetensors"
        with self.assertRaisesRegex(ValueError, "official revision"):
            staging.pinned_entries(manifest)

    def test_fetch_publishes_only_exact_bytes_then_verifies_offline(self):
        with tempfile.TemporaryDirectory() as name:
            path = Path(name)
            with patch.object(staging, "urlopen", return_value=io.BytesIO(b"safe")) as network:
                report = staging.stage(path, self.entry(), True)
                self.assertEqual(staging.stage(path, self.entry(), False), report)
                self.assertEqual(network.call_count, 1)
            self.assertEqual((path / "model.safetensors").read_bytes(), b"safe")

    def test_failed_fetch_leaves_no_partial_or_final_file(self):
        for invalid in (b"bad", b"fail", b"excess"):
            with self.subTest(data=invalid), tempfile.TemporaryDirectory() as name:
                path = Path(name)
                with patch.object(staging, "urlopen", return_value=io.BytesIO(invalid)):
                    with self.assertRaises(ValueError):
                        staging.stage(path, self.entry(), True)
                self.assertEqual(list(path.iterdir()), [])

    def test_existing_mismatch_is_not_replaced(self):
        with tempfile.TemporaryDirectory() as name:
            path = Path(name)
            artifact = path / "model.safetensors"
            artifact.write_bytes(b"fail")
            with patch.object(staging, "urlopen") as network:
                with self.assertRaises(ValueError):
                    staging.stage(path, self.entry(), True)
                network.assert_not_called()
            self.assertEqual(artifact.read_bytes(), b"fail")
