"""Offline checks for the bounded ANTLR provenance probe."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from tools import probe_antlr_wheel as probe


class WheelProbeTests(unittest.TestCase):
    def test_build_inputs_must_match_manifest_recipe(self):
        manifest = json.loads((probe.ROOT / "config/model-baselines.json").read_text(encoding="utf-8"))
        resolution = manifest["runtime"]["dependency_resolution"]
        self.assertEqual(probe.check_pins(resolution)["wheel"], "0.45.1")
        for key in ("source_date_epoch", "wheel_sha256", "setup_py_reviewed"):
            modified = deepcopy(resolution)
            modified["antlr_build"][key] = ""
            with self.subTest(key=key), self.assertRaises(ValueError):
                probe.check_pins(modified)

    def test_local_bytes_are_verified_before_staging(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            staged = root / "stage"
            staged.mkdir()
            path = root / "fixture.whl"
            path.write_bytes(b"fixture")
            pin = (path.name, "unused", hashlib.sha256(b"fixture").hexdigest())
            self.assertEqual(probe.stage_pin(staged, pin, root).read_bytes(), b"fixture")
            path.write_bytes(b"wrong")
            with self.assertRaisesRegex(ValueError, "pinned_build_input_mismatch"):
                probe.stage_pin(staged, pin, root)
            self.assertEqual((staged / path.name).read_bytes(), b"fixture")


if __name__ == "__main__":
    unittest.main()
